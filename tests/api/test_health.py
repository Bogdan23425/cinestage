from fastapi.testclient import TestClient

from cinestage.main import create_app


def test_live_returns_ok() -> None:
    client = TestClient(create_app())
    responce = client.get("/health/live")

    assert responce.status_code == 200
    assert responce.json() == {"status": "ok"}
