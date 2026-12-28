"""Verify dimensions and the closed surface independently from Blender."""
import math
from collections import Counter


def closed_obj(path, expect, root):
    points, faces, edges = [], [], Counter()
    try:
        for line in path.read_text().splitlines():
            if line.startswith("v "):
                points.append(tuple(map(float, line.split()[1:])))
            if line.startswith("f "):
                face = tuple(int(i)-1 for i in line.split()[1:])
                if len(set(face)) != len(face) or len(face) < 3:
                    return False
                faces.append(face)
                for a, b in zip(face, face[1:] + face[:1]):
                    edges[tuple(sorted((a, b)))] += 1
        if len(set(points)) != len(points) or any(len(v) != 3 for v in points):
            return False
        if set(edges.values()) != {2} or {i for face in faces for i in face} != set(range(len(points))):
            return False
        if len(points) - len(edges) + len(faces) != 2:
            return False
        dims = expect["dims"]
        if len(dims) == 3:
            return (len(points) == 8 and len(faces) == 6 and
                    all(tuple(abs(x)*2 for x in p) == tuple(dims) for p in points))
        r, h = dims
        return (len(points) == 64 and len(faces) == 34 and {z for x, y, z in points} == {-h/2, h/2}
                and all(abs(math.hypot(x, y)-r) < 0.001 for x, y, z in points))
    except (ValueError, OSError):
        return False


ORACLES = {"closed_obj": closed_obj}
