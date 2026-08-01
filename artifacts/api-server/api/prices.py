"""
api/prices.py — Routes for vegetable / product price data.

Endpoints:
  GET   /api/prices              list all prices (optionally filter by category)
  GET   /api/prices/<name>       get a single price by name
  PATCH /api/prices/<name>       update a single price (protected)
  POST  /api/prices/bulk         bulk insert/update (protected)
"""

from flask import Blueprint, jsonify, request
from .db import get_db, close_db, require_api_key

prices_bp = Blueprint("prices", __name__)
prices_bp.teardown_app_request(close_db)


@prices_bp.route("/api/prices", methods=["GET"])
def list_prices():
    """
    Returns all prices.
    Optional query param: ?category=সবজি  to filter by category.
    """
    db = get_db()
    category = request.args.get("category")
    if category:
        rows = db.execute(
            "SELECT * FROM prices WHERE category = ? ORDER BY name", (category,)
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM prices ORDER BY category, name"
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@prices_bp.route("/api/prices/categories", methods=["GET"])
def list_categories():
    """Returns the distinct list of price categories."""
    db = get_db()
    rows = db.execute(
        "SELECT DISTINCT category FROM prices ORDER BY category"
    ).fetchall()
    return jsonify([r["category"] for r in rows])


@prices_bp.route("/api/prices/<path:name>", methods=["GET"])
def get_price(name):
    """Get a single price entry by exact name."""
    db = get_db()
    row = db.execute("SELECT * FROM prices WHERE name = ?", (name,)).fetchone()
    if row is None:
        return jsonify({"error": f"'{name}' নামে কোনো পণ্য পাওয়া যায়নি"}), 404
    return jsonify(dict(row))


@prices_bp.route("/api/prices/<path:name>", methods=["PATCH"])
def update_price(name):
    """Update the price of a single item by name. Protected by API key."""
    err = require_api_key()
    if err:
        return err

    body = request.get_json(force=True, silent=True) or {}
    price = body.get("price")
    if price is None:
        return jsonify({"error": "'price' ফিল্ড প্রয়োজন"}), 400
    try:
        price = float(price)
    except (TypeError, ValueError):
        return jsonify({"error": "'price' অবশ্যই সংখ্যা হতে হবে"}), 400

    db = get_db()
    result = db.execute(
        "UPDATE prices SET price = ? WHERE name = ?", (price, name)
    )
    if result.rowcount == 0:
        return jsonify({"error": f"'{name}' নামে কোনো পণ্য পাওয়া যায়নি"}), 404
    db.commit()
    return jsonify({"status": "ok", "name": name, "price": price})


@prices_bp.route("/api/prices/bulk", methods=["POST"])
def bulk_update_prices():
    """
    Bulk insert/update prices. Body: JSON list of objects:
      [{"name": "আলু", "name_possessive": "আলুর", "price": 30.0,
        "unit": "টাকা/কেজি", "category": "সবজি"}, ...]
    Matched by unique `name`.
    """
    err = require_api_key()
    if err:
        return err

    items = request.get_json(force=True, silent=True)
    if not isinstance(items, list):
        return jsonify({"error": "রিকোয়েস্ট বডি অবশ্যই JSON লিস্ট হতে হবে"}), 400

    db = get_db()
    updated = 0
    for item in items:
        try:
            db.execute(
                """INSERT INTO prices (name, name_possessive, price, unit, category)
                   VALUES (:name, :name_possessive, :price, :unit, :category)
                   ON CONFLICT(name) DO UPDATE SET
                     name_possessive = excluded.name_possessive,
                     price = excluded.price,
                     unit = excluded.unit,
                     category = excluded.category""",
                item,
            )
            updated += 1
        except Exception as e:
            return jsonify({"error": f"আইটেম প্রক্রিয়া করতে সমস্যা: {e}"}), 400
    db.commit()
    return jsonify({"status": "ok", "count": updated})
