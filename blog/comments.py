"""Commentaires (fonctionnalité bonus)."""
from flask import Blueprint, abort, g, jsonify

from .articles import visible_article
from .auth import login_required
from .db import get_db
from .utils import json_body, text_field

bp = Blueprint("comments", __name__, url_prefix="/api")

SELECT = """
    SELECT c.*, u.full_name, u.username
    FROM comments c JOIN users u ON u.id = c.author_id
"""


def _serialize(row):
    return {
        "id": row["id"],
        "content": row["content"],
        "created_at": row["created_at"],
        "author": {"id": row["author_id"], "full_name": row["full_name"], "username": row["username"]},
    }


@bp.get("/articles/<int:article_id>/comments")
@login_required
def index(article_id):
    visible_article(article_id)
    rows = get_db().execute(f"{SELECT} WHERE c.article_id = ? ORDER BY c.id", (article_id,))
    return jsonify([_serialize(r) for r in rows])


@bp.post("/articles/<int:article_id>/comments")
@login_required
def create(article_id):
    visible_article(article_id)
    content = text_field(json_body(), "content", "Commentaire", 2000)
    db = get_db()
    with db:
        cursor = db.execute(
            "INSERT INTO comments (article_id, author_id, content) VALUES (?, ?, ?)",
            (article_id, g.user["id"], content),
        )
    row = db.execute(f"{SELECT} WHERE c.id = ?", (cursor.lastrowid,)).fetchone()
    return jsonify(_serialize(row)), 201


@bp.delete("/comments/<int:comment_id>")
@login_required
def destroy(comment_id):
    db = get_db()
    row = db.execute("SELECT * FROM comments WHERE id = ?", (comment_id,)).fetchone()
    # Un utilisateur peut toujours retirer son propre commentaire.
    if row is None or row["author_id"] != g.user["id"]:
        abort(404, "Commentaire introuvable.")
    with db:
        db.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
    return "", 204
