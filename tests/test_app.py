import pytest

from app.app import app as flask_app, _BOOKS


@pytest.fixture
def client():
    flask_app.config.update(TESTING=True)
    _BOOKS.clear()
    with flask_app.test_client() as c:
        yield c


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200


def test_create_and_get_book(client):
    resp = client.post("/books", json={"title": "1984", "author": "George Orwell", "year": 1949})
    assert resp.status_code == 201
    book = resp.get_json()
    assert book["title"] == "1984"

    resp2 = client.get(f"/books/{book['id']}")
    assert resp2.status_code == 200


def test_create_book_missing_fields(client):
    resp = client.post("/books", json={"title": "Only title"})
    assert resp.status_code == 400


def test_delete_book(client):
    book = client.post("/books", json={"title": "X", "author": "Y"}).get_json()
    resp = client.delete(f"/books/{book['id']}")
    assert resp.status_code == 204
    assert client.get(f"/books/{book['id']}").status_code == 404
