import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


@app.get("/")
def root():
    return {"message": "Fotografía Mejorada API", "version": "1.0.0", "docs": "/docs"}
