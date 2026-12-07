from typing import List, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.datasets.samples import list_samples, sample_path
from app.models import SampleImage

router = APIRouter(prefix="/api/images", tags=["images"])


@router.get("", response_model=List[SampleImage])
def get_images(category: Optional[str] = None):
    return list_samples(category)


@router.get("/{category}/{image_id}/file")
def get_image_file(category: str, image_id: str):
    path = sample_path(category, image_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)
