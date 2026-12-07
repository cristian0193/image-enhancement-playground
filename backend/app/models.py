from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class ParamSpec(BaseModel):
    name: str
    label: str
    type: str
    default: Any
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None
    options: Optional[List[str]] = None
    help: str = ""


class TechniqueInfo(BaseModel):
    id: str
    category: str
    title: str
    description: str
    formula: str
    origin: str
    params: List[ParamSpec]


class CategoryInfo(BaseModel):
    id: str
    title: str
    description: str
    techniques: List[TechniqueInfo]


class SampleImage(BaseModel):
    id: str
    category: str
    name: str
    description: str


class ExtraImage(BaseModel):
    label: str
    image_b64: str


class ProcessResponse(BaseModel):
    technique: str
    category: str
    params: Dict[str, Any]
    result_b64: str
    extras: List[ExtraImage]
    metrics: Dict[str, Any]
    width: int
    height: int


class HealthResponse(BaseModel):
    status: str
    version: str
