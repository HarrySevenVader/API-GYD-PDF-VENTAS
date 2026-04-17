from fastapi.testclient import TestClient


def _sample_payload() -> dict:
    return {
        "id_venta": "V-1001",
        "ID_Cliente": "CL-001",
        "nombre": "Juan Perez",
        "rut": "11.111.111-1",
        "telefono": "+56912345678",
        "email": "juan@correo.cl",
        "Region": "Metropolitana",
        "Comuna": "Santiago",
        "calle_nro": "Alameda 1234",
        "referencia": "Oficina 5",
        "items": [
            {
                "descripcion": "Lente monofocal",
                "cantidad": 1,
                "precio_unitario": 49990,
            }
        ],
        "notes": "Entrega en 48 horas",
    }


def test_pdf_generation_requires_api_key(client: TestClient) -> None:
    response = client.post("/api/v1/sales/pdf", json=_sample_payload())

    assert response.status_code == 401
    assert response.json()["detail"] == "Missing API key"


def test_pdf_generation_success(client: TestClient) -> None:
    response = client.post(
        "/api/v1/sales/pdf",
        headers={"x-api-key": "test-api-key"},
        json=_sample_payload(),
    )

    assert response.status_code == 201

    payload = response.json()
    assert payload["status"] == "success"
    assert payload["sale_id"] == "V-1001"
    assert payload["file_name"].endswith(".pdf")
    assert payload["file_url"].startswith("http://testserver/files/")