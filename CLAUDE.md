# CLAUDE.md

Image Enhancement Playground. Playground académico: backend FastAPI (`backend/`) + frontend React/Vite/Tailwind (`frontend/`). Textos de UI en español.

## Comandos
- Backend: `cd backend; venv\Scripts\python run.py` (:8000). Tests: `venv\Scripts\python -m pytest -q`
- Frontend: `cd frontend; npm run dev` (:5173, proxy de `/api` y `/health` al backend) · `npm run build` (incluye type-check)

## Añadir una técnica
1. Escribe la función en `backend/app/imaging/{enhancement,filters,segmentation}.py` con `@technique(...)`
   (`registry.py`): recibe `img` (float32 RGB [0,1]) y los parámetros declarados; devuelve `Result(image, extras, metrics)`.
2. No hay que tocar rutas ni frontend: el catálogo, los sliders y la descripción salen del registro.
3. `tests/test_techniques.py` ejecuta automáticamente todas las técnicas registradas.

## Imágenes del README
`backend\venv\Scripts\python backend\scripts\generate_docs_images.py` regenera `docs/*.jpg` (original vs. resultado). Ejecútalo tras cambiar una técnica que aparezca en el README.

## Convenciones
- Salidas en [0,1] (2D gris o 3D RGB); se codifican a PNG base64 en `io_utils.to_png_b64`.
- Las rutas de imágenes de ejemplo se resuelven solo desde el catálogo (`datasets/samples.py`), nunca desde texto del usuario.
- Rutas de FastAPI síncronas (`def`) para no bloquear el event loop.
- Al portar código de las actividades, revísalo y documenta la mejora en el README.
