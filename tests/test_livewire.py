"""
Reczny test: Live-Wire + Criminisi (bez GUI, okno OpenCV).

Uruchomienie:
    python test_livewire.py                  # uzyje malina.jpg z folderu skryptu
    python test_livewire.py inne_zdjecie.jpg

Sterowanie:
    lewy klik   - dodaj punkt (seed), zatwierdza dotychczasowy odcinek
    ruch myszy  - podglad sciezki od ostatniego punktu do kursora
    prawy klik  - cofnij ostatni punkt
    x           - ZAMKNIJ KONTUR I USUN OBIEKT (Criminisi), pokazuje przed|po, zapisuje result.png
    c / Enter   - tylko maska (okna "mask" i "overlay", zapis mask.png)
    o           - wroc do oryginalnego obrazu
    r           - wyczysc biezacy kontur
    q / Esc     - wyjscie
"""

import importlib
import os
import sys
import time

import cv2
import numpy as np

from backend.live_wire import LiveWireTool

# --- ustawienia ------------------------------------------------------------
INPAINT_MODULE = "backend.criminisi"  # nazwa pliku z kodem Criminisiego, bez .py
DEFAULT_IMAGE = "malina.jpg"  # szukany obok skryptu
PATCH_SIZE = 9
GROW = 3                      # poszerzenie maski [px] - usuwa obwodke przy krawedzi obiektu
SEARCH_RADIUS = 80            # mniejszy = szybciej
MAX_SIZE = 1000               # wiekszy obraz zmniejszamy (wspolrzedne okna = wspolrzedne obrazu)
# ---------------------------------------------------------------------------

WIN = "livewire"
FOLDER = os.path.dirname(os.path.abspath(__file__))


def load_inpaint():
    """Importuje funkcje inpaint z waszego modulu; czytelny blad, gdy sie nie da."""
    try:
        return importlib.import_module(INPAINT_MODULE).inpaint
    except ImportError as e:
        print(f"Nie moge zaimportowac '{INPAINT_MODULE}' ({e}).")
        print("Sprawdz INPAINT_MODULE na gorze pliku oraz czy obok leza criminisi i sobel.")
        sys.exit(1)


def remove_object(img, mask, inpaint=None, log=print):
    """Usuwa obszar mask (uint8 0/255) z obrazu img (BGR uint8). Zwraca nowy obraz."""
    inpaint = inpaint or load_inpaint()
    t0 = time.time()
    result = inpaint(img, mask > 0, patch_size=PATCH_SIZE, grow=GROW,
                     search_radius=SEARCH_RADIUS, verbose=False)
    log(f"Criminisi: {time.time() - t0:.1f} s, maska {int((mask > 0).sum())} px")
    return result


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FOLDER, DEFAULT_IMAGE)
    print("Szukam:", os.path.abspath(path), "| istnieje:", os.path.exists(path))
    img = cv2.imread(path)
    if img is None:
        print("Nie moge wczytac obrazu:", path)
        sys.exit(1)

    scale = min(1.0, MAX_SIZE / max(img.shape[:2]))
    if scale < 1.0:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    inpaint = load_inpaint()
    original = img.copy()
    st = {"img": img, "tool": LiveWireTool(img), "preview": [], "ms": 0.0, "status": ""}

    def on_mouse(event, x, y, flags, param):
        tool = st["tool"]
        if event == cv2.EVENT_LBUTTONDOWN:
            t0 = time.time()
            tool.add_seed(x, y)
            st["ms"] = (time.time() - t0) * 1000
            st["preview"] = []
        elif event == cv2.EVENT_RBUTTONDOWN:
            tool.undo()
            st["preview"] = []
        elif event == cv2.EVENT_MOUSEMOVE and tool.active:
            st["preview"] = tool.move(x, y)

    def draw():
        view = st["img"].copy()
        tool = st["tool"]
        pts = tool.committed_points()
        if pts:
            cv2.polylines(view, [np.array(pts, np.int32).reshape(-1, 1, 2)], False, (0, 255, 0), 1)
        if st["preview"]:
            cv2.polylines(view, [np.array(st["preview"], np.int32).reshape(-1, 1, 2)],
                          False, (0, 255, 255), 1)
        for p in tool.seeds:
            cv2.circle(view, p, 3, (0, 0, 255), -1)
        info = st["status"] or f"seedy: {len(tool.seeds)}   ostatni klik: {st['ms']:.0f} ms   [x = usun]"
        cv2.putText(view, info, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(view, info, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (255, 255, 255), 1, cv2.LINE_AA)
        return view

    def new_image(image):
        st["img"] = image
        st["tool"] = LiveWireTool(image)
        st["preview"] = []

    cv2.namedWindow(WIN, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(WIN, on_mouse)

    while True:
        cv2.imshow(WIN, draw())
        key = cv2.waitKey(15) & 0xFF
        tool = st["tool"]

        if key in (27, ord("q")):
            break
        elif key == ord("r"):
            tool.reset()
            st["preview"] = []
        elif key == ord("o"):
            new_image(original.copy())
        elif key in (13, ord("c")):
            mask = tool.close_to_mask()
            if mask.any():
                cv2.imwrite(os.path.join(FOLDER, "mask.png"), mask)
                overlay = st["img"].copy()
                overlay[mask > 0] = (0.5 * overlay[mask > 0] + 0.5 * np.array([0, 0, 255])).astype(np.uint8)
                cv2.imshow("mask", mask)
                cv2.imshow("overlay", overlay)
            else:
                print("Za malo punktow (min. 3), maska pusta.")
        elif key == ord("x"):
            mask = tool.close_to_mask()
            if not mask.any():
                print("Za malo punktow (min. 3), maska pusta.")
                continue
            st["status"] = "Licze Criminisiego..."
            cv2.imshow(WIN, draw())
            cv2.waitKey(1)                      # odswiez okno przed dlugim liczeniem
            result = remove_object(st["img"], mask, inpaint)
            st["status"] = ""
            cv2.imwrite(os.path.join(FOLDER, "result.png"), result)
            cv2.imshow("przed | po", np.hstack([st["img"], result]))
            new_image(result)                   # mozna od razu usuwac kolejne obiekty

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
