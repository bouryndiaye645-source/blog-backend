"""Inscription, connexion et protection des routes par jeton JWT."""
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import Blueprint, abort, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .utils import json_body, text_field

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def public_user(row):
    return {"id": row["id"], "full_name": row["full_name"], "username": row["username"]}


def _session(user):
    payload = {"sub": str(user["id"]), "exp": datetime.now(timezone.utc) + timedelta(days=7)}
    token = jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")
    return {"token": token, "user": public_user(user)}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            abort(401, "Authentification requise.")
        try:
            payload = jwt.decode(header[7:], current_app.config["SECRET_KEY"], algorithms=["HS256"])
        except jwt.InvalidTokenError:
            abort(401, "Session expirée, veuillez vous reconnecter.")
        g.user = get_db().execute("SELECT * FROM users WHERE id = ?", (payload["sub"],)).fetchone()
        if g.user is None:
            abort(401, "Compte introuvable.")
        return view(*args, **kwargs)

    return wrapped


@bp.post("/register")
def register():
    data = json_body()
    full_name = text_field(data, "full_name", "Nom complet", 80, 2)
    username = text_field(data, "username", "Nom d'utilisateur", 30, 3)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", username):
        abort(400, "Nom d'utilisateur : lettres sans accents, chiffres, « _ », « . » ou « - ».")
    password = data.get("password")
    if not isinstance(password, str) or not 6 <= len(password) <= 128:
        abort(400, "Mot de passe : entre 6 et 128 caractères.")

    db = get_db()
    try:
        with db:
            cursor = db.execute(
                "INSERT INTO users (full_name, username, password_hash) VALUES (?, ?, ?)",
                (full_name, username, generate_password_hash(password)),
            )
    except sqlite3.IntegrityError:
        abort(409, "Ce nom d'utilisateur est déjà pris.")
    user = db.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return jsonify(_session(user)), 201


@bp.post("/login")
def login():
    data = json_body()
    username, password = data.get("username"), data.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        abort(400, "Nom d'utilisateur et mot de passe requis.")
    user = get_db().execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        abort(401, "Nom d'utilisateur ou mot de passe incorrect.")
    return jsonify(_session(user))


@bp.get("/me")
@login_required
def me():
    return jsonify(public_user(g.user))
