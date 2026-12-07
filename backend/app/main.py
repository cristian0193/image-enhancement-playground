import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routes import health, images, process, techniques

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Fotografía Mejorada · Playground de Visión Artificial",
    description="Mejora de imagen, filtros/contornos y segmentación clásica con comparación original vs. resultado",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(techniques.router)
app.include_router(images.router)
app.include_router(process.router)


# Si existe el build del frontend (npm run build), se sirve desde el mismo puerto:
# permite compartir la app completa con un solo puerto/URL (p. ej. tras un túnel).
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
else:

    @app.get("/")
    def root():
        return {"message": "Fotografía Mejorada API", "version": "1.0.0", "docs": "/docs"}
