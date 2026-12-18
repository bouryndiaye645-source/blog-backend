"""Fonctions de validation partagées."""
from flask import abort, request


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Corps de requête JSON invalide.")
    return data


def text_field(data, name, label, max_length, min_length=1):
    value = data.get(name)
    value = value.strip() if isinstance(value, str) else ""
    if len(value) < min_length:
        abort(400, f"{label} : au moins {min_length} caractère(s) requis.")
    if len(value) > max_length:
        abort(400, f"{label} : {max_length} caractères maximum.")
    return value
