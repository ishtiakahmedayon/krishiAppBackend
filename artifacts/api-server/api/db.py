"""
api/db.py — Shared database connection helpers used by all blueprints.
"""

import os
import sqlite3
from flask import g

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "krishiapp.db")


def get_db():
    """Return a per-request SQLite connection, stored on Flask's `g`."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(exception=None):
    """Tear down the per-request connection."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def require_api_key():
    """
    Validate the X-API-KEY header against the API_KEY env variable.
    Returns a Flask error response tuple if invalid, or None if OK.
    """
    from flask import request, jsonify
    expected = os.environ.get("API_KEY", "changeme-dev-key")
    provided = request.headers.get("X-API-KEY", "")
    if provided != expected:
        return jsonify({"error": "অবৈধ API কী"}), 401
    return None
