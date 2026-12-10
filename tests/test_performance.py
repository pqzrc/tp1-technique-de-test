"""Mesurer le calcul et les conversions, sans imposer la vitesse d'une machine."""

import random
from time import perf_counter

import pytest

from triangulator.geometry import triangulate
from triangulator.serialization import (
    decode_pointset,
    decode_triangles,
    encode_pointset,
    encode_triangles,
)


def _mesurer(etape, fonction, *arguments):
    """Exécuter la fonction, afficher sa durée et renvoyer son résultat."""
    debut = perf_counter()
    resultat = fonction(*arguments)
    duree = perf_counter() - debut
    print(f"  {etape} : {duree:.6f} s")
    return resultat


@pytest.mark.performance
@pytest.mark.parametrize("n", [10, 100, 1000])
def test_durees(n):
    """Mesurer chaque étape sur les mêmes points, préparés avant le chronomètre."""
    hasard = random.Random(42)
    points = [(x, hasard.randrange(1000)) for x in range(n)]

    print(f"\n{n} points :")
    entree = _mesurer("Écrire les points", encode_pointset, points)
    lus = _mesurer("Lire les points", decode_pointset, entree)
    triangles = _mesurer("Trianguler", triangulate, lus)
    sortie = _mesurer("Écrire les triangles", encode_triangles, lus, triangles)
    relus = _mesurer("Lire les triangles", decode_triangles, sortie)

    assert relus == (points, triangles)
    assert {i for triangle in triangles for i in triangle} == set(range(n))
