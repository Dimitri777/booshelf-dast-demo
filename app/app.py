"""
Учебное приложение "Bookshelf" — простое REST API для управления списком
книг. Служит "мишенью" (target) для демонстрации DAST-тестирования
(Dynamic Application Security Testing) в CI/CD-пайплайне.
"""
from __future__ import annotations

import html
import uuid
from dataclasses import dataclass, asdict
from typing import Dict

from flask import Flask, jsonify, request, abort

app = Flask(__name__)


@dataclass
class Book:
    id: str
    title: str
    author: str
    year: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


_BOOKS: Dict[str, Book] = {}


@app.after_request
def set_security_headers(response):
    """Базовые security-заголовки, закрывающие часть DAST-предупреждений
    (X-Content-Type-Options, Cross-Origin-Resource-Policy, Cache-Control)."""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@app.get("/books")
def list_books():
    return jsonify([b.to_dict() for b in _BOOKS.values()]), 200


@app.post("/books")
def create_book():
    payload = request.get_json(silent=True) or {}
    title = payload.get("title")
    author = payload.get("author")

    if not title or not isinstance(title, str):
        abort(400, description="Field 'title' is required and must be a string")
    if not author or not isinstance(author, str):
        abort(400, description="Field 'author' is required and must be a string")

    year = payload.get("year")
    if year is not None and not isinstance(year, int):
        abort(400, description="Field 'year' must be an integer")

    book_id = str(uuid.uuid4())
    _BOOKS[book_id] = Book(
        id=book_id,
        title=html.escape(title.strip())[:200],
        author=html.escape(author.strip())[:200],
        year=year,
    )
    return jsonify(_BOOKS[book_id].to_dict()), 201


@app.get("/books/<book_id>")
def get_book(book_id: str):
    book = _BOOKS.get(book_id)
    if book is None:
        abort(404, description="Book not found")
    return jsonify(book.to_dict()), 200


@app.delete("/books/<book_id>")
def delete_book(book_id: str):
    if book_id not in _BOOKS:
        abort(404, description="Book not found")
    del _BOOKS[book_id]
    return "", 204


@app.errorhandler(400)
@app.errorhandler(404)
def handle_error(err):
    return jsonify({"error": err.description}), err.code


def create_app() -> Flask:
    return app


if __name__ == "__main__":
    # host=0.0.0.0 нужен, чтобы DAST-сканер (ZAP) в CI мог достучаться до приложения.
    app.run(host="0.0.0.0", port=5000)