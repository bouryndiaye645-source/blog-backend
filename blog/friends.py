"""Recherche d'utilisateurs et cercle d'amis."""
from flask import Blueprint, abort, g, jsonify, request

from .articles import FRIEND_IDS
from .auth import login_required, public_user
from .db import get_db

bp = Blueprint("friends", __name__, url_prefix="/api")


def _pair(other_id):
    return tuple(sorted((g.user["id"], other_id)))


@bp.get("/users/search")
@login_required
def search():
    query = request.args.get("username", "").strip()
    if not query:
        return jsonify([])
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    rows = get_db().execute(
        f"""SELECT *, id IN ({FRIEND_IDS}) AS is_friend FROM users
            WHERE id != :me AND username LIKE :q ESCAPE '\\'
            ORDER BY username LIMIT 20""",
        {"me": g.user["id"], "q": f"%{escaped}%"},
    )
    return jsonify([{**public_user(r), "is_friend": bool(r["is_friend"])} for r in rows])


@bp.get("/friends")
@login_required
def index():
    rows = get_db().execute(
        f"SELECT * FROM users WHERE id IN ({FRIEND_IDS}) ORDER BY full_name COLLATE NOCASE",
        {"me": g.user["id"]},
    )
    return jsonify([public_user(r) for r in rows])


@bp.post("/friends/<int:user_id>")
@login_required
def add(user_id):
    if user_id == g.user["id"]:
        abort(400, "Vous ne pouvez pas vous ajouter vous-même.")
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        abort(404, "Utilisateur introuvable.")
    with db:
        db.execute("INSERT OR IGNORE INTO friendships (user_low, user_high) VALUES (?, ?)", _pair(user_id))
    return jsonify(public_user(user)), 201


@bp.delete("/friends/<int:user_id>")
@login_required
def remove(user_id):
    db = get_db()
    with db:
        db.execute("DELETE FROM friendships WHERE user_low = ? AND user_high = ?", _pair(user_id))
    return "", 204
