"""Catálogo de imágenes de ejemplo (copiadas de las actividades)."""
from pathlib import Path
from typing import Dict, List, Optional

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "samples"

# category -> [(id, archivo, nombre, descripción)]
SAMPLES = {
    "enhancement": [
        ("dark_1", "dark_1.png", "Calle nocturna 1", "The Dark Face · calle peatonal casi negra"),
        ("dark_2", "dark_2.png", "Calle nocturna 2", "The Dark Face · árbol con luces y edificios"),
        ("dark_3", "dark_3.png", "Puestos nocturnos", "The Dark Face · puestos de comida y letreros"),
        ("dark_4", "dark_4.png", "Multitud nocturna", "The Dark Face · multitud con bicicletas"),
    ],
    "filters": [
        ("mri_cerebro", "mri_cerebro.jpg", "Resonancia cerebral", "MRI sagital con lesión redonda"),
        ("rx_mano", "rx_mano.png", "Radiografía de mano", "Rayos X de mano derecha"),
        ("rx_mano_placa", "rx_mano_placa.jpg", "Radiografía de mano (placa)", "Rayos X con placa metálica"),
    ],
    "segmentation": [
        ("jamanxim_2000", "jamanxim_2000.jpg", "Jamanxim 2000", "Landsat · Bosque Nacional Jamanxim"),
        ("jamanxim_2010", "jamanxim_2010.jpg", "Jamanxim 2010", "Landsat · Bosque Nacional Jamanxim"),
        ("jamanxim_2019", "jamanxim_2019.jpg", "Jamanxim 2019", "Landsat · Bosque Nacional Jamanxim"),
    ],
}


def list_samples(category: Optional[str] = None) -> List[Dict[str, str]]:
    out = []
    for cat, items in SAMPLES.items():
        if category and cat != category:
            continue
        for sid, fname, name, desc in items:
            if (DATA_DIR / cat / fname).exists():
                out.append({"id": sid, "category": cat, "name": name, "description": desc})
    return out


def sample_path(category: str, image_id: str) -> Optional[Path]:
    """Resuelve la ruta solo desde el catálogo (nunca desde texto del usuario)."""
    for sid, fname, _, _ in SAMPLES.get(category, []):
        if sid == image_id:
            p = DATA_DIR / category / fname
            return p if p.exists() else None
    return None
