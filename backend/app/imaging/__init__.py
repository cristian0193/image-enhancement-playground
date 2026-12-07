import time
from typing import Any, Dict

import numpy as np

from . import enhancement, filters, segmentation  # noqa: F401  (registran las técnicas)
from .common import histogram_image, image_stats
from .registry import CATEGORIES, REGISTRY, Result, Technique, coerce_params

__all__ = ["CATEGORIES", "REGISTRY", "run_technique"]


def run_technique(tech: Technique, img: np.ndarray, raw_params: Dict[str, Any]):
    params = coerce_params(tech, raw_params)
    t0 = time.perf_counter()
    res: Result = tech.fn(img, **params)
    elapsed = (time.perf_counter() - t0) * 1000

    if tech.category == "enhancement":
        a, b = image_stats(img), image_stats(res.image)
        res.metrics.update(
            {
                "Brillo medio": f"{a['mean']:.3f} → {b['mean']:.3f}",
                "Contraste (desv. est.)": f"{a['rms']:.3f} → {b['rms']:.3f}",
                "Entropía (bits)": f"{a['entropy']:.2f} → {b['entropy']:.2f}",
            }
        )
        res.extras[0:0] = [
            ("Histograma de luminancia · original", histogram_image(img, color=(0.62, 0.64, 0.69))),
            ("Histograma de luminancia · resultado", histogram_image(res.image)),
        ]
    res.metrics["Tiempo (ms)"] = round(elapsed, 1)
    return params, res
