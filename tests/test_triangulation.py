"""Tests de la triangulation d'un ensemble de points."""

import pytest

from triangulator.geometry import triangulate


def _sommets(triangles):
    """Trier les sommets puis les triangles pour comparer deux découpages."""
    triangles_tries = []
    for triangle in triangles:
        triangles_tries.append(tuple(sorted(triangle)))
    return sorted(triangles_tries)


def test_trois_points():
    """Trois points non alignés forment un seul triangle."""
    assert _sommets(triangulate([(0, 0), (3, 0), (0, 3)])) == [(0, 1, 2)]


@pytest.mark.parametrize("ordre", [(0, 1, 2, 3), (2, 0, 3, 1)])
def test_carre(ordre):
    """Les deux diagonales sont bonnes, même si on mélange les points."""
    coins = [(0, 0), (2, 0), (2, 2), (0, 2)]
    points_envoyes = []
    for numero_coin in ordre:
        points_envoyes.append(coins[numero_coin])
    triangles_recus = triangulate(points_envoyes)

    # Les indices reçus désignent les points envoyés, pas la liste coins.
    triangles_du_dessin = []
    for a, b, c in triangles_recus:
        triangle = (ordre[a], ordre[b], ordre[c])
        triangles_du_dessin.append(triangle)

    resultat = _sommets(triangles_du_dessin)
    decoupage_par_0_2 = [(0, 1, 2), (0, 2, 3)]
    decoupage_par_1_3 = [(0, 1, 3), (1, 2, 3)]
    decoupages_acceptes = [decoupage_par_0_2, decoupage_par_1_3]
    assert resultat in decoupages_acceptes


def test_point_interieur():
    """Un point au milieu découpe le triangle de départ en trois."""
    triangles = triangulate([(0, 0), (3, 0), (0, 3), (1, 1)])
    assert _sommets(triangles) == [(0, 1, 3), (0, 2, 3), (1, 2, 3)]


def test_point_sur_le_bord():
    """Le milieu d'un côté découpe un triangle en deux, sans triangle plat."""
    triangles = triangulate([(0, 0), (2, 0), (0, 2), (1, 0)])
    assert _sommets(triangles) == [(0, 2, 3), (1, 2, 3)]


def test_point_sur_une_diagonale():
    """Le centre du carré coupe les deux triangles qui touchent la diagonale."""
    triangles = triangulate([(0, 0), (2, 0), (2, 2), (0, 2), (1, 1)])
    assert _sommets(triangles) == [(0, 1, 4), (0, 3, 4), (1, 2, 4), (2, 3, 4)]


@pytest.mark.parametrize("points", [[], [(0, 0)], [(0, 0), (1, 0), (2, 0)]])
def test_pas_de_triangle_possible(points):
    """Pas assez de points ou tous sur une droite : aucun triangle."""
    assert triangulate(points) == []


def test_doublon():
    """Le résultat utilise la première occurrence du point répété."""
    assert _sommets(triangulate([(0, 0), (0, 0), (0, 2), (2, 0)])) == [(0, 2, 3)]


def test_coordonnee_invalide():
    """Une coordonnée infinie est refusée."""
    with pytest.raises(ValueError):
        triangulate([(0, 0), (1, 0), (0, float('inf'))])


def test_grille():
    """Les triangles utilisent les 16 points et leurs aires totalisent 3 × 3."""
    points = [(x, y) for x in range(4) for y in range(4)]
    triangles = triangulate(points)
    assert {i for triangle in triangles for i in triangle} == set(range(16))

    surface = 0
    for a, b, c in triangles:
        x1, y1 = points[a]
        x2, y2 = points[b]
        x3, y3 = points[c]
        aire = abs((x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1)) / 2
        assert aire > 0
        surface += aire
    assert surface == 9
