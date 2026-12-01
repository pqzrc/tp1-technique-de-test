"""Application web du service ``Triangulator``."""

from __future__ import annotations

import os
import uuid

from flask import Flask, Response

from .geometry import triangulate
from .point_set_manager import (
    PointSetManagerUnavailableError,
    PointSetNotFoundError,
    fetch_pointset,
)
from .serialization import SerializationError, decode_pointset, encode_triangles


def create_app(config: dict | None = None) -> Flask:
    """Créer l'application Flask configurée."""
    app = Flask(__name__)
    url_psm = os.environ.get("POINT_SET_MANAGER_URL", "http://localhost:8080")
    delai = float(os.environ.get("POINT_SET_MANAGER_TIMEOUT", "5"))
    app.config.from_mapping(
        POINT_SET_MANAGER_URL=url_psm,
        POINT_SET_MANAGER_TIMEOUT=delai,
    )
    if config:
        app.config.update(config)
    app.add_url_rule(
        "/triangulation/<point_set_id>",
        "triangulation",
        triangulation,
        methods=["GET"],
    )
    return app


def triangulation(point_set_id: str) -> tuple[dict[str, str], int] | Response:
    """Renvoyer la triangulation binaire du PointSet demandé."""
    try:
        uuid.UUID(point_set_id)
    except ValueError:
        return _erreur("INVALID_ID", "identifiant de PointSet invalide", 400)

    try:
        donnees = fetch_pointset(point_set_id)
    except PointSetNotFoundError:
        return _erreur("NOT_FOUND", "PointSet introuvable", 404)
    except PointSetManagerUnavailableError:
        return _erreur(
            "POINT_SET_MANAGER_UNAVAILABLE", "PointSetManager indisponible", 503
        )

    try:
        points = decode_pointset(donnees)
    except SerializationError:
        return _erreur("INVALID_POINTSET", "contenu binaire invalide", 500)

    try:
        triangles = triangulate(points)
    except Exception:
        return _erreur("TRIANGULATION_FAILED", "échec de la triangulation", 500)

    return Response(
        encode_triangles(points, triangles), mimetype="application/octet-stream"
    )


def _erreur(code: str, message: str, statut: int) -> tuple[dict[str, str], int]:
    return {"code": code, "message": message}, statut
