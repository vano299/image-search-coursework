"""Тесты REST API. Для них не нужны модель и индекс: подставляется поддельный движок."""
import pytest
from fastapi.testclient import TestClient

from src import config
from src.api import app


class FakeEngine:
    model_name = "fake-model"
    size = 3

    def search(self, query, top_k):
        return [
            {"id": i, "title": f"{query} #{i}", "score": 1.0 - 0.1 * i, "thumbnail_b64": "AAAA"}
            for i in range(min(top_k, 3))
        ]


class BrokenEngine(FakeEngine):
    def search(self, query, top_k):
        raise RuntimeError("boom")


@pytest.fixture
def client(monkeypatch, tmp_path):
    # журнал тестовых запросов пишется во временную папку, а не в рабочий logs/
    monkeypatch.setattr(config, "LOG_DIR", tmp_path)
    app.state.engine = FakeEngine()
    with TestClient(app) as test_client:
        yield test_client
    app.state.engine = None


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok" and body["items"] == 3


def test_search_returns_hits(client):
    response = client.post("/search", json={"query": "красные кроссовки", "top_k": 2})
    assert response.status_code == 200
    body = response.json()
    assert len(body["hits"]) == 2
    assert body["hits"][0]["score"] >= body["hits"][1]["score"]
    assert body["hits"][0]["thumbnail_b64"] == "AAAA"


def test_search_without_thumbnails(client):
    response = client.post("/search", json={"query": "bag", "include_thumbnails": False})
    assert response.status_code == 200
    assert response.json()["hits"][0]["thumbnail_b64"] is None


@pytest.mark.parametrize("payload", [
    {"query": ""},
    {"query": "   "},
    {"query": "x" * 301},
    {"query": "bag", "top_k": 0},
    {"query": "bag", "top_k": 1000},
    {},
])
def test_search_validation_errors(client, payload):
    assert client.post("/search", json=payload).status_code == 422


def test_search_engine_failure_returns_500(client):
    app.state.engine = BrokenEngine()
    assert client.post("/search", json={"query": "bag"}).status_code == 500
