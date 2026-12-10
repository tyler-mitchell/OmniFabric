"""Validate native garment controls and draft a sewing pattern without model inference."""

import copy
import json
import math
import os
import sys
from pathlib import Path

import yaml

root = Path(os.environ["GARMENTCODE_ROOT"])
changes = json.loads(os.environ.get("OMNIFABRIC_GARMENT_PARAMETERS", "{}"))
source = Path(sys.argv[1])
target = Path(sys.argv[2]) if len(sys.argv) > 2 else None
config = yaml.safe_load(source.read_text())
design = config["design"]

# This boolean is supported by the installed GarmentCode bodice but is not in ChatGarment's prediction catalog.
if "shirt.openfront" in changes:
    design["shirt"].setdefault("openfront", {"type": "bool", "v": False, "range": [True, False]})

for path, value in changes.items():
    leaf = design
    for key in path.split("."):
        if not isinstance(leaf, dict) or key not in leaf:
            raise SystemExit(f"Unknown GarmentCode parameter: {path}")
        leaf = leaf[key]
    if not isinstance(leaf, dict) or "v" not in leaf or "range" not in leaf:
        raise SystemExit(f"Not a configurable GarmentCode value: {path}")
    kind, allowed = leaf.get("type"), leaf["range"]
    valid = False
    if kind == "bool":
        valid = type(value) is bool
    elif kind in ("float", "int"):
        valid = type(value) in (int, float) and (kind != "int" or type(value) is int)
        valid = valid and math.isfinite(value) and allowed[0] <= value <= allowed[1]
    elif kind in ("select", "select_null"):
        valid = any(type(value) is type(option) and value == option for option in allowed)
    if not valid:
        raise SystemExit(f"Invalid value for {path}: {value!r}; {kind} accepts {allowed!r}.")
    leaf["v"] = value

if target is not None:
    sys.path.insert(0, str(root))
    from assets.bodies.body_params import BodyParameters
    from assets.garment_programs.meta_garment import MetaGarment
    from omnifabric.sewing.body import resolve_body

    target.mkdir(parents=True, exist_ok=True)
    name = sys.argv[3]
    body_name, body_measurements, _ = resolve_body()
    body = BodyParameters(str(body_measurements))
    garment = MetaGarment(name, body, copy.deepcopy(design))
    garment.assembly().serialize(str(target), to_subfolder=False, with_3d=False, with_text=False, view_ids=False)
    (target / "design.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
    if changes:
        (target / "applied-parameters.json").write_text(json.dumps(changes, indent=2) + chr(10))
    (target / "body.json").write_text(json.dumps({"bodyName": body_name}) + chr(10))
