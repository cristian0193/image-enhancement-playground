"""Entrada/salida de imágenes: decodificación, conversión y PNG base64."""
import base64
from io import BytesIO

import numpy as np
from PIL import Image, ImageOps
from skimage.color import rgb2gray

MAX_SIDE = 2000  # lado máximo; imágenes mayores se reducen para mantener tiempos razonables


def decode_image(data: bytes) -> np.ndarray:
    """Bytes -> float32 RGB en [0, 1] (ignora canal alfa, aplica orientación EXIF)."""
    with Image.open(BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im)
        im = im.convert("RGB")
        if max(im.size) > MAX_SIDE:
            im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        return np.asarray(im, dtype=np.float32) / 255.0


def to_gray(img: np.ndarray) -> np.ndarray:
    return rgb2gray(img).astype(np.float32) if img.ndim == 3 else img


def to_uint8(img: np.ndarray) -> np.ndarray:
    return (np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def to_png_b64(img: np.ndarray) -> str:
    buf = BytesIO()
    Image.fromarray(to_uint8(img)).save(buf, format="PNG", optimize=False)
    return base64.b64encode(buf.getvalue()).decode("ascii")
