"""Utilidades compartidas por las técnicas."""
import numpy as np
from scipy import ndimage as ndi
from skimage.color import hsv2rgb, rgb2hsv
from skimage.measure import shannon_entropy

from .io_utils import to_gray, to_uint8


def apply_tone(img: np.ndarray, fn, preserve_color: bool = True) -> np.ndarray:
    """Aplica una curva tonal ``fn`` sobre la luminancia (canal V de HSV) o por canal RGB.

    Operar solo sobre V conserva tono y saturación; hacerlo por canal RGB (como en la
    actividad original) desplaza los colores (tintes magenta/violeta en imágenes nocturnas).
    """
    if preserve_color:
        hsv = rgb2hsv(img)
        hsv[..., 2] = np.clip(fn(hsv[..., 2]), 0.0, 1.0)
        return hsv2rgb(hsv).astype(np.float32)
    return np.clip(fn(img), 0.0, 1.0).astype(np.float32)


def norm01(x: np.ndarray, percentile: float = 99.5) -> np.ndarray:
    """Escala a [0,1] usando un percentil alto para que el resultado sea visible."""
    hi = float(np.percentile(x, percentile))
    if hi <= 1e-8:
        hi = float(x.max()) or 1.0
    return np.clip(x / hi, 0.0, 1.0).astype(np.float32)


def remove_small(mask: np.ndarray, min_size: int) -> np.ndarray:
    """Elimina componentes conexas con menos de ``min_size`` píxeles."""
    if min_size <= 0 or not mask.any():
        return mask
    lab, _ = ndi.label(mask)
    keep = np.bincount(lab.ravel()) >= min_size
    keep[0] = False
    return keep[lab]


def fill_small_holes(mask: np.ndarray, size: int) -> np.ndarray:
    """Rellena huecos de fondo menores a ``size`` píxeles."""
    if size <= 0:
        return mask
    return ~remove_small(~mask, size)


def image_stats(img: np.ndarray) -> dict:
    g = to_gray(img)
    return {
        "mean": float(g.mean()),
        "rms": float(g.std()),
        "entropy": float(shannon_entropy(to_uint8(g))),
    }


def histogram_image(img: np.ndarray, color=(0.23, 0.51, 0.96), bins: int = 128, h: int = 180, bar: int = 4) -> np.ndarray:
    """Histograma de luminancia de una imagen (escala logarítmica en el eje de frecuencia)."""
    w = bins * bar
    canvas = np.zeros((h, w, 3), np.float32) + np.array([0.09, 0.09, 0.11], np.float32)
    counts, _ = np.histogram(to_gray(img), bins=bins, range=(0, 1))
    heights = (np.log1p(counts) / max(np.log1p(counts.max()), 1e-9) * (h - 4)).astype(int)
    col = np.array(color, np.float32)
    for i, hh in enumerate(heights):
        if hh > 0:
            canvas[h - hh : h, i * bar : (i + 1) * bar - 1] = col
    return canvas
