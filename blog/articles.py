"""CRUD des articles et règles de visibilité."""
from flask import Blueprint, abort, g, jsonify, request

from .auth import login_required
from .db import get_db
from .utils import json_body, text_field

bp = Blueprint("articles", __name__, url_prefix="/api/articles")

# Visible si : je suis l'auteur, ou l'article est public ET l'auteur est mon ami.
FRIEND_IDS = """
    SELECT user_high FROM friendships WHERE user_low = :me
    UNION SELECT user_low FROM friendships WHERE user_high = :me
"""
VISIBLE = f"(a.author_id = :me OR (a.is_public = 1 AND a.author_id IN ({FRIEND_IDS})))"
SELECT = """
    SELECT a.*, u.full_name, u.username,
           (SELECT COUNT(*) FROM comments c WHERE c.article_id = a.id) AS comment_count
    FROM articles a JOIN users u ON u.id = a.author_id
"""


def serialize(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "content": row["content"],
        "is_public": bool(row["is_public"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "comment_count": row["comment_count"],
        "author": {"id": row["author_id"], "full_name": row["full_name"], "username": row["username"]},
    }


def visible_article(article_id):
    """Renvoie l'article, ou 404 (on ne révèle pas l'existence d'un article privé)."""
    row = get_db().execute(
        f"{SELECT} WHERE a.id = :id AND {VISIBLE}", {"id": article_id, "me": g.user["id"]}
    ).fetchone()
    if row is None:
        abort(404, "Article introuvable.")
    return row


def _own_article(article_id):
    row = visible_article(article_id)
    if row["author_id"] != g.user["id"]:
        abort(403, "Seul l'auteur peut modifier ou supprimer cet article.")
    return row


def _payload():
    data = json_body()
    title = text_field(data, "title", "Titre", 150)
    content = text_field(data, "content", "Contenu", 20000)
    if not isinstance(data.get("is_public"), bool):
        abort(400, "Visibilité : la valeur is_public doit être true ou false.")
    return title, content, int(data["is_public"])


@bp.get("")
@login_required
def index():
    scope = request.args.get("scope", "all")
    where = {"all": VISIBLE, "mine": "a.author_id = :me", "friends": f"{VISIBLE} AND a.author_id != :me"}
    if scope not in where:
        abort(400, "Filtre inconnu.")
    rows = get_db().execute(
        f"{SELECT} WHERE {where[scope]} ORDER BY a.created_at DESC, a.id DESC", {"me": g.user["id"]}
    )
    return jsonify([serialize(row) for row in rows])


@bp.get("/<int:article_id>")
@login_required
def show(article_id):
    return jsonify(serialize(visible_article(article_id)))


@bp.post("")
@login_required
def create():
    title, content, is_public = _payload()
    db = get_db()
    with db:
        cursor = db.execute(
            "INSERT INTO articles (author_id, title, content, is_public) VALUES (?, ?, ?, ?)",
            (g.user["id"], title, content, is_public),
        )
    return jsonify(serialize(visible_article(cursor.lastrowid))), 201


@bp.put("/<int:article_id>")
@login_required
def update(article_id):
    _own_article(article_id)
    title, content, is_public = _payload()
    db = get_db()
    with db:
        db.execute(
            "UPDATE articles SET title = ?, content = ?, is_public = ?, "
            "updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ?",
            (title, content, is_public, article_id),
        )
    return jsonify(serialize(visible_article(article_id)))


@bp.delete("/<int:article_id>")
@login_required
def destroy(article_id):
    _own_article(article_id)
    db = get_db()
    with db:
        db.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    return "", 204
