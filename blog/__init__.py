"""API REST du blog personnel (Flask + SQLite)."""
import os
import secrets
from pathlib import Path

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from . import articles, auth, comments, db, friends


def _secret_key(instance_path):
    """Lit SECRET_KEY, sinon en génère une et la conserve dans instance/."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = Path(instance_path) / "secret_key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path.read_text().strip()


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.update(
        DATABASE=os.environ.get("DATABASE") or os.path.join(app.instance_path, "blog.db"),
        CORS_ORIGINS=os.environ.get("CORS_ORIGINS", "http://localhost:5173"),
        MAX_CONTENT_LENGTH=256 * 1024,
    )
    app.config.update(config or {})
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _secret_key(app.instance_path)
    app.json.ensure_ascii = False

    db.init_app(app)
    for module in (auth, articles, friends, comments):
        app.register_blueprint(module.bp)

    @app.after_request
    def cors(response):
        origin = request.headers.get("Origin")
        allowed = [o.strip().rstrip("/") for o in app.config["CORS_ORIGINS"].split(",")]
        if origin and origin in allowed:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
            response.headers["Vary"] = "Origin"
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    return app
