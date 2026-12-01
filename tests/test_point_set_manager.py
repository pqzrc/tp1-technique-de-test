"""Tests du client HTTP ``PointSetManager``."""

from __future__ import annotations

import urllib.error
from unittest import mock

import pytest
from flask import Flask

from triangulator.point_set_manager import (
    PointSetManagerUnavailableError,
    PointSetNotFoundError,
    fetch_pointset,
)

URL = "http://psm.test"
DELAI = 1.0
URLOPEN = "triangulator.point_set_manager.urllib.request.urlopen"


@pytest.fixture
def app():
    """Application minimale portant la configuration du client."""
    application = Flask(__name__)
    application.config["POINT_SET_MANAGER_URL"] = URL
    application.config["POINT_SET_MANAGER_TIMEOUT"] = DELAI
    return application


def test_retourne_les_octets_sur_200(app):
    """Une réponse 200 renvoie le corps binaire."""
    with app.app_context(), mock.patch(URLOPEN) as urlopen:
        urlopen.return_value.__enter__.return_value.read.return_value = b"\x01\x02"
        assert fetch_pointset("abc") == b"\x01\x02"


def test_url_et_delai(app):
    """La requête vise le bon endpoint avec le délai configuré."""
    with app.app_context(), mock.patch(URLOPEN) as urlopen:
        urlopen.return_value.__enter__.return_value.read.return_value = b""
        fetch_pointset("abc")
        urlopen.assert_called_once_with(f"{URL}/pointset/abc", timeout=DELAI)


def test_404_leve_not_found(app):
    """Une réponse 404 lève PointSetNotFoundError."""
    with app.app_context(), mock.patch(URLOPEN) as urlopen:
        urlopen.side_effect = urllib.error.HTTPError(
            f"{URL}/pointset/abc", 404, "Not Found", {}, None
        )
        with pytest.raises(PointSetNotFoundError):
            fetch_pointset("abc")


def test_5xx_leve_unavailable(app):
    """Une réponse 5xx lève PointSetManagerUnavailableError."""
    with app.app_context(), mock.patch(URLOPEN) as urlopen:
        urlopen.side_effect = urllib.error.HTTPError(
            f"{URL}/pointset/abc", 503, "Unavailable", {}, None
        )
        with pytest.raises(PointSetManagerUnavailableError):
            fetch_pointset("abc")


def test_connexion_refusee_leve_unavailable(app):
    """Une connexion refusée lève PointSetManagerUnavailableError."""
    with app.app_context(), mock.patch(URLOPEN) as urlopen:
        urlopen.side_effect = urllib.error.URLError("connection refused")
        with pytest.raises(PointSetManagerUnavailableError):
            fetch_pointset("abc")


def test_delai_depasse_leve_unavailable(app):
    """Un délai dépassé lève PointSetManagerUnavailableError."""
    with app.app_context(), mock.patch(URLOPEN) as urlopen:
        urlopen.side_effect = TimeoutError()
        with pytest.raises(PointSetManagerUnavailableError):
            fetch_pointset("abc")
