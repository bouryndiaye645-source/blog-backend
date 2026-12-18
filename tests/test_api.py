import pytest

from blog import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "test.db"), "SECRET_KEY": "cle-de-test-" * 4, "TESTING": True})
    return app.test_client()


def register(client, username):
    r = client.post("/api/auth/register", json={"full_name": username.title(), "username": username, "password": "secret123"})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json['token']}"}, r.json["user"]["id"]


def article(client, auth, title, public):
    r = client.post("/api/articles", headers=auth, json={"title": title, "content": "Texte", "is_public": public})
    assert r.status_code == 201
    return r.json["id"]


def titles(client, auth, scope="all"):
    return [a["title"] for a in client.get(f"/api/articles?scope={scope}", headers=auth).json]


def test_authentification(client):
    register(client, "awa")
    duplicate = {"full_name": "Autre", "username": "AWA", "password": "secret123"}
    assert client.post("/api/auth/register", json=duplicate).status_code == 409
    assert client.post("/api/auth/login", json={"username": "awa", "password": "faux"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "awa", "password": "secret123"}).status_code == 200
    assert client.get("/api/articles").status_code == 401
    assert client.get("/api/articles", headers={"Authorization": "Bearer faux"}).status_code == 401


def test_visibilite_et_amis(client):
    awa, awa_id = register(client, "awa")
    moussa, moussa_id = register(client, "moussa")
    public = article(client, awa, "Public", True)
    private = article(client, awa, "Privé", False)

    # Sans amitié, rien n'est visible.
    assert titles(client, moussa) == []
    assert client.get(f"/api/articles/{public}", headers=moussa).status_code == 404

    assert client.post(f"/api/friends/{moussa_id}", headers=awa).status_code == 201
    assert client.post(f"/api/friends/{awa_id}", headers=moussa).status_code == 201  # sans doublon
    assert [f["username"] for f in client.get("/api/friends", headers=moussa).json] == ["awa"]
    assert titles(client, moussa) == ["Public"]
    assert titles(client, moussa, "mine") == []
    assert titles(client, awa, "mine") == ["Privé", "Public"]
    assert client.get(f"/api/articles/{private}", headers=moussa).status_code == 404

    client.delete(f"/api/friends/{awa_id}", headers=moussa)
    assert titles(client, moussa) == []


def test_modification_reservee_a_l_auteur(client):
    awa, _ = register(client, "awa")
    moussa, moussa_id = register(client, "moussa")
    post = article(client, awa, "Titre", True)
    client.post(f"/api/friends/{moussa_id}", headers=awa)
    change = {"title": "Nouveau", "content": "Texte", "is_public": False}

    assert client.put(f"/api/articles/{post}", headers=moussa, json=change).status_code == 403
    assert client.delete(f"/api/articles/{post}", headers=moussa).status_code == 403
    assert client.put(f"/api/articles/{post}", headers=awa, json=change).json["title"] == "Nouveau"
    assert client.delete(f"/api/articles/{post}", headers=awa).status_code == 204
    assert client.get(f"/api/articles/{post}", headers=awa).status_code == 404


def test_commentaires(client):
    awa, _ = register(client, "awa")
    moussa, moussa_id = register(client, "moussa")
    post = article(client, awa, "Titre", True)
    url = f"/api/articles/{post}/comments"

    assert client.post(url, headers=moussa, json={"content": "Bravo"}).status_code == 404
    client.post(f"/api/friends/{moussa_id}", headers=awa)
    comment = client.post(url, headers=moussa, json={"content": "Bravo"}).json
    assert client.get(url, headers=awa).json[0]["content"] == "Bravo"
    assert client.delete(f"/api/comments/{comment['id']}", headers=awa).status_code == 404
    assert client.delete(f"/api/comments/{comment['id']}", headers=moussa).status_code == 204
    assert client.get(url, headers=awa).json == []


def test_recherche_et_validation(client):
    awa, awa_id = register(client, "awa")
    register(client, "moussa")
    found = client.get("/api/users/search?username=mous", headers=awa).json
    assert [u["username"] for u in found] == ["moussa"]
    assert client.get("/api/users/search?username=%25", headers=awa).json == []
    assert client.post(f"/api/friends/{awa_id}", headers=awa).status_code == 400
    empty = {"title": " ", "content": "x", "is_public": True}
    assert client.post("/api/articles", headers=awa, json=empty).status_code == 400


def test_cors(client):
    ok = client.options("/api/articles", headers={"Origin": "http://localhost:5173"})
    assert ok.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    refused = client.options("/api/articles", headers={"Origin": "http://exemple.test"})
    assert "Access-Control-Allow-Origin" not in refused.headers
