"""Tests du format binaire ``PointSet`` / ``Triangles``."""

from __future__ import annotations

import struct

import pytest

from triangulator.serialization import (
    SerializationError,
    decode_pointset,
    decode_triangles,
    encode_pointset,
    encode_triangles,
)


def test_encoder_pointset_produit_les_octets_attendus():
    """L'encodage suit le format big-endian attendu."""
    assert encode_pointset([(0.0, 0.0), (1.0, 2.0)]) == (
        b"\x00\x00\x00\x02"
        b"\x00\x00\x00\x00\x00\x00\x00\x00"
        b"\x3f\x80\x00\x00\x40\x00\x00\x00"
    )


def test_encoder_triangles_produit_les_octets_attendus():
    """L'encodage d'une triangulation suit le format attendu."""
    assert encode_triangles([(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], [(0, 1, 2)]) == (
        b"\x00\x00\x00\x03"
        b"\x00\x00\x00\x00\x00\x00\x00\x00"
        b"\x3f\x80\x00\x00\x00\x00\x00\x00"
        b"\x00\x00\x00\x00\x3f\x80\x00\x00"
        b"\x00\x00\x00\x01"
        b"\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\x02"
    )


@pytest.mark.parametrize(
    "points",
    [
        [],
        [(1.5, -2.0)],
        [(0.0, 0.0), (1.0, 2.0), (-3.5, 4.25), (100.0, -100.0)],
    ],
)
def test_aller_retour_pointset(points):
    """Un décodage après encodage restitue les mêmes points."""
    assert decode_pointset(encode_pointset(points)) == points


def test_aller_retour_triangles():
    """Un décodage après encodage restitue points et triangles."""
    points = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
    triangles = [(0, 1, 2), (1, 3, 2)]
    assert decode_triangles(encode_triangles(points, triangles)) == (points, triangles)


def test_taille_pointset():
    """Un PointSet mesure 4 + 8N octets."""
    points = [(0.0, 0.0)] * 7
    assert len(encode_pointset(points)) == 4 + 8 * 7


def test_taille_triangles():
    """Une triangulation mesure 8 + 8N + 12T octets."""
    points = [(0.0, 0.0)] * 7
    triangles = [(0, 1, 2)] * 5
    assert len(encode_triangles(points, triangles)) == 8 + 8 * 7 + 12 * 5


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"\x00",
        b"\x00\x00\x00\x03",
        b"\x00\x00\x00\x01\x00\x00\x00\x00",
        b"\x00\x00\x00\x01" + b"\x00" * 8 + b"\xff",
    ],
)
def test_decode_pointset_invalide(data):
    """Les données tronquées ou trop longues sont rejetées."""
    with pytest.raises(SerializationError):
        decode_pointset(data)


@pytest.mark.parametrize(
    "data",
    [
        b"\x00\x00\x00\x03" + b"\x00" * 24,
        b"\x00\x00\x00\x03" + b"\x00" * 24 + b"\x00\x00\x00\x01" + b"\x00\x00\x00",
        b"\x00\x00\x00\x03" + b"\x00" * 24 + b"\x00\x00\x00\x01"
        + b"\x00\x00\x00\x00\x00\x00\x00\x03",
    ],
)
def test_decode_triangles_invalide(data):
    """Les compteurs tronqués et les indices hors bornes sont rejetés."""
    with pytest.raises(SerializationError):
        decode_triangles(data)


def test_precision_float32():
    """Deux doubles distincts peuvent devenir le même float sur 4 octets."""
    a, b = 16777216.0, 16777217.0
    assert encode_pointset([(a, 0.0)]) == encode_pointset([(b, 0.0)])
    assert decode_pointset(encode_pointset([(b, 0.0)])) == [(16777216.0, 0.0)]


@pytest.mark.parametrize("x", [float("nan"), float("inf"), float("-inf")])
def test_encode_rejette_les_coordonnees_non_finies(x):
    """L'encodage refuse les coordonnées non finies."""
    with pytest.raises(SerializationError):
        encode_pointset([(x, 0.0)])


def test_decode_rejette_les_coordonnees_non_finies():
    """Le décodage refuse les coordonnées non finies."""
    donnees = b"\x00\x00\x00\x01" + struct.pack(">ff", float("nan"), 0.0)
    with pytest.raises(SerializationError):
        decode_pointset(donnees)
