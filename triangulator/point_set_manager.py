"""Client HTTP du service ``PointSetManager``."""

from __future__ import annotations

import urllib.error
import urllib.request

from flask import current_app


class PointSetManagerError(Exception):
    """Erreur de base du client ``PointSetManager``."""


class PointSetNotFoundError(PointSetManagerError):
    """Levée quand le ``PointSetManager`` répond ``404``."""


class PointSetManagerUnavailableError(PointSetManagerError):
    """Levée quand le ``PointSetManager`` est injoignable ou indisponible."""


def fetch_pointset(point_set_id: str) -> bytes:
    """Récupérer le ``PointSet`` binaire identifié par ``point_set_id``."""
    base = current_app.config["POINT_SET_MANAGER_URL"].rstrip("/")
    timeout = current_app.config["POINT_SET_MANAGER_TIMEOUT"]
    url = f"{base}/pointset/{point_set_id}"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as reponse:
            return reponse.read()
    except urllib.error.HTTPError as erreur:
        if erreur.code == 404:
            raise PointSetNotFoundError(point_set_id) from erreur
        raise PointSetManagerUnavailableError(f"HTTP {erreur.code}") from erreur
    except (urllib.error.URLError, OSError) as erreur:
        raise PointSetManagerUnavailableError(str(erreur)) from erreur
