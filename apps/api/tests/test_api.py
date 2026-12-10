from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_and_demo_prediction():
    assert client.get("/api/v1/health").status_code == 200
    response = client.post("/api/v1/predict", json={"kanal": "sms", "metin": "Hemen doğrula: https://demo.invalid", "model": "mock_demo"})
    assert response.status_code == 200
    assert response.json()["tahmin"] == 1
    assert response.json()["mod"] == "demo"


def test_invalid_and_unavailable_model():
    assert client.post("/api/v1/predict", json={"kanal": "fax", "metin": "test"}).status_code == 422
    assert client.post("/api/v1/predict", json={"kanal": "sms", "metin": "test", "model": "berturk_full"}).status_code == 503


def test_xss_is_returned_as_text_not_html():
    response = client.post("/api/v1/predict", json={"kanal": "sms", "metin": "<script>alert(1)</script>", "model": "mock_demo"})
    assert response.status_code == 200
    assert "<script>" in response.json()["normalize_metin"]
