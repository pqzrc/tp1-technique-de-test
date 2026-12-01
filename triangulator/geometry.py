"""Triangulation d'un ensemble de points 2D.

L'algorithme est un Delaunay incrémentale :

1. on calcule l'enveloppe convexe et on la découpe en éventail depuis un
   sommet ;
2. chaque point restant est inséré dans le triangle qui le contient (découpé
   en trois), ou sur l'arête qui le porte (les triangles adjacents sont
   découpés en deux) ;
3. après chaque insertion, les arêtes qui ne respectent pas la condition de
   Delaunay sont retournées, jusqu'à stabilisation.

Le résultat est une triangulation de l'enveloppe convexe : triangles non
dégénérés, sans chevauchement, couvrant exactement l'enveloppe et utilisant
chaque point distinct.
"""

from __future__ import annotations

import math

Point = tuple[float, float]
Triangle = tuple[int, int, int]


def triangulate(points: list[Point]) -> list[Triangle]:
    """Retourner les indices des sommets de chaque triangle obtenu.

    Les triangles retournés forment une triangulation valide de l'enveloppe
    convexe de ``points`` : non dégénérés, sans chevauchement, couvrant
    exactement l'enveloppe et utilisant chaque point distinct.

    Les points confondus (à la tolérance numérique près) ne sont comptés
    qu'une fois : les indices renvoyés désignent toujours le premier point de
    la liste d'origine. Moins de trois points distincts non alignés donnent
    une liste vide.

    Args:
        points: les points de l'ensemble, dans l'ordre du client.

    Returns:
        Les triangles, chacun sous la forme de trois indices de ``points``.

    Raises:
        ValueError: si une coordonnée n'est pas finie (``NaN`` ou infini).

    """
    for x, y in points:
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("les coordonnées des points doivent être finies")

    echelle = max(
        [1.0] + [abs(coordonnee) for point in points for coordonnee in point]
    )
    eps_distance = 1e-12 * echelle
    eps_aire = 1e-12 * echelle * echelle
    eps_cercle = 1e-12 * echelle**4

    uniques, origine = _points_distincts(points, eps_distance)
    if len(uniques) < 3:
        return []

    enveloppe = _enveloppe(uniques)
    if len(enveloppe) < 3 or _aire_polygone(uniques, enveloppe) <= eps_aire:
        return []

    triangles = [
        _oriente(uniques, (enveloppe[0], enveloppe[i], enveloppe[i + 1]))
        for i in range(1, len(enveloppe) - 1)
    ]
    _rendre_delaunay(triangles, uniques, eps_cercle)

    sur_enveloppe = set(enveloppe)
    interieurs = sorted(
        (i for i in range(len(uniques)) if i not in sur_enveloppe),
        key=lambda i: uniques[i],
    )
    for indice in interieurs:
        _inserer(triangles, uniques, indice, eps_aire, eps_cercle)

    _rendre_delaunay(triangles, uniques, eps_cercle)
    return [(origine[a], origine[b], origine[c]) for a, b, c in triangles]


def _points_distincts(
    points: list[Point], eps: float
) -> tuple[list[Point], list[int]]:
    """Retirer les points confondus, en gardant l'indice d'origine du premier."""
    uniques: list[Point] = []
    origine: list[int] = []
    for indice, point in enumerate(points):
        if any(
            abs(point[0] - autre[0]) <= eps and abs(point[1] - autre[1]) <= eps
            for autre in uniques
        ):
            continue
        uniques.append(point)
        origine.append(indice)
    return uniques, origine


def _orient(a: Point, b: Point, c: Point) -> float:
    """Produit vectoriel de (a, b) et (a, c) : positif si (a, b, c) est direct."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _oriente(points: list[Point], triangle: Triangle) -> Triangle:
    """Réordonner un triangle pour que ses sommets tournent dans le sens direct."""
    a, b, c = triangle
    if _orient(points[a], points[b], points[c]) > 0:
        return (a, b, c)
    return (a, c, b)


def _enveloppe(points: list[Point]) -> list[int]:
    """Enveloppe convexe (chaîne monotone), dans le sens direct, sans point aligné."""
    ordre = sorted(range(len(points)), key=lambda i: points[i])

    def demi(sequence: list[int]) -> list[int]:
        arete: list[int] = []
        for indice in sequence:
            while len(arete) >= 2 and _orient(
                points[arete[-2]], points[arete[-1]], points[indice]
            ) <= 0:
                arete.pop()
            arete.append(indice)
        return arete

    bas = demi(ordre)
    haut = demi(ordre[::-1])
    return bas[:-1] + haut[:-1]


def _aire_polygone(points: list[Point], polygone: list[int]) -> float:
    """Aire d'un polygone fermé, par la formule du lacet."""
    total = 0.0
    for i, indice in enumerate(polygone):
        x1, y1 = points[indice]
        x2, y2 = points[polygone[(i + 1) % len(polygone)]]
        total += x1 * y2 - x2 * y1
    return abs(total) / 2


def _sur_segment(p: Point, a: Point, b: Point, eps: float) -> bool:
    """Indiquer si ``p`` est sur le segment ``[a, b]``, à ``eps`` près."""
    if abs(_orient(a, b, p)) > eps:
        return False
    return (
        min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps
        and min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps
    )


def _cercle(a: Point, b: Point, c: Point, p: Point) -> float:
    """Déterminant du cercle passant par ``a``, ``b``, ``c``, évalué en ``p``.

    Positif si ``p`` est strictement à l'intérieur du cercle circonscrit,
    lorsque ``(a, b, c)`` est dans le sens direct.
    """
    ax, ay = a[0] - p[0], a[1] - p[1]
    bx, by = b[0] - p[0], b[1] - p[1]
    cx, cy = c[0] - p[0], c[1] - p[1]
    return (
        (ax * ax + ay * ay) * (bx * cy - by * cx)
        - (bx * bx + by * by) * (ax * cy - ay * cx)
        + (cx * cx + cy * cy) * (ax * by - ay * bx)
    )


def _troisieme(triangle: Triangle, a: int, b: int) -> int | None:
    """Sommet de ``triangle`` autre que ``a`` et ``b``."""
    for sommet in triangle:
        if sommet != a and sommet != b:
            return sommet
    return None


def _voisin(triangles: list[Triangle], a: int, b: int, sauf: int) -> int:
    """Retourner l'indice du triangle partageant ``(a, b)``, autre que ``sauf``."""
    for indice, triangle in enumerate(triangles):
        if indice != sauf and a in triangle and b in triangle:
            return indice
    return -1


def _localiser(
    triangles: list[Triangle], points: list[Point], p: int, eps: float
) -> tuple[int, tuple[int, int] | None]:
    """Trouver le triangle contenant ``p``, ou l'arête qui le porte."""
    for indice, triangle in enumerate(triangles):
        a, b, c = (points[sommet] for sommet in triangle)
        if (
            _orient(a, b, points[p]) > eps
            and _orient(b, c, points[p]) > eps
            and _orient(c, a, points[p]) > eps
        ):
            return indice, None
    for triangle in triangles:
        for i in range(3):
            a, b = triangle[i], triangle[(i + 1) % 3]
            if _sur_segment(points[p], points[a], points[b], eps):
                return -1, (a, b)
    return -1, None


def _inserer(
    triangles: list[Triangle],
    points: list[Point],
    p: int,
    eps_aire: float,
    eps_cercle: float,
) -> None:
    """Insérer le point ``p`` dans la triangulation, puis rétablir Delaunay."""
    indice, arete = _localiser(triangles, points, p, eps_aire)
    nouveaux: list[Triangle] = []

    if arete is None:
        if indice < 0:
            return
        a, b, c = triangles.pop(indice)
        nouveaux = [
            _oriente(points, (a, b, p)),
            _oriente(points, (b, c, p)),
            _oriente(points, (c, a, p)),
        ]
    else:
        a, b = arete
        cibles = [
            i for i, t in enumerate(triangles) if a in t and b in t
        ]
        if not cibles:
            return
        for i in cibles:
            c = _troisieme(triangles[i], a, b)
            if c is None:
                return
            nouveaux.append(_oriente(points, (a, p, c)))
            nouveaux.append(_oriente(points, (p, b, c)))
        for i in sorted(cibles, reverse=True):
            del triangles[i]

    triangles.extend(nouveaux)

    queue: list[tuple[int, int]] = []
    for triangle in nouveaux:
        position = triangle.index(p)
        queue.append((triangle[(position + 1) % 3], triangle[(position + 2) % 3]))
    _retourner(triangles, points, p, queue, eps_cercle)


def _retourner(
    triangles: list[Triangle],
    points: list[Point],
    p: int,
    queue: list[tuple[int, int]],
    eps: float,
) -> None:
    """Retourner les arêtes opposées à ``p`` tant que le cercle n'est pas vide."""
    limite = 100 * len(points) + 100
    for _ in range(limite):
        if not queue:
            return
        a, b = queue.pop()
        indice = -1
        for i, triangle in enumerate(triangles):
            if p in triangle and a in triangle and b in triangle:
                indice = i
                break
        if indice < 0:
            continue
        triangle = triangles[indice]
        position = triangle.index(p)
        u, v = triangle[(position + 1) % 3], triangle[(position + 2) % 3]
        autre = _voisin(triangles, u, v, indice)
        if autre < 0:
            continue
        d = _troisieme(triangles[autre], u, v)
        if d is None or d == p:
            continue
        if _cercle(points[p], points[u], points[v], points[d]) <= eps:
            continue
        for i in sorted((indice, autre), reverse=True):
            del triangles[i]
        triangles.append(_oriente(points, (p, u, d)))
        triangles.append(_oriente(points, (p, d, v)))
        queue.append((u, d))
        queue.append((d, v))
    return


def _rendre_delaunay(
    triangles: list[Triangle], points: list[Point], eps: float
) -> None:
    """Retourner toutes les arêtes non conformes, jusqu'à stabilisation."""
    limite = 200 * len(points) + 200
    for _ in range(limite):
        change = False
        for indice, triangle in enumerate(triangles):
            for i in range(3):
                a, b, c = triangle[i], triangle[(i + 1) % 3], triangle[(i + 2) % 3]
                voisin = _voisin(triangles, a, b, indice)
                if voisin < 0:
                    continue
                d = _troisieme(triangles[voisin], a, b)
                if d is None:
                    continue
                if _cercle(points[a], points[b], points[c], points[d]) <= eps:
                    continue
                for i2 in sorted((indice, voisin), reverse=True):
                    del triangles[i2]
                triangles.append(_oriente(points, (c, a, d)))
                triangles.append(_oriente(points, (c, d, b)))
                change = True
                break
            if change:
                break
        if not change:
            return
    return
