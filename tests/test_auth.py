def test_register_creates_user(client):
    response = client.post(
        "/auth/register", json={"email": "new@example.com", "password": "supersecret"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@example.com"
    assert "id" in body


def test_register_duplicate_email_rejected(client):
    client.post("/auth/register", json={"email": "dup@example.com", "password": "supersecret"})
    response = client.post(
        "/auth/register", json={"email": "dup@example.com", "password": "anotherpassword"}
    )
    assert response.status_code == 400


def test_login_success_returns_token(client):
    client.post("/auth/register", json={"email": "login@example.com", "password": "supersecret"})
    response = client.post(
        "/auth/login", data={"username": "login@example.com", "password": "supersecret"}
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_wrong_password_rejected(client):
    client.post("/auth/register", json={"email": "wrong@example.com", "password": "supersecret"})
    response = client.post(
        "/auth/login", data={"username": "wrong@example.com", "password": "incorrect"}
    )
    assert response.status_code == 401


def test_protected_route_requires_token(client):
    response = client.get("/documents")
    assert response.status_code == 401
