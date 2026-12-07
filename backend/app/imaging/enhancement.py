"""Categoría 1 · Mejora de imagen (Actividad 1).

Mejoras respecto al notebook original:
- Las curvas tonales actúan sobre la luminancia (HSV-V) por defecto -> sin tintes de color.
- Brillo con recorte a [0,1] (el original recortaba a 2).
- Logaritmo normalizado log(1+c·r)/log(1+c): no satura (el original llegaba a valores >100).
- Realce de bajas intensidades continuo (sin salto en el umbral).
- Combinaciones reales (el original ecualizaba dos veces y lo llamaba «normalización + ecualización»).
- Nuevas: gamma, CLAHE (contraste realmente local), reducción de ruido y pipeline recomendado.
"""
import numpy as np
from skimage import exposure
from skimage.restoration import denoise_tv_chambolle

from .common import apply_tone
from .registry import Result, p_bool, p_float, p_int, technique

KEEP = p_bool(
    "preservar_color",
    "Preservar color (operar solo en luminancia)",
    True,
    "Desactívalo para aplicar la curva por canal RGB, como en la actividad original (puede desplazar el color).",
)


@technique(
    id="brightness",
    category="enhancement",
    title="Ajuste de brillo",
    description="Suma una constante a la intensidad. Sube el nivel de negro y da un aspecto «velado»: no recupera detalle.",
    formula="s = clip(r + b, 0, 1)",
    origin="Actividad 1",
    params=[p_float("factor", "Incremento b", 0.2, 0.0, 0.8, 0.01), KEEP],
)
def brightness(img, factor, preservar_color):
    return Result(apply_tone(img, lambda v: v + factor, preservar_color))


@technique(
    id="log",
    category="enhancement",
    title="Transformación logarítmica",
    description="Expande las intensidades oscuras y comprime las claras. Ideal para imágenes muy oscuras; c controla la agresividad.",
    formula="s = log(1 + c·r) / log(1 + c)    (original: s = c·log(1 + r))",
    origin="Actividad 1",
    params=[
        p_float("c", "Constante c", 30.0, 1.0, 100.0, 1.0),
        p_bool("formula_original", "Usar fórmula original (c·log(1+r), sin normalizar)", False,
               "Con c alto satura a blanco: sirve para comparar con la actividad."),
        KEEP,
    ],
)
def log_transform(img, c, formula_original, preservar_color):
    if formula_original:
        f = lambda v: c * np.log1p(v)
    else:
        f = lambda v: np.log1p(c * v) / np.log1p(c)
    return Result(apply_tone(img, f, preservar_color))


@technique(
    id="gamma",
    category="enhancement",
    title="Corrección gamma",
    description="Curva de potencia. Con γ < 1 aclara las sombras de forma suave y controlada (técnica añadida).",
    formula="s = r ^ γ",
    origin="Mejora sobre Actividad 1",
    params=[p_float("gamma", "Gamma γ", 0.5, 0.1, 2.0, 0.05), KEEP],
)
def gamma(img, gamma, preservar_color):
    return Result(apply_tone(img, lambda v: np.power(np.clip(v, 0, 1), gamma), preservar_color))


@technique(
    id="hist_eq",
    category="enhancement",
    title="Ecualización de histograma",
    description="Redistribuye las intensidades para aplanar el histograma y maximizar el contraste global. Puede amplificar el ruido.",
    formula="s = CDF(r)",
    origin="Actividad 1",
    params=[p_int("nbins", "Número de bins", 256, 16, 256, 16), KEEP],
)
def hist_eq(img, nbins, preservar_color):
    return Result(apply_tone(img, lambda v: exposure.equalize_hist(v, nbins=nbins), preservar_color))


@technique(
    id="clahe",
    category="enhancement",
    title="CLAHE (ecualización adaptativa)",
    description="Ecualización por regiones con límite de contraste: realza el detalle local sin disparar el ruido ni quemar zonas.",
    formula="Ecualización por tiles con recorte del histograma (clip limit)",
    origin="Actividad 3 / mejora",
    params=[
        p_float("clip_limit", "Límite de contraste", 0.03, 0.005, 0.2, 0.005),
        p_int("cuadricula", "Divisiones por eje (tiles)", 8, 2, 16, 1),
        KEEP,
    ],
)
def clahe(img, clip_limit, cuadricula, preservar_color):
    h, w = img.shape[:2]
    k = (max(8, h // cuadricula), max(8, w // cuadricula))
    return Result(
        apply_tone(img, lambda v: exposure.equalize_adapthist(v, kernel_size=k, clip_limit=clip_limit), preservar_color)
    )


@technique(
    id="normalize",
    category="enhancement",
    title="Normalización lineal (min-max)",
    description="Estira linealmente el rango real [mín, máx] de la imagen a [0, 1].",
    formula="s = (r − mín) / (máx − mín)",
    origin="Actividad 1",
    params=[KEEP],
)
def normalize(img, preservar_color):
    def f(v):
        lo, hi = float(v.min()), float(v.max())
        return (v - lo) / (hi - lo) if hi > lo else v

    return Result(apply_tone(img, f, preservar_color))


@technique(
    id="stretch",
    category="enhancement",
    title="Expansión de contraste por percentiles",
    description="Recorta los extremos del histograma (outliers) y estira el resto. Más robusta que min-max.",
    formula="s = clip((r − P_low) / (P_high − P_low), 0, 1)",
    origin="Actividad 1",
    params=[
        p_float("p_bajo", "Percentil inferior", 2.0, 0.0, 40.0, 0.5),
        p_float("p_alto", "Percentil superior", 98.0, 60.0, 100.0, 0.5),
        KEEP,
    ],
)
def stretch(img, p_bajo, p_alto, preservar_color):
    def f(v):
        lo, hi = np.percentile(v, (p_bajo, p_alto))
        return (v - lo) / (hi - lo) if hi > lo else v

    return Result(apply_tone(img, f, preservar_color))


def _boost_low(v, factor, threshold):
    gain = 1.0 + (factor - 1.0) * np.clip((threshold - v) / max(threshold, 1e-6), 0.0, 1.0)
    return v * gain


@technique(
    id="low_boost",
    category="enhancement",
    title="Realce de intensidades bajas",
    description="Multiplica las intensidades por debajo de un umbral. Aquí la ganancia decae suavemente hasta 1 en el umbral (el original usaba un salto brusco que genera contornos falsos).",
    formula="s = r · (1 + (f − 1)·clip((T − r)/T, 0, 1))",
    origin="Actividad 1",
    params=[
        p_float("factor", "Factor f", 8.0, 1.0, 40.0, 0.5),
        p_float("umbral", "Umbral T", 0.3, 0.05, 1.0, 0.01),
        KEEP,
    ],
)
def low_boost(img, factor, umbral, preservar_color):
    return Result(apply_tone(img, lambda v: _boost_low(v, factor, umbral), preservar_color))


@technique(
    id="denoise",
    category="enhancement",
    title="Reducción de ruido (TV)",
    description="Suavizado por variación total que conserva bordes. Útil tras aclarar imágenes nocturnas, donde se amplifica el ruido.",
    formula="min_u ‖u − r‖² + w·TV(u)",
    origin="Mejora sobre Actividad 1",
    params=[p_float("peso", "Peso w", 0.1, 0.01, 0.5, 0.01)],
)
def denoise(img, peso):
    return Result(np.clip(denoise_tv_chambolle(img, weight=peso, channel_axis=-1), 0, 1).astype(np.float32))


@technique(
    id="combo_log_brightness",
    category="enhancement",
    title="Combinación: log + brillo",
    description="Logaritmo seguido de un ajuste de brillo (combinación de la Actividad 1).",
    formula="s = clip(log(1 + c·r)/log(1 + c) + b, 0, 1)",
    origin="Actividad 1",
    params=[
        p_float("c", "Constante c", 20.0, 1.0, 100.0, 1.0),
        p_float("factor", "Incremento b", 0.1, 0.0, 0.5, 0.01),
        KEEP,
    ],
)
def combo_log_brightness(img, c, factor, preservar_color):
    return Result(apply_tone(img, lambda v: np.log1p(c * v) / np.log1p(c) + factor, preservar_color))


@technique(
    id="combo_boost_stretch",
    category="enhancement",
    title="Combinación: realce de bajas + expansión",
    description="Realza sombras y luego estira por percentiles. Fue el mejor resultado visual de la Actividad 1.",
    formula="expansión(realce_bajas(r))",
    origin="Actividad 1",
    params=[
        p_float("factor", "Factor f", 8.0, 1.0, 40.0, 0.5),
        p_float("umbral", "Umbral T", 0.3, 0.05, 1.0, 0.01),
        p_float("p_bajo", "Percentil inferior", 2.0, 0.0, 40.0, 0.5),
        p_float("p_alto", "Percentil superior", 98.0, 60.0, 100.0, 0.5),
        KEEP,
    ],
)
def combo_boost_stretch(img, factor, umbral, p_bajo, p_alto, preservar_color):
    def f(v):
        b = _boost_low(v, factor, umbral)
        lo, hi = np.percentile(b, (p_bajo, p_alto))
        return (b - lo) / (hi - lo) if hi > lo else b

    return Result(apply_tone(img, f, preservar_color))


@technique(
    id="pipeline",
    category="enhancement",
    title="Pipeline recomendado (gamma → CLAHE → denoise)",
    description="Cadena propuesta para fotos nocturnas: aclarado suave, contraste local y limpieza de ruido, todo en luminancia para no alterar los colores.",
    formula="denoise(CLAHE(r^γ))",
    origin="Mejora sobre Actividad 1",
    params=[
        p_float("gamma", "Gamma γ", 0.45, 0.1, 1.0, 0.05),
        p_float("clip_limit", "Límite CLAHE", 0.02, 0.005, 0.2, 0.005),
        p_float("peso", "Peso de reducción de ruido", 0.08, 0.0, 0.5, 0.01),
    ],
)
def pipeline(img, gamma, clip_limit, peso):
    h, w = img.shape[:2]
    k = (max(8, h // 8), max(8, w // 8))
    out = apply_tone(
        img,
        lambda v: exposure.equalize_adapthist(np.power(np.clip(v, 0, 1), gamma), kernel_size=k, clip_limit=clip_limit),
        True,
    )
    if peso > 0:
        out = np.clip(denoise_tv_chambolle(out, weight=peso, channel_axis=-1), 0, 1).astype(np.float32)
    return Result(out)
