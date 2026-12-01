"""Point d'entrée du service ``Triangulator``."""

from __future__ import annotations

from triangulator.app import create_app

app = create_app()

if __name__ == "__main__":
    app.run()
