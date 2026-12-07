# Image Enhancement Playground

Playground académico de **visión artificial clásica** (Maestría en Visión Artificial): eliges una técnica de
procesamiento de imagen, ajustas sus parámetros y **comparas la imagen original con el resultado** lado a lado o con un deslizador.

Reúne y mejora el código de tres actividades del curso:

| Categoría | Actividad de origen | Qué resuelve |
|---|---|---|
| **Mejora de imagen** | Act. 1 · Operaciones elementales | Aclarar y dar contraste a fotos nocturnas (The Dark Face) |
| **Filtros y contornos** | Act. 2 · Filtros espaciales y morfológicos | Resaltar bordes y estructuras en imágenes médicas (MRI, rayos X) |
| **Segmentación** | Act. 3 · Deforestación en el Amazonas | Segmentar zonas deforestadas en imágenes Landsat y calcular su área en km² |

Arquitectura inspirada en [yolo26-vision-playground](https://github.com/cristian0193/yolo26-vision-playground):
backend **FastAPI**, frontend **React + Vite + Tailwind**, un único endpoint multipart y un selector alimentado por el catálogo del backend.
Aquí no hay redes neuronales: todo son técnicas clásicas con NumPy, SciPy y scikit-image.

## Ejemplos

**Mejora de imagen** · transformación logarítmica sobre una foto casi negra

![Logaritmo](docs/enhancement-log.jpg)

**Mejora de imagen** · pipeline recomendado (gamma → CLAHE → reducción de ruido), con colores naturales

![Pipeline](docs/enhancement-clahe.jpg)

**Mejora de imagen** · realce de intensidades bajas + expansión de contraste

![Combinación](docs/enhancement-combo.jpg)

**Filtros y contornos** · contornos de Canny superpuestos sobre una resonancia magnética

![Contornos](docs/filters-contours.jpg)

**Filtros y contornos** · Bottom-Hat (estructuras oscuras) sobre una radiografía de mano

![Bottom-Hat](docs/filters-tophat.jpg)

**Segmentación** · Otsu + morfología sobre Jamanxim 2019 (zona deforestada en naranja + área en km²)

![Otsu](docs/segmentation-otsu.jpg)

**Segmentación** · K-means (k=3) por color y watershed para separar parches

![K-means](docs/segmentation-kmeans.jpg)
![Watershed](docs/segmentation-watershed.jpg)

> Las imágenes de `docs/` se regeneran con `python backend/scripts/generate_docs_images.py`.

## Arranque

```powershell
# Backend (Python 3.10+)
cd backend
python -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\python run.py            # http://127.0.0.1:8000  (docs en /docs)

# Frontend (Node 18+), en otra terminal
cd frontend
npm install
npm run dev                           # http://localhost:5173
```

**Un solo puerto (para compartir):** tras `npm run build` en `frontend/`, el backend sirve también la interfaz en `http://127.0.0.1:8000`;
así basta exponer ese puerto (p. ej. con un túnel como `cloudflared tunnel --url http://127.0.0.1:8000`) para enseñar la app completa.

Tests: `cd backend; venv\Scripts\python -m pytest -q` (ejecuta todas las técnicas sobre las imágenes de ejemplo y prueba la API).

## Cómo se usa
1. Elige **categoría → técnica**. Verás su descripción y su fórmula.
2. Ajusta los **parámetros** (sliders generados por el backend). Con «Reaplicar al ajustar» el resultado se actualiza solo.
3. Elige una **imagen de ejemplo** o sube la tuya (PNG/JPG/WebP/BMP/TIFF, máx. 15 MB).
4. Compara en **Lado a lado** o **Deslizador** (Ctrl + rueda para zoom, arrastra para mover).
5. Lee las **métricas**: brillo, contraste, entropía e histogramas (original y resultado) en mejora; área en km² y % en segmentación.

---

# Contexto: las técnicas

Todas las imágenes se procesan como `float32` RGB en [0, 1]. *r* es la intensidad de entrada y *s* la de salida.

## 1 · Mejora de imagen (imágenes oscuras)

Las fotos nocturnas concentran casi todos los píxeles en valores bajos: el histograma queda «pegado» a la izquierda.
Las técnicas de esta categoría son **operaciones punto a punto**: cada píxel se transforma por separado con una curva *s = T(r)*,
sin mirar a sus vecinos. Son rápidas, pero no pueden recuperar información que la cámara no capturó (y amplifican el ruido).

| Técnica | Fórmula | Cuándo usarla / límites |
|---|---|---|
| **Brillo** | `s = clip(r + b)` | Sube todo por igual; da aspecto «velado» y no recupera detalle |
| **Logaritmo** | `s = log(1 + c·r) / log(1 + c)` | Expande sombras y comprime luces; ideal para imágenes muy oscuras. Un `c` alto aclara más y sube el ruido |
| **Gamma** | `s = r^γ` | Con γ < 1 aclara de forma suave y controlada; la más natural de las curvas simples |
| **Ecualización de histograma** | `s = CDF(r)` | Aplana el histograma: máximo contraste global. Puede quemar zonas y disparar el ruido |
| **CLAHE** | ecualización por *tiles* con recorte (`clip limit`) | Contraste **local** sin amplificar tanto el ruido: es la base del pipeline recomendado |
| **Normalización min-max** | `s = (r − mín)/(máx − mín)` | Estira el rango real a [0, 1]; frágil ante un solo píxel extremo |
| **Expansión por percentiles** | `s = clip((r − P_low)/(P_high − P_low))` | Como min-max pero ignorando los extremos (outliers) |
| **Realce de intensidades bajas** | `s = r·(1 + (f−1)·clip((T−r)/T))` | Multiplica solo las sombras, con transición suave hasta el umbral *T* |
| **Reducción de ruido (TV)** | `min ‖u−r‖² + w·TV(u)` | Suaviza conservando bordes; conviene tras aclarar |
| **Pipeline recomendado** | `denoise(CLAHE(r^γ))` | Aclara, da contraste local y limpia, todo en luminancia |

**Luminancia vs. RGB.** Por defecto las curvas se aplican solo al canal **V** (HSV) y se conservan tono y saturación.
Hacerlo por canal RGB (como en la actividad original) cambia la proporción entre colores y produce tintes magenta/violeta; la casilla
«Preservar color» permite comparar ambos enfoques.

**Métricas.** *Brillo medio* (media de la luminancia), *contraste* (desviación estándar) y *entropía de Shannon* (bits por píxel: cuánta
información tonal hay). Una mejora real suele subir las tres. Los **histogramas** de luminancia (escala logarítmica) del original y del resultado
se muestran por separado.

## 2 · Filtros y contornos (imágenes médicas)

Aquí se usan **vecindades**: el valor de un píxel depende de los de su alrededor. Hay dos familias.

**Detectores de bordes** (basados en el gradiente ∇f, que es grande donde la intensidad cambia bruscamente):
- **Sobel, Prewitt, Roberts**: magnitud del gradiente con máscaras de 3×3 (Sobel y Prewitt) o 2×2 diagonales (Roberts). Sobel pondera más el centro y tolera mejor el ruido; Roberts es muy localizado pero muy ruidoso. Se puede suavizar antes con una gaussiana (σ).
- **Laplaciano (LoG)**: segunda derivada, `∇²(G_σ * f)`. Responde a bordes y detalles finos, pero amplifica el ruido si no se suaviza antes.
- **Canny**: gaussiana → gradiente → supresión de no máximos (bordes de 1 px) → **histéresis** con dos umbrales: un borde débil solo se conserva si está conectado a uno fuerte.
  Los umbrales se expresan como **cuantiles del gradiente**, así funcionan igual con imágenes claras u oscuras.
- **Contornos superpuestos**: dibuja los bordes de Canny sobre la imagen original para ver qué «contorno» encuentra el algoritmo.

**Operadores morfológicos** (con un elemento estructurante *B*, aquí un disco de radio *r*):
- **Apertura** `f ∘ B` (erosión → dilatación): elimina detalles claros pequeños. **Cierre** `f • B` (dilatación → erosión): elimina detalles oscuros pequeños.
- **Top-Hat blanco** `f − (f ∘ B)`: deja estructuras **claras** más pequeñas que *B* y quita el fondo (útil para huesos, lesiones brillantes).
- **Bottom-Hat** `(f • B) − f`: deja estructuras **oscuras** pequeñas (huecos, fisuras, espacios entre huesos).
- El radio *r* decide qué tamaño de estructura se considera «detalle».

## 3 · Segmentación (deforestación en Jamanxim)

Objetivo: separar píxeles de **suelo expuesto** (deforestado, claro/marrón) del **bosque** (verde oscuro) y medir su extensión.
La escala de las imágenes NASA es 20 km ≈ 51 px → cada píxel cubre ≈ 0,1538 km².

| Técnica | Idea | Notas |
|---|---|---|
| **Umbral global (Otsu)** | Elige el umbral *T* que maximiza la varianza entre las dos clases; máscara = gris > *T* | Rápido y sin parámetros. Con umbral manual puedes **fijar el mismo *T* para todos los años** y comparar |
| **Umbral adaptativo** | Compara cada píxel con la media de su bloque | Útil con iluminación desigual; en bosque homogéneo segmenta textura |
| **Otsu + morfología** | Otsu → quitar objetos pequeños → rellenar huecos → cierre | Es el método con el que se calculó el área en la actividad |
| **Índice ExG** | `ExG = 2g′ − r′ − b′` sobre coordenadas cromáticas; deforestado = ExG bajo | Usa el color (verde en exceso) en vez del brillo: más robusto |
| **K-means** | Agrupa los píxeles por color en *k* clústeres; elige el más «seco» (mayor R − G) | Muestra todos los clústeres como imagen cuantizada |
| **Watershed** | Transformada de distancia de la máscara → máximos locales como marcadores → cuencas | Separa y **cuenta parches** de deforestación individuales |

**Zona analizada (ROI).** Por defecto se excluyen la etiqueta del año, la barra de escala y las nubes (píxeles casi blancos): en la actividad
original se contaban como deforestación. Las métricas son el **área en km²**, el **% del área analizada** y los píxeles segmentados.

---

# Mejoras sobre el código original de las actividades

**Act. 1** · el brillo recortaba a [0, 2] → ahora a [0, 1] · el logaritmo `c·log(1+r)` saturaba (valores > 100) → `log(1+c·r)/log(1+c)` (la fórmula original sigue disponible) ·
curvas por canal RGB desplazaban el color → se aplican sobre la luminancia (opcional) · el realce de bajas tenía un salto brusco → ganancia continua ·
las «combinaciones» ecualizaban o expandían dos veces → combinaciones reales · la «expansión local» era global → se añade CLAHE ·
nuevos: gamma, reducción de ruido, pipeline y métricas (brillo, contraste, entropía, histogramas).

**Act. 2** · el Laplaciano se aplicaba a uint8 RGB (desbordamiento) → gris float con suavizado previo · Canny con umbrales por cuantiles · contornos superpuestos, Prewitt y Roberts.

**Act. 3** · polaridad unificada (blanco = deforestado) · se excluyen etiqueta, escala y nubes · Otsu solo dentro del ROI, con umbral manual opcional ·
índice ExG · K-means elige solo el clúster de suelo expuesto · watershed con `min_distance` (antes sobresegmentaba) · área en km² y % del ROI.

Con los parámetros por defecto, «Otsu + morfología» da ≈ 1237 / 3007 / 6675 km² (2000 / 2010 / 2019) frente a 1065 / 3096 / 6079 km² del notebook original;
la diferencia viene de excluir nubes y marcas y de rellenar huecos.

## Limitaciones
- Las técnicas punto a punto no recuperan información perdida y amplifican el ruido.
- El umbral de Otsu se calcula por imagen: no es comparable entre años salvo que fijes el umbral manual.
- La exclusión de esquinas asume el formato de las imágenes NASA (desactívala con otras imágenes).
- No hay verdad-terreno: las áreas son estimaciones visuales, no mediciones validadas.

---

# API

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Estado |
| GET | `/api/techniques` | Catálogo por categoría con la especificación de parámetros |
| GET | `/api/images?category=` · `/api/images/{category}/{id}/file` | Imágenes de ejemplo |
| POST | `/api/process` | `multipart`: `technique`, `params` (JSON), `category` + `image_id` **o** `file` → `{result_b64, extras[], metrics, width, height}` |

Errores: `400` técnica/parámetros/imagen inválidos, `404` imagen de ejemplo inexistente, `413` archivo > 15 MB, `415` tipo no soportado.

# Estructura

```
backend/   FastAPI · app/imaging (técnicas + registro) · app/routes · data/samples · tests · scripts
frontend/  React + Vite + Tailwind · pages/Playground · components/{CompareViewer,ParamControls,ImageSelector}
docs/      imágenes de ejemplo del README
```

Añadir una técnica = una función con `@technique(...)` en `backend/app/imaging/`; el catálogo, los sliders y la descripción se generan solos (ver `CLAUDE.md`).

# Créditos de las imágenes de ejemplo
Imágenes usadas con fines académicos, tomadas de las actividades del curso: fotos nocturnas de la base de datos **The Dark Face**,
imágenes médicas de datasets públicos de **Kaggle** y series **Landsat** de **NASA Earth Observatory** (Bosque Nacional Jamanxim).
Pertenecen a sus respectivos autores y licencias; si publicas el repositorio, revisa que puedas redistribuirlas.
