import json
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.datasets.samples import list_samples  # noqa: E402
from app.imaging import REGISTRY, run_technique  # noqa: E402
from app.imaging.io_utils import decode_image  # noqa: E402
from app.datasets.samples import sample_path  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


def _img(cat, sid):
    return decode_image(sample_path(cat, sid).read_bytes())


SAMPLE_FOR = {"enhancement": "dark_1", "filters": "mri_cerebro", "segmentation": "jamanxim_2019"}


@pytest.mark.parametrize("tid", list(REGISTRY))
def test_every_technique_runs(tid):
    t = REGISTRY[tid]
    img = _img(t.category, SAMPLE_FOR[t.category])
    _, res = run_technique(t, img, {})
    assert res.image.shape[:2] == img.shape[:2]
    assert np.isfinite(res.image).all()
    assert 0.0 <= res.image.min() and res.image.max() <= 1.0 + 1e-6


def test_enhancement_brightens_dark_image():
    img = _img("enhancement", "dark_1")
    _, res = run_technique(REGISTRY["log"], img, {})
    assert res.image.mean() > img.mean() * 2


def test_segmentation_areas_grow_over_time():
    areas = []
    for y in (2000, 2010, 2019):
        _, res = run_technique(REGISTRY["otsu_clean"], _img("segmentation", f"jamanxim_{y}"), {})
        areas.append(res.metrics["Área segmentada (km²)"])
    print("áreas km²:", areas)
    assert areas[0] < areas[1] < areas[2]


def test_api_catalog_and_process():
    cats = client.get("/api/techniques").json()
    assert {c["id"] for c in cats} == {"enhancement", "filters", "segmentation"}
    assert len(list_samples()) == 10
    r = client.post("/api/process", data={"technique": "gamma", "category": "enhancement", "image_id": "dark_2",
                                          "params": json.dumps({"gamma": 0.4})})
    assert r.status_code == 200
    body = r.json()
    assert body["params"]["gamma"] == 0.4 and body["result_b64"] and body["extras"]


def test_api_errors():
    assert client.post("/api/process", data={"technique": "nope"}).status_code == 400
    assert client.post("/api/process", data={"technique": "gamma"}).status_code == 400
    assert client.post("/api/process", data={"technique": "gamma", "image_id": "../x", "category": "enhancement"}).status_code == 404
    bad = client.post("/api/process", data={"technique": "gamma"}, files={"file": ("a.txt", b"hola", "text/plain")})
    assert bad.status_code == 415
    corrupt = client.post("/api/process", data={"technique": "gamma"}, files={"file": ("a.png", b"hola", "image/png")})
    assert corrupt.status_code == 400
