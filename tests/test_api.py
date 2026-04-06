from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "endpoints" in data
    assert "upload" in data["endpoints"]


def test_list_documents():
    response = client.get("/documents/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_query_empty_question():
    response = client.post("/query", json={"question": "  "})
    assert response.status_code == 400


def test_delete_nonexistent_doc():
    response = client.delete("/documents/nonexistent-id")
    assert response.status_code == 404
