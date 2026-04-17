from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_root_endpoint(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "running" in response.json()["message"]


def test_health_head_endpoint(client: TestClient) -> None:
    response = client.head("/api/v1/health")

    assert response.status_code == 200


def test_root_head_endpoint(client: TestClient) -> None:
    response = client.head("/")

    assert response.status_code == 200