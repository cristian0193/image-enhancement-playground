"""Registro de técnicas de procesamiento de imagen.

Cada técnica se declara con ``@technique(...)``. El catálogo que consume el
frontend (``GET /api/techniques``) y los controles de parámetros se generan
automáticamente desde este registro: añadir una técnica = escribir una función
y decorarla.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

CATEGORIES: Dict[str, Dict[str, str]] = {
    "enhancement": {
        "title": "Mejora de imagen",
        "description": "Operaciones elementales sobre imágenes oscuras: brillo, logaritmo, gamma, histograma y contraste (Actividad 1).",
    },
    "filters": {
        "title": "Filtros y contornos",
        "description": "Filtros espaciales y morfológicos, detección de bordes y contornos (Actividad 2).",
    },
    "segmentation": {
        "title": "Segmentación",
        "description": "Segmentación por umbral, color, K-means y watershed con cálculo de área (Actividad 3).",
    },
}


@dataclass
class Param:
    name: str
    label: str
    type: str  # float | int | bool | select
    default: Any
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None
    options: Optional[List[str]] = None
    help: str = ""


def p_float(name, label, default, min, max, step=0.01, help=""):
    return Param(name, label, "float", default, min, max, step, None, help)


def p_int(name, label, default, min, max, step=1, help=""):
    return Param(name, label, "int", default, min, max, step, None, help)


def p_bool(name, label, default, help=""):
    return Param(name, label, "bool", default, help=help)


def p_select(name, label, default, options, help=""):
    return Param(name, label, "select", default, options=options, help=help)


@dataclass
class Result:
    image: np.ndarray  # float [0,1], 2D (gris) o 3D (RGB)
    extras: List[Tuple[str, np.ndarray]] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Technique:
    id: str
    category: str
    title: str
    description: str
    formula: str
    origin: str
    params: List[Param]
    fn: Callable[..., Result]


REGISTRY: Dict[str, Technique] = {}


def technique(*, id, category, title, description, formula="", origin="", params=None):
    def deco(fn):
        if id in REGISTRY:
            raise ValueError(f"Técnica duplicada: {id}")
        REGISTRY[id] = Technique(id, category, title, description, formula, origin, params or [], fn)
        return fn

    return deco


def coerce_params(tech: Technique, raw: Dict[str, Any]) -> Dict[str, Any]:
    """Valida y convierte los parámetros recibidos; usa el valor por defecto si falta o es inválido."""
    out: Dict[str, Any] = {}
    for p in tech.params:
        v = raw.get(p.name, p.default)
        try:
            if p.type == "bool":
                v = v if isinstance(v, bool) else str(v).lower() in ("1", "true", "yes", "si", "sí", "on")
            elif p.type == "int":
                v = int(round(float(v)))
            elif p.type == "float":
                v = float(v)
            elif p.type == "select":
                v = str(v)
                if p.options and v not in p.options:
                    v = p.default
        except (TypeError, ValueError):
            v = p.default
        if p.type in ("int", "float"):
            if p.min is not None:
                v = max(p.min, v)
            if p.max is not None:
                v = min(p.max, v)
        out[p.name] = v
    return out
