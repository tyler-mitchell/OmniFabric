"""Write smooth vertex normals for a draped OBJ without changing its geometry."""

from math import hypot
from pathlib import Path


def ensure_vertex_normals(path):
    """Keep native normals when present; fill them when BoxMesh did not emit placeholders."""
    path = Path(path)
    lines = path.read_text().splitlines()
    if any(line.startswith("vn ") for line in lines):
        return
    vertices = [
        [float(value) for value in line.split()[1:4]]
        for line in lines if line.startswith("v ")
    ]
    normals = [[0.0, 0.0, 0.0] for _ in vertices]
    first_face = None
    seen = 0
    for line_no, line in enumerate(lines):
        if line.startswith("v "):
            seen += 1
        if not line.startswith("f "):
            continue
        if first_face is None:
            first_face = line_no
        words = line.split()[1:]
        corners = [word.split("/") for word in words]
        indices = [int(c[0]) for c in corners]
        indices = [i - 1 if i > 0 else seen + i for i in indices]
        if len(indices) < 3 or any(not 0 <= i < len(vertices) for i in indices):
            raise ValueError(f"Invalid face at OBJ line {line_no + 1}")
        a = indices[0]
        for b, c in zip(indices[1:-1], indices[2:]):
            ux, uy, uz = (vertices[b][i] - vertices[a][i] for i in range(3))
            vx, vy, vz = (vertices[c][i] - vertices[a][i] for i in range(3))
            n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            for vertex in (a, b, c):
                for axis, value in enumerate(n):
                    normals[vertex][axis] += value
        lines[line_no] = "f " + " ".join(
            f"{corner[0]}/{corner[1] if len(corner) > 1 else ''}/{index + 1}"
            for corner, index in zip(corners, indices)
        )
    if first_face is None:
        raise ValueError(f"No faces in {path.name}")
    unit_normals = []
    for normal in normals:
        length = hypot(*normal)
        unit_normals.append("vn " + " ".join(
            f"{(value / length if length else 0):.9g}" for value in normal
        ))
    lines[first_face:first_face] = unit_normals
    path.write_text("\n".join(lines) + "\n")
