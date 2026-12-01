"""Encodage et décodage binaires de ``PointSet`` et ``Triangles`` (big-endian).

Les coordonnées non finies (NaN, infini) sont rejetées par ``SerializationError``.
"""

from __future__ import annotations

import math
import struct

Point = tuple[float, float]
Triangle = tuple[int, int, int]

_COUNT = struct.Struct(">I")
_POINT = struct.Struct(">ff")
_INDICES = struct.Struct(">III")


class SerializationError(ValueError):
    """Données binaires invalides."""


def encode_pointset(points: list[Point]) -> bytes:
    """Sérialiser un ensemble de points (4 + 8N octets)."""
    out = _COUNT.pack(len(points))
    for x, y in points:
        if not (math.isfinite(x) and math.isfinite(y)):
            raise SerializationError("coordonnée non finie")
        out += _POINT.pack(x, y)
    return out


def decode_pointset(data: bytes) -> list[Point]:
    """Désérialiser un ensemble de points."""
    if len(data) < 4:
        raise SerializationError("données trop courtes")
    (n,) = _COUNT.unpack(data[:4])
    attendu = 4 + 8 * n
    if len(data) != attendu:
        raise SerializationError(f"taille inattendue : {len(data)} != {attendu}")
    return _decode_points(data, n)


def encode_triangles(points: list[Point], triangles: list[Triangle]) -> bytes:
    """Sérialiser une triangulation (8 + 8N + 12T octets)."""
    out = encode_pointset(points)
    out += _COUNT.pack(len(triangles))
    for triangle in triangles:
        out += _INDICES.pack(*triangle)
    return out


def decode_triangles(data: bytes) -> tuple[list[Point], list[Triangle]]:
    """Désérialiser une triangulation."""
    if len(data) < 4:
        raise SerializationError("données trop courtes")
    (n,) = _COUNT.unpack(data[:4])
    offset = 4 + 8 * n
    if len(data) < offset + 4:
        raise SerializationError("données trop courtes")
    (t,) = _COUNT.unpack(data[offset:offset + 4])
    attendu = offset + 4 + 12 * t
    if len(data) != attendu:
        raise SerializationError(f"taille inattendue : {len(data)} != {attendu}")
    points = _decode_points(data, n)
    triangles = []
    for i in range(t):
        depart = offset + 4 + 12 * i
        a, b, c = _INDICES.unpack(data[depart:depart + 12])
        if a >= n or b >= n or c >= n:
            raise SerializationError("indice hors bornes")
        triangles.append((a, b, c))
    return points, triangles


def _decode_points(data: bytes, n: int) -> list[Point]:
    points = []
    for i in range(n):
        depart = 4 + 8 * i
        x, y = _POINT.unpack(data[depart:depart + 8])
        if not (math.isfinite(x) and math.isfinite(y)):
            raise SerializationError("coordonnée non finie")
        points.append((x, y))
    return points
