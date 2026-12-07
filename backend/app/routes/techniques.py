from typing import List

from fastapi import APIRouter

from app.imaging import CATEGORIES, REGISTRY
from app.models import CategoryInfo, ParamSpec, TechniqueInfo

router = APIRouter(prefix="/api/techniques", tags=["techniques"])


@router.get("", response_model=List[CategoryInfo])
def list_techniques():
    out = []
    for cid, meta in CATEGORIES.items():
        techs = [
            TechniqueInfo(
                id=t.id, category=t.category, title=t.title, description=t.description,
                formula=t.formula, origin=t.origin, params=[ParamSpec(**p.__dict__) for p in t.params],
            )
            for t in REGISTRY.values()
            if t.category == cid
        ]
        out.append(CategoryInfo(id=cid, title=meta["title"], description=meta["description"], techniques=techs))
    return out
