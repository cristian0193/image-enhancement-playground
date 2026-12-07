"""Categoría 2 · Filtros espaciales y morfológicos (Actividad 2).

Mejoras respecto al notebook original:
- Todo se calcula en escala de grises float (el original convolucionaba un uint8 RGB con un
  kernel 2D -> desbordamiento y resultados ruidosos).
- Canny con umbrales por cuantiles del gradiente (independiente del brillo de la imagen).
- Laplaciano precedido de suavizado gaussiano (LoG), mucho menos ruidoso.
- Contornos superpuestos sobre la imagen original.
"""
import numpy as np
from scipy import ndimage as ndi
from skimage import filters as skf
from skimage import morphology as morph
from skimage.feature import canny as sk_canny

from .common import norm01
from .io_utils import to_gray
from .registry import Result, p_float, p_int, p_select, technique

COLORS = {"rojo": (1.0, 0.15, 0.15), "verde": (0.1, 1.0, 0.3), "amarillo": (1.0, 0.9, 0.1), "cian": (0.1, 0.9, 1.0)}

CANNY_PARAMS = [
    p_float("sigma", "Sigma (suavizado)", 1.5, 0.5, 5.0, 0.1),
    p_float("q_bajo", "Cuantil umbral bajo", 0.75, 0.3, 0.98, 0.01, "Fracción del gradiente por debajo de la cual se descarta."),
    p_float("q_alto", "Cuantil umbral alto", 0.93, 0.5, 0.995, 0.005, "Borde «seguro»; los intermedios se conservan si conectan con uno seguro."),
]


def _edges(gray, sigma, q_bajo, q_alto):
    q_alto = max(q_alto, q_bajo + 0.01)
    return sk_canny(gray, sigma=sigma, low_threshold=q_bajo, high_threshold=min(q_alto, 0.999), use_quantiles=True)


@technique(
    id="white_tophat",
    category="filters",
    title="Top-Hat blanco",
    description="Imagen − apertura. Resalta estructuras claras más pequeñas que el elemento estructurante y elimina el fondo.",
    formula="WTH(f) = f − (f ∘ B)",
    origin="Actividad 2",
    params=[p_int("radio", "Radio del disco B", 15, 2, 60)],
)
def white_tophat(img, radio):
    g = to_gray(img)
    return Result(norm01(morph.white_tophat(g, morph.disk(radio))))


@technique(
    id="black_tophat",
    category="filters",
    title="Bottom-Hat (Top-Hat negro)",
    description="Cierre − imagen. Resalta estructuras oscuras pequeñas (huecos, fisuras, espacios entre huesos).",
    formula="BTH(f) = (f • B) − f",
    origin="Actividad 2",
    params=[p_int("radio", "Radio del disco B", 15, 2, 60)],
)
def black_tophat(img, radio):
    g = to_gray(img)
    return Result(norm01(morph.black_tophat(g, morph.disk(radio))))


@technique(
    id="open_close",
    category="filters",
    title="Apertura + Cierre",
    description="Suaviza la imagen eliminando detalles claros pequeños (apertura) y oscuros pequeños (cierre).",
    formula="(f ∘ B) • B",
    origin="Actividad 2",
    params=[p_int("radio", "Radio del disco B", 2, 1, 20)],
)
def open_close(img, radio):
    g = to_gray(img)
    se = morph.disk(radio)
    return Result(morph.closing(morph.opening(g, se), se))


@technique(
    id="canny",
    category="filters",
    title="Detector de bordes Canny",
    description="Gradiente + supresión de no máximos + doble umbral con histéresis. Da bordes finos y conectados.",
    formula="Gauss(σ) → |∇f| → NMS → histéresis",
    origin="Actividad 2",
    params=CANNY_PARAMS,
)
def canny(img, sigma, q_bajo, q_alto):
    e = _edges(to_gray(img), sigma, q_bajo, q_alto)
    return Result(e.astype(np.float32), metrics={"Píxeles de borde": int(e.sum()), "Densidad de bordes": f"{100 * e.mean():.2f} %"})


@technique(
    id="contours",
    category="filters",
    title="Contornos superpuestos (Canny)",
    description="Dibuja los bordes detectados sobre la imagen original para ver exactamente qué contorno encuentra el algoritmo.",
    formula="img + dilate(Canny(img))",
    origin="Actividad 2",
    params=CANNY_PARAMS
    + [
        p_int("grosor", "Grosor del trazo (px)", 1, 1, 5),
        p_select("color", "Color del contorno", "rojo", list(COLORS)),
    ],
)
def contours(img, sigma, q_bajo, q_alto, grosor, color):
    e = _edges(to_gray(img), sigma, q_bajo, q_alto)
    if grosor > 1:
        e = ndi.binary_dilation(e, structure=morph.disk(grosor // 2 + 0))
    out = img.copy()
    out[e] = COLORS[color]
    return Result(out, extras=[("Mapa de bordes", e.astype(np.float32))], metrics={"Píxeles de borde": int(e.sum())})


def _grad(gray, sigma, op):
    if sigma > 0:
        gray = skf.gaussian(gray, sigma=sigma)
    return norm01(op(gray))


@technique(
    id="sobel",
    category="filters",
    title="Filtro Sobel",
    description="Magnitud del gradiente con máscaras 3×3 que suavizan en la dirección ortogonal.",
    formula="|∇f| = √(Gx² + Gy²)",
    origin="Actividad 2",
    params=[p_float("sigma", "Suavizado previo σ (0 = ninguno)", 0.0, 0.0, 4.0, 0.1)],
)
def sobel(img, sigma):
    return Result(_grad(to_gray(img), sigma, skf.sobel))


@technique(
    id="prewitt",
    category="filters",
    title="Filtro Prewitt",
    description="Similar a Sobel pero con pesos uniformes; algo más sensible al ruido.",
    formula="|∇f| con máscaras de Prewitt",
    origin="Actividad 2",
    params=[p_float("sigma", "Suavizado previo σ (0 = ninguno)", 0.0, 0.0, 4.0, 0.1)],
)
def prewitt(img, sigma):
    return Result(_grad(to_gray(img), sigma, skf.prewitt))


@technique(
    id="roberts",
    category="filters",
    title="Filtro Roberts",
    description="Gradiente con máscaras 2×2 diagonales; muy localizado pero muy sensible al ruido.",
    formula="|∇f| con máscaras de Roberts",
    origin="Actividad 2",
    params=[p_float("sigma", "Suavizado previo σ (0 = ninguno)", 0.0, 0.0, 4.0, 0.1)],
)
def roberts(img, sigma):
    return Result(_grad(to_gray(img), sigma, skf.roberts))


@technique(
    id="laplacian",
    category="filters",
    title="Laplaciano (LoG)",
    description="Segunda derivada: realza bordes y detalles finos. Se suaviza antes con una gaussiana para no amplificar el ruido.",
    formula="∇²(G_σ * f), kernel [[0,−1,0],[−1,4,−1],[0,−1,0]]",
    origin="Actividad 2",
    params=[p_float("sigma", "Suavizado previo σ", 1.0, 0.0, 4.0, 0.1)],
)
def laplacian(img, sigma):
    g = to_gray(img)
    if sigma > 0:
        g = skf.gaussian(g, sigma=sigma)
    k = np.array([[0, -1, 0], [-1, 4, -1], [0, -1, 0]], np.float32)
    return Result(norm01(np.abs(ndi.convolve(g, k, mode="reflect"))))
