"""Découper le contour d'un ensemble de points en triangles."""

import math

Point = tuple[float, float]
Triangle = tuple[int, int, int]


def _cote(a: Point, b: Point, p: Point) -> float:
    """Positif à gauche de la ligne a → b, négatif à droite, zéro dessus."""
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _contour(points: list[Point], indices: list[int]) -> list[int]:
    """Renvoyer les indices des coins du contour dans le sens antihoraire."""
    ordre = sorted(indices, key=points.__getitem__)

    def demi_contour(parcours):
        bord = []
        for i in parcours:
            # Un virage vers la droite ou un point aligné n'est pas un coin.
            while len(bord) >= 2:
                a, b = bord[-2:]
                if _cote(points[a], points[b], points[i]) > 0:
                    break
                bord.pop()
            bord.append(i)
        return bord

    bas = demi_contour(ordre)
    haut = demi_contour(reversed(ordre))
    return bas[:-1] + haut[:-1]  # les deux bouts sont communs


def _ajouter_point(
    points: list[Point], triangles: list[Triangle], p: int
) -> list[Triangle]:
    """Découper chaque triangle qui contient p, y compris sur un côté partagé."""
    resultat = []
    for a, b, c in triangles:
        cotes = [(a, b), (b, c), (c, a)]
        positions = [_cote(points[i], points[j], points[p]) for i, j in cotes]
        if min(positions) < 0:  # à droite d'un côté : en dehors du triangle
            resultat.append((a, b, c))
        else:
            # Relier p aux trois côtés, sauf celui sur lequel p se trouve.
            for (i, j), position in zip(cotes, positions, strict=True):
                if position > 0:
                    resultat.append((i, j, p))
    return resultat


def triangulate(points: list[Point]) -> list[Triangle]:
    """Renvoyer les triangles comme des indices dans la liste d'origine.

    Un point en double garde son premier indice. Si les points sont tous
    alignés ou s'il y a moins de trois points distincts, renvoyer [].
    """
    premiers: dict[Point, int] = {}
    for i, (x, y) in enumerate(points):
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("les coordonnées doivent être finies")
        premiers.setdefault((x, y), i)
    indices = list(premiers.values())
    if len(indices) < 3:
        return []

    coins = _contour(points, indices)
    if len(coins) < 3:
        return []
    # Découper le contour en reliant son premier coin à tous les autres.
    triangles = [(coins[0], coins[i], coins[i + 1]) for i in range(1, len(coins) - 1)]
    for p in indices:
        if p not in coins:
            triangles = _ajouter_point(points, triangles, p)
    return triangles
