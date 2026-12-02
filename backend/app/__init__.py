"""Flask app factory: each call builds an isolated app with its own store."""
from __future__ import annotations

import logging
import os

from flask import Flask
from flask_cors import CORS

from .errors import register_error_handlers
from .routes import bp
from .store import InMemoryTaskStore, TaskStore


def create_app(store: TaskStore | None = None) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # bound request bodies
    app.json.sort_keys = False
    app.url_map.strict_slashes = False  # /tasks and /tasks/ both work

    app.extensions["task_store"] = store or InMemoryTaskStore()

    origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()]
    CORS(app, origins=origins)

    register_error_handlers(app)
    app.register_blueprint(bp)

    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    return app
