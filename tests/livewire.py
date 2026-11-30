import heapq
import math

import cv2
import numpy as np

SQ2 = math.sqrt(2.0)
# (dx, dy, dlugosc kroku) - 8 sasiadow
NEIGHBORS = [
    (-1, -1, SQ2), (0, -1, 1.0), (1, -1, SQ2),
    (-1, 0, 1.0),                (1, 0, 1.0),
    (-1, 1, SQ2),  (0, 1, 1.0),  (1, 1, SQ2),
]


class LiveWire:
    """Mapa kosztu + Dijkstra w oknie wokol seeda."""

    def __init__(self, image_bgr, radius=120, sigma=1.2):
        """
        radius - polowa boku okna (px), w ktorym liczymy Dijkstre.
                 Wieksze = mozna odejsc dalej od seeda, ale wolniejszy klik.
        sigma  - rozmycie przed liczeniem gradientu (tlumi szum).
        """
        self.radius = radius
        self.h, self.w = image_bgr.shape[:2]
        self.gradient = self._compute_gradient(image_bgr, sigma)
        # niski koszt na krawedziach; male epsilon, zeby sciezki nie "plywaly"
        self.cost = 0.02 + 0.98 * (1.0 - self.gradient)

        self.seed = None
        self._roi = None      # (x0, y0, w, h)
        self._prev = None     # lista poprzednikow (indeksy plaskie w ROI)

    @staticmethod
    def _compute_gradient(image, sigma):
        if image.ndim == 3 and image.shape[2] == 4:
            image = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
        if image.ndim == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        gray = gray.astype(np.float32)
        gray = cv2.GaussianBlur(gray, (0, 0), sigma)
        gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
        mag = np.sqrt(gx * gx + gy * gy)
        scale = np.percentile(mag, 99)  # percentyl zamiast max - odporny na pojedyncze piki
        if scale < 1e-6:
            scale = 1.0
        return np.clip(mag / scale, 0.0, 1.0).astype(np.float32)

    def _clamp(self, x, y):
        return (min(max(int(round(x)), 0), self.w - 1),
                min(max(int(round(y)), 0), self.h - 1))

    def in_roi(self, x, y):
        if self._roi is None:
            return False
        x0, y0, w, h = self._roi
        return x0 <= x < x0 + w and y0 <= y < y0 + h

    def snap(self, x, y, snap_radius=4):
        """Przyciaga punkt do najsilniejszej krawedzi w malym otoczeniu."""
        x, y = self._clamp(x, y)
        if snap_radius <= 0:
            return x, y
        x0, x1 = max(0, x - snap_radius), min(self.w, x + snap_radius + 1)
        y0, y1 = max(0, y - snap_radius), min(self.h, y + snap_radius + 1)
        window = self.gradient[y0:y1, x0:x1]
        iy, ix = np.unravel_index(np.argmax(window), window.shape)
        return x0 + ix, y0 + iy

    def set_seed(self, x, y):
        """Uruchamia Dijkstre od (x, y) w oknie wokol seeda."""
        x, y = self._clamp(x, y)
        r = self.radius
        x0, y0 = max(0, x - r), max(0, y - r)
        x1, y1 = min(self.w, x + r + 1), min(self.h, y + r + 1)
        w, h = x1 - x0, y1 - y0
        cost = self.cost[y0:y1, x0:x1].ravel().tolist()  # listy sa szybsze niz indeksowanie numpy w petli

        n = w * h
        dist = [math.inf] * n
        prev = [-1] * n
        done = bytearray(n)
        start = (y - y0) * w + (x - x0)
        dist[start] = 0.0
        heap = [(0.0, start)]

        while heap:
            d, i = heapq.heappop(heap)
            if done[i]:
                continue
            done[i] = 1
            cy, cx = divmod(i, w)
            for dx, dy, length in NEIGHBORS:
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < w and 0 <= ny < h:
                    j = ny * w + nx
                    if done[j]:
                        continue
                    nd = d + length * cost[j]
                    if nd < dist[j]:
                        dist[j] = nd
                        prev[j] = i
                        heapq.heappush(heap, (nd, j))

        self.seed = (x, y)
        self._roi = (x0, y0, w, h)
        self._prev = prev

    def path_to(self, x, y):
        """Najtansza sciezka seed -> (x, y) jako lista (x, y). Punkt poza ROI jest wciagany do ROI."""
        if self.seed is None:
            return []
        x0, y0, w, h = self._roi
        x, y = self._clamp(x, y)
        x = min(max(x, x0), x0 + w - 1)
        y = min(max(y, y0), y0 + h - 1)

        path = []
        i = (y - y0) * w + (x - x0)
        while i != -1:
            cy, cx = divmod(i, w)
            path.append((x0 + cx, y0 + cy))
            i = self._prev[i]
        path.reverse()
        return path


class LiveWireTool:
    """Warstwa 'narzedzia': seedy, zatwierdzone segmenty, cofanie, maska."""

    def __init__(self, image_bgr, radius=120, snap_radius=4):
        self.lw = LiveWire(image_bgr, radius=radius)
        self.snap_radius = snap_radius
        self.shape = image_bgr.shape[:2]
        self.reset()

    def reset(self):
        self.seeds = []     # punkty kliknietych seedow
        self.segments = []  # segments[i] = sciezka seeds[i] -> seeds[i+1]
        self.lw.seed = None

    @property
    def active(self):
        return len(self.seeds) > 0

    def add_seed(self, x, y):
        """Klik: zatwierdza biezacy segment (jesli jest) i ustawia nowy seed."""
        p = self.lw.snap(x, y, self.snap_radius)
        if self.seeds:
            self.segments.append(self.lw.path_to(*p))
        self.seeds.append(p)
        self.lw.set_seed(*p)

    def move(self, x, y):
        """Ruch myszy: zwraca sciezke podgladu od ostatniego seeda do kursora."""
        if not self.active:
            return []
        p = self.lw.snap(x, y, self.snap_radius)
        return self.lw.path_to(*p)

    def undo(self):
        """Cofa ostatni seed (i segment, ktory do niego prowadzil)."""
        if not self.seeds:
            return
        self.seeds.pop()
        if self.segments:
            self.segments.pop()
        if self.seeds:
            self.lw.set_seed(*self.seeds[-1])
        else:
            self.lw.seed = None

    def committed_points(self):
        """Wszystkie zatwierdzone punkty konturu (do rysowania w GUI)."""
        pts = []
        for seg in self.segments:
            pts.extend(seg)
        return pts

    def close_to_mask(self):
        """Zamyka kontur (ostatni seed -> pierwszy) i zwraca maske uint8 0/255."""
        if len(self.seeds) < 3:
            return np.zeros(self.shape, np.uint8)
        pts = self.committed_points()
        first = self.seeds[0]
        if self.lw.in_roi(*first):
            pts.extend(self.lw.path_to(*first))
        else:
            pts.append(first)  # pierwszy seed poza oknem -> prosta linia
        mask = np.zeros(self.shape, np.uint8)
        cv2.fillPoly(mask, [np.array(pts, np.int32).reshape(-1, 1, 2)], 255)
        return mask