"""Tests du format binaire des points et des triangles."""

import pytest

from triangulator.serialization import (
    SerializationError,
    decode_pointset,
    decode_triangles,
    encode_pointset,
    encode_triangles,
)

POINTS = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
POINTS_BIN = bytes.fromhex(
    "00000003"             # 3 points
    " 00000000 00000000"   # (0, 0)
    " 3f800000 00000000"   # (1, 0)
    " 00000000 3f800000"   # (0, 1)
)
TRIANGLES_BIN = POINTS_BIN + bytes.fromhex("00000001 00000000 00000001 00000002")


def test_format_des_points():
    """L'encodage et le décodage respectent le format PointSet."""
    assert encode_pointset(POINTS) == POINTS_BIN
    assert decode_pointset(POINTS_BIN) == POINTS


def test_format_du_triangle():
    """Après les points, le message contient un triangle de sommets 0, 1 et 2."""
    assert encode_triangles(POINTS, [(0, 1, 2)]) == TRIANGLES_BIN
    assert decode_triangles(TRIANGLES_BIN) == (POINTS, [(0, 1, 2)])


def test_aller_retour_vide():
    """Un résultat vide reste lisible par le client."""
    assert decode_triangles(encode_triangles([], [])) == ([], [])


@pytest.mark.parametrize("data", [b'', POINTS_BIN[:-1], POINTS_BIN + b'!'])
def test_taille_des_points_incorrecte(data):
    """Un message incomplet ou trop long n'est pas un ensemble de points."""
    with pytest.raises(SerializationError):
        decode_pointset(data)


@pytest.mark.parametrize("data", [b'', POINTS_BIN, TRIANGLES_BIN[:-1]])
def test_triangles_incomplets(data):
    """Le client doit recevoir les deux compteurs et tous les indices."""
    with pytest.raises(SerializationError):
        decode_triangles(data)


def test_indice_inconnu():
    """Le triangle ne peut pas utiliser le point 3 : il n'existe pas."""
    with pytest.raises(SerializationError):
        decode_triangles(TRIANGLES_BIN[:-4] + bytes.fromhex('00000003'))


def test_coordonnee_infinie():
    """Une coordonnée infinie est refusée à l'écriture comme à la lecture."""
    with pytest.raises(SerializationError):
        encode_pointset([(float('inf'), 0)])
    with pytest.raises(SerializationError):
        decode_pointset(bytes.fromhex('00000001 7f800000 00000000'))
