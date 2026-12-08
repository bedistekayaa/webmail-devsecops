import re

import pytest

from app import create_app

PASSWORD = "test-only-password"


@pytest.fixture()
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "DATABASE": str(tmp_path / "test.db"),
        "DEMO_PASSWORD": PASSWORD,
    })


@pytest.fixture()
def client(app):
    return app.test_client()


def get_csrf(client, path="/login"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


@pytest.fixture()
def logged_in(client):
    token = get_csrf(client)
    resp = client.post("/login", data={"username": "alice", "password": PASSWORD,
                                       "csrf_token": token})
    assert resp.status_code == 302
    return client
