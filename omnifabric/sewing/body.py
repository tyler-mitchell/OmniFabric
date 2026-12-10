"""Shared GarmentCode body selection for drafting and draping."""

import os
from pathlib import Path

from omnifabric.paths import GARMENTCODE_ROOT

SMPL_BODIES = ("m_smpl_average_A40", "f_smpl_average_A40")
BODY_NAMES = ("mean_all", "mean_male", "mean_female", *SMPL_BODIES)
BODY_ENV = "OMNIFABRIC_BODY_NAME"


def resolve_body(name=None):
    """Return the preset name, measurements YAML, and matching collider OBJ."""
    name = name if name is not None else os.environ.get(BODY_ENV, "mean_all")
    if name not in BODY_NAMES:
        raise ValueError(f"Unknown body {name!r}. Choose one of {', '.join(BODY_NAMES)}.")
    directory = Path(GARMENTCODE_ROOT) / "assets" / "bodies"
    measurements, mesh = directory / f"{name}.yaml", directory / f"{name}.obj"
    for path in (measurements, mesh):
        if not path.is_file():
            raise FileNotFoundError(path)
    return name, measurements, mesh
