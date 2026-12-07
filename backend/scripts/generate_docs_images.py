"""Genera las imágenes de ejemplo (original vs. resultado) usadas en el README -> docs/*.jpg"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.datasets.samples import sample_path  # noqa: E402
from app.imaging import REGISTRY, run_technique  # noqa: E402
from app.imaging.io_utils import decode_image, to_uint8  # noqa: E402

OUT = ROOT.parent / "docs"
H = 380


def _font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _panel(arr, label):
    im = Image.fromarray(to_uint8(arr)).convert("RGB")
    im = im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = _font(16)
    w = d.textlength(label, font=f)
    d.rectangle([6, 6, 6 + w + 12, 32], fill=(0, 0, 0))
    d.text((12, 8), label, fill=(255, 255, 255), font=f)
    return im


def make(name, category, sample, technique, params=None, extra_idx=None, label=None):
    img = decode_image(sample_path(category, sample).read_bytes())
    _, res = run_technique(REGISTRY[technique], img, params or {})
    out = res.extras[extra_idx][1] if extra_idx is not None else res.image
    a, b = _panel(img, "Original"), _panel(out, label or REGISTRY[technique].title)
    canvas = Image.new("RGB", (a.width + b.width + 6, H), (24, 24, 27))
    canvas.paste(a, (0, 0))
    canvas.paste(b, (a.width + 6, 0))
    OUT.mkdir(exist_ok=True)
    canvas.save(OUT / f"{name}.jpg", quality=85, optimize=True)
    print("ok", name, canvas.size)


if __name__ == "__main__":
    make("enhancement-log", "enhancement", "dark_1", "log", {"c": 30}, label="Logaritmo (c=30)")
    make("enhancement-clahe", "enhancement", "dark_2", "pipeline", label="Pipeline gamma→CLAHE→denoise")
    make("enhancement-combo", "enhancement", "dark_3", "combo_boost_stretch", label="Realce de bajas + expansión")
    make("filters-contours", "filters", "mri_cerebro", "contours", label="Contornos Canny")
    make("filters-tophat", "filters", "rx_mano", "black_tophat", label="Bottom-Hat")
    make("segmentation-otsu", "segmentation", "jamanxim_2019", "otsu_clean", extra_idx=0, label="Otsu + morfología (área)")
    make("segmentation-kmeans", "segmentation", "jamanxim_2019", "kmeans", extra_idx=1, label="K-means (k=3)")
    make("segmentation-watershed", "segmentation", "jamanxim_2019", "watershed", label="Watershed (parches)")
