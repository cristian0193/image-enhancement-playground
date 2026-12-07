"""Categoría 3 · Segmentación (Actividad 3, deforestación en Jamanxim).

Mejoras respecto al notebook original:
- Polaridad unificada: máscara blanca = zona deforestada (el original la invertía en algunas celdas).
- ROI: se excluyen etiqueta del año, barra de escala y nubes, que el original contaba como deforestación.
- Otsu calculado solo dentro del ROI y con umbral manual opcional (comparable entre años).
- Índice de color ExG (verde en exceso) además del gris, más robusto que el brillo.
- K-means con selección automática del clúster de «suelo expuesto» (el original no usaba las máscaras).
- Watershed sobre transformada de distancia con ``min_distance`` (el original usaba picos 3×3 -> sobresegmentación).
- Área en km² y porcentaje del ROI como métricas.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.cluster.vq import kmeans2, vq
from skimage import filters as skf
from skimage import morphology as morph
from skimage import segmentation as seg
from skimage.color import label2rgb
from skimage.feature import peak_local_max

from .common import fill_small_holes, remove_small
from .io_utils import to_gray
from .registry import Result, p_bool, p_float, p_int, technique

SCALE = [
    p_float("escala_km", "Barra de escala (km)", 20.0, 1.0, 200.0, 1.0, "Longitud real de la barra de escala de la imagen."),
    p_float("escala_px", "Barra de escala (px)", 51.0, 5.0, 500.0, 1.0, "Longitud de esa barra en píxeles."),
]
ROI = p_bool(
    "excluir_marcas", "Excluir etiqueta, escala y nubes", True,
    "Ignora esquinas con texto/escala (series NASA) y píxeles casi blancos (nubes).",
)
CLEAN = [
    p_int("min_obj", "Eliminar objetos < (px)", 800, 0, 5000, 50),
    p_int("min_hueco", "Rellenar huecos < (px)", 200, 0, 5000, 50),
    p_int("cierre", "Radio de cierre", 3, 0, 10),
]


def _roi(img, excluir):
    h, w = img.shape[:2]
    roi = np.ones((h, w), bool)
    if excluir:
        roi[: int(0.06 * h), int(0.85 * w):] = False  # año
        roi[int(0.94 * h):, int(0.84 * w):] = False  # barra de escala / norte
        clouds = ndi.binary_dilation(img.min(axis=2) > 0.75, structure=morph.disk(3))
        roi &= ~clouds
    return roi


def _clean(mask, min_obj, min_hueco, cierre):
    mask = remove_small(mask, min_obj)
    mask = fill_small_holes(mask, min_hueco)
    if cierre > 0:
        mask = ndi.binary_closing(mask, structure=morph.disk(cierre))
    return mask


def _finish(img, mask, roi, escala_km, escala_px, extras=None, metrics=None, title="Zona deforestada"):
    mask = mask & roi
    km2_px = (escala_km / escala_px) ** 2
    n = int(mask.sum())
    overlay = img.copy()
    tint = np.array([1.0, 0.25, 0.1], np.float32)
    overlay[mask] = overlay[mask] * 0.45 + tint * 0.55
    overlay[seg.find_boundaries(mask, mode="inner")] = (1.0, 1.0, 0.0)
    overlay[~roi] = overlay[~roi] * 0.35  # ROI excluido atenuado
    m = {
        "Área segmentada (km²)": round(n * km2_px, 2),
        "% del área analizada": f"{100 * n / max(int(roi.sum()), 1):.2f} %",
        "Píxeles segmentados": n,
        "km² por píxel": round(km2_px, 4),
    }
    m.update(metrics or {})
    ex = [(title + " (superpuesta)", overlay)] + (extras or [])
    return Result(mask.astype(np.float32), extras=ex, metrics=m)


def _threshold(gray, roi, manual):
    return float(manual) if manual > 0 else float(skf.threshold_otsu(gray[roi]))


@technique(
    id="otsu",
    category="segmentation",
    title="Umbral global (Otsu)",
    description="Elige el umbral que maximiza la varianza entre clases. Con umbral manual puedes usar el mismo valor en todos los años para que las áreas sean comparables.",
    formula="T = argmax σ²_entre(T);  máscara = gris > T",
    origin="Actividad 3",
    params=[
        p_float("umbral_manual", "Umbral manual (0 = Otsu automático)", 0.0, 0.0, 1.0, 0.005),
        p_bool("claro_es_objeto", "Zona deforestada = píxeles claros", True),
        ROI,
    ]
    + SCALE,
)
def otsu(img, umbral_manual, claro_es_objeto, excluir_marcas, escala_km, escala_px):
    g, roi = to_gray(img), _roi(img, excluir_marcas)
    t = _threshold(g, roi, umbral_manual)
    mask = (g > t) if claro_es_objeto else (g < t)
    return _finish(img, mask, roi, escala_km, escala_px, metrics={"Umbral usado": round(t, 4)})


@technique(
    id="adaptive",
    category="segmentation",
    title="Umbral adaptativo (local)",
    description="Compara cada píxel con la media de su vecindario. Útil con iluminación irregular; en bosque homogéneo tiende a segmentar textura.",
    formula="máscara = gris > media_local(bloque) − offset",
    origin="Actividad 3",
    params=[
        p_int("bloque", "Tamaño de bloque (impar)", 35, 3, 151, 2),
        p_float("offset", "Offset", 0.01, -0.2, 0.2, 0.005),
        ROI,
    ]
    + SCALE,
)
def adaptive(img, bloque, offset, excluir_marcas, escala_km, escala_px):
    bloque += 1 - bloque % 2
    g, roi = to_gray(img), _roi(img, excluir_marcas)
    mask = g > skf.threshold_local(g, bloque, offset=offset)
    return _finish(img, mask, roi, escala_km, escala_px, metrics={"Tamaño de bloque": bloque})


@technique(
    id="otsu_clean",
    category="segmentation",
    title="Otsu + morfología",
    description="Otsu seguido de eliminación de objetos pequeños, relleno de huecos y cierre. Es el método usado para calcular el área en la Actividad 3.",
    formula="cierre(rellenar(quitar_pequeños(gris > T_Otsu)))",
    origin="Actividad 3",
    params=[p_float("umbral_manual", "Umbral manual (0 = Otsu automático)", 0.0, 0.0, 1.0, 0.005), ROI] + CLEAN + SCALE,
)
def otsu_clean(img, umbral_manual, excluir_marcas, min_obj, min_hueco, cierre, escala_km, escala_px):
    g, roi = to_gray(img), _roi(img, excluir_marcas)
    t = _threshold(g, roi, umbral_manual)
    mask = _clean((g > t) & roi, min_obj, min_hueco, cierre)
    return _finish(img, mask, roi, escala_km, escala_px, metrics={"Umbral usado": round(t, 4)})


@technique(
    id="exg",
    category="segmentation",
    title="Índice de color ExG + Otsu",
    description="Usa el exceso de verde (2G − R − B sobre coordenadas cromáticas) en vez del brillo: separa vegetación de suelo expuesto aunque la iluminación varíe.",
    formula="ExG = 2g′ − r′ − b′;  deforestado = ExG < T_Otsu",
    origin="Mejora sobre Actividad 3",
    params=[ROI] + CLEAN + SCALE,
)
def exg(img, excluir_marcas, min_obj, min_hueco, cierre, escala_km, escala_px):
    roi = _roi(img, excluir_marcas)
    s = img.sum(axis=2) + 1e-6
    r, g, b = img[..., 0] / s, img[..., 1] / s, img[..., 2] / s
    idx = 2 * g - r - b
    t = float(skf.threshold_otsu(idx[roi]))
    mask = _clean((idx < t) & roi, min_obj, min_hueco, cierre)
    lo, hi = np.percentile(idx[roi], (1, 99))
    idx_vis = np.clip((idx - lo) / max(hi - lo, 1e-6), 0, 1)
    return _finish(img, mask, roi, escala_km, escala_px, extras=[("Índice ExG", idx_vis.astype(np.float32))],
                   metrics={"Umbral ExG": round(t, 4)})


@technique(
    id="kmeans",
    category="segmentation",
    title="K-means (color RGB)",
    description="Agrupa los píxeles por color en k clústeres. Se elige como «deforestado» el clúster más seco (mayor R − G). El resultado coloreado muestra todos los clústeres.",
    formula="min Σ ‖x − μ_c‖²",
    origin="Actividad 3",
    params=[p_int("k", "Número de clústeres k", 3, 2, 6), ROI] + CLEAN + SCALE,
)
def kmeans(img, k, excluir_marcas, min_obj, min_hueco, cierre, escala_km, escala_px):
    roi = _roi(img, excluir_marcas)
    h, w = img.shape[:2]
    px = img.reshape(-1, 3).astype(np.float64)
    sample = px[roi.ravel()]
    if len(sample) > 40000:
        sample = sample[np.random.default_rng(42).choice(len(sample), 40000, replace=False)]
    centroids, _ = kmeans2(sample, k, minit="++", seed=42)
    labels = vq(px, centroids)[0].reshape(h, w)
    soil = int(np.argmax(centroids[:, 0] - centroids[:, 1]))
    mask = _clean((labels == soil) & roi, min_obj, min_hueco, cierre)
    quant = centroids[labels].astype(np.float32)
    res = _finish(img, mask, roi, escala_km, escala_px, extras=[("Clústeres (color medio)", quant)],
                  metrics={"Clúster elegido": f"{soil + 1} de {k}"})
    return res


@technique(
    id="watershed",
    category="segmentation",
    title="Watershed (parches)",
    description="Separa los claros de deforestación en parches individuales: transformada de distancia → marcadores → cuenca. Cuenta y colorea cada parche.",
    formula="watershed(−dist(máscara), marcadores = máximos locales)",
    origin="Actividad 3",
    params=[p_int("distancia_min", "Distancia mínima entre centros (px)", 7, 2, 40), ROI] + CLEAN + SCALE,
)
def watershed(img, distancia_min, excluir_marcas, min_obj, min_hueco, cierre, escala_km, escala_px):
    g, roi = to_gray(img), _roi(img, excluir_marcas)
    t = _threshold(g, roi, 0.0)
    mask = _clean((g > t) & roi, min_obj, min_hueco, cierre)
    dist = ndi.distance_transform_edt(mask)
    peaks = peak_local_max(dist, min_distance=distancia_min, threshold_abs=1.5, labels=mask.astype(int))
    markers = np.zeros(mask.shape, int)
    markers[tuple(peaks.T)] = np.arange(1, len(peaks) + 1)
    labels = seg.watershed(-dist, markers, mask=mask)
    colored = label2rgb(labels, image=g, bg_label=0, alpha=0.65).astype(np.float32)
    res = _finish(img, mask, roi, escala_km, escala_px, metrics={"Parches detectados": int(labels.max())})
    res.extras.insert(0, ("Parches (watershed)", colored))
    res.image = colored
    return res
