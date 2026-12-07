import json
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.datasets.samples import sample_path
from app.imaging import REGISTRY, run_technique
from app.imaging.io_utils import decode_image, to_png_b64
from app.models import ExtraImage, ProcessResponse

router = APIRouter(prefix="/api/process", tags=["process"])

MAX_UPLOAD = 15 * 1024 * 1024
ALLOWED_TYPES = {"image/png", "image/jpeg", "image/webp", "image/bmp", "image/tiff", "image/gif"}


# Ruta síncrona (def): FastAPI la ejecuta en un threadpool y no bloquea el event loop.
@router.post("", response_model=ProcessResponse)
def process(
    technique: str = Form(...),
    params: str = Form("{}"),
    category: Optional[str] = Form(None),
    image_id: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
):
    tech = REGISTRY.get(technique)
    if tech is None:
        raise HTTPException(status_code=400, detail=f"Invalid technique: {technique}")
    try:
        raw = json.loads(params or "{}")
        if not isinstance(raw, dict):
            raise ValueError
    except ValueError:
        raise HTTPException(status_code=400, detail="params must be a JSON object")

    if file is not None and file.filename:
        if file.content_type not in ALLOWED_TYPES:
            raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")
        data = file.file.read(MAX_UPLOAD + 1)
        if len(data) > MAX_UPLOAD:
            raise HTTPException(status_code=413, detail="File too large (max 15 MB)")
    elif image_id:
        path = sample_path(category or tech.category, image_id)
        if path is None:
            raise HTTPException(status_code=404, detail=f"Image {image_id} not found")
        data = path.read_bytes()
    else:
        raise HTTPException(status_code=400, detail="Either image_id or file must be provided")

    try:
        img = decode_image(data)
    except Exception:
        raise HTTPException(status_code=400, detail="Failed to load image")

    used, res = run_technique(tech, img, raw)
    h, w = img.shape[:2]
    return ProcessResponse(
        technique=tech.id, category=tech.category, params=used,
        result_b64=to_png_b64(res.image),
        extras=[ExtraImage(label=l, image_b64=to_png_b64(a)) for l, a in res.extras],
        metrics=res.metrics, width=w, height=h,
    )
