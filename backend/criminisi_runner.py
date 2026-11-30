import cv2
import numpy as np

from backend.criminisi import CriminisiInpainting

class CriminisiRunner:
    """
    Wykonuje Criminisi krok po kroku.

        runner = CriminisiRunner(image_bgr, mask)
        while runner.step():
            preview = runner.snapshot_bgr()   # opcjonalnie, do wizualizacji
        result = runner.result_bgr()
    """

    def __init__(self, image_bgr: np.ndarray, mask: np.ndarray,
                 patch_size: int = 9, search_radius: int = 80):
        self._image_bgr = image_bgr
        self._algo = CriminisiInpainting(
            cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB), mask > 0,
            patch_size=patch_size, search_radius=search_radius,
        )
        self.total = 0 if self._algo.empty else int(self._algo.n_unknown)

    @property
    def remaining(self) -> int:
        return 0 if self._algo.empty else int(self._algo.n_unknown)

    @property
    def filled(self) -> int:
        return self.total - self.remaining

    def step(self) -> bool:
        """Wypełnia jedną łatkę. Zwraca False, gdy nie ma już czego wypełniać."""
        if self.remaining <= 0:
            return False
        return bool(self._algo.step())

    def snapshot_bgr(self) -> np.ndarray:
        """Aktualny stan obrazu (niewypełnione piksele są czarne). Zawsze nowa macierz."""
        result = self._image_bgr.copy()
        if self._algo.empty:
            return result
        a = self._algo
        crop_rgb = np.clip(np.rint(a.img * 255.0), 0, 255).astype(np.uint8)
        crop_bgr = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2BGR)
        view = result[a.y0:a.y1, a.x0:a.x1]
        view[a.mask0] = crop_bgr[a.mask0]      # znane piksele zostają bit-w-bit
        return result

    def remaining_mask(self) -> np.ndarray:
        """Maska (uint8, 0/255) pikseli, które jeszcze nie zostały wypełnione."""
        h, w = self._image_bgr.shape[:2]
        mask = np.zeros((h, w), dtype=np.uint8)
        if not self._algo.empty:
            a = self._algo
            mask[a.y0:a.y1, a.x0:a.x1][a.unknown] = 255
        return mask

    def result_bgr(self) -> np.ndarray:
        return self.snapshot_bgr()


def criminisi_inpaint(image_bgr: np.ndarray, mask: np.ndarray, **kwargs) -> np.ndarray:
    """Wersja bez wizualizacji: od razu zwraca wynik (nowa macierz BGR)."""
    runner = CriminisiRunner(image_bgr, mask, **kwargs)
    while runner.step():
        pass
    if runner.remaining > 0:
        raise RuntimeError(
            f"Could not fill {runner.remaining} px - no matching source patch was found."
        )
    return runner.result_bgr()
