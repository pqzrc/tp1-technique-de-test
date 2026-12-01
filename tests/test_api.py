"""Tests d'intégration de l'API ``Triangulator``."""

from __future__ import annotations

from unittest import mock

import pytest

from triangulator.app import create_app
from triangulator.point_set_manager import (
    PointSetManagerUnavailableError,
    PointSetNotFoundError,
)
from triangulator.serialization import decode_triangles, encode_pointset

UUID_VALIDE = "123e4567-e89b-12d3-a456-426614174000"
FETCH = "triangulator.app.fetch_pointset"


@pytest.fixture
def app():
    """Application de test, dont le PointSetManager sera simulé."""
    return create_app({"TESTING": True})


@pytest.fixture
def client(app):
    """Client de test Flask."""
    return app.test_client()


def _verifie_erreur_json(reponse, statut):
    assert reponse.status_code == statut
    assert reponse.mimetype == "application/json"
    corps = reponse.get_json()
    assert set(corps) == {"code", "message"}
    assert isinstance(corps["code"], str)
    assert isinstance(corps["message"], str)


def test_200_avec_pointset_valide(client):
    """Un PointSet valide répond 200 en octet-stream avec les bons triangles."""
    points = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    with mock.patch(FETCH, return_value=encode_pointset(points)) as fetch:
        reponse = client.get(f"/triangulation/{UUID_VALIDE}")

    assert reponse.status_code == 200
    assert reponse.mimetype == "application/octet-stream"
    points_recus, triangles = decode_triangles(reponse.data)
    assert points_recus == points
    assert len(triangles) == 2
    fetch.assert_called_once_with(UUID_VALIDE)


@pytest.mark.parametrize("identifiant", ["lkj", "123", "pas-un-uuid"])
def test_400_identifiant_invalide(client, identifiant):
    """Un identifiant mal formé répond 400 sans appeler le PointSetManager."""
    with mock.patch(FETCH) as fetch:
        reponse = client.get(f"/triangulation/{identifiant}")

    _verifie_erreur_json(reponse, 400)
    fetch.assert_not_called()


def test_404_pointset_introuvable(client):
    """Un PointSet inconnu du PointSetManager répond 404."""
    with mock.patch(FETCH, side_effect=PointSetNotFoundError(UUID_VALIDE)):
        reponse = client.get(f"/triangulation/{UUID_VALIDE}")

    _verifie_erreur_json(reponse, 404)


def test_503_pointset_manager_indisponible(client):
    """Un PointSetManager indisponible répond 503."""
    with mock.patch(FETCH, side_effect=PointSetManagerUnavailableError("down")):
        reponse = client.get(f"/triangulation/{UUID_VALIDE}")

    _verifie_erreur_json(reponse, 503)


def test_500_binaire_invalide(client):
    """Un contenu binaire invalide du PointSetManager ne répond pas 200."""
    with mock.patch(FETCH, return_value=b"\xff\xff"):
        reponse = client.get(f"/triangulation/{UUID_VALIDE}")

    _verifie_erreur_json(reponse, 500)


def test_500_exception_triangulation(client):
    """Une exception du calcul répond 500."""
    points = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
    with mock.patch(FETCH, return_value=encode_pointset(points)), mock.patch(
        "triangulator.app.triangulate", side_effect=RuntimeError("boom")
    ):
        reponse = client.get(f"/triangulation/{UUID_VALIDE}")

    _verifie_erreur_json(reponse, 500)


def test_deux_demandes_consecutives(client):
    """Deux demandes successives ne se mélangent pas."""
    carre = encode_pointset([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    triangle = encode_pointset([(0.0, 0.0), (2.0, 0.0), (0.0, 2.0)])
    with mock.patch(FETCH, side_effect=[carre, triangle]):
        premiere = client.get(f"/triangulation/{UUID_VALIDE}")
        seconde = client.get(f"/triangulation/{UUID_VALIDE}")

    assert len(decode_triangles(premiere.data)[1]) == 2
    assert len(decode_triangles(seconde.data)[1]) == 1


def test_retour_a_la_normale(client):
    """Après une panne, une nouvelle requête réussit sans redémarrer."""
    triangle = encode_pointset([(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)])
    with mock.patch(
        FETCH, side_effect=[PointSetManagerUnavailableError("down"), triangle]
    ):
        echec = client.get(f"/triangulation/{UUID_VALIDE}")
        succes = client.get(f"/triangulation/{UUID_VALIDE}")

    assert echec.status_code == 503
    assert succes.status_code == 200
