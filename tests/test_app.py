from fastapi.testclient import TestClient

from digital_shadow.app import create_app
from digital_shadow.config import Settings


class OfflineWorker:
    def __init__(self, uri, state):
        self.state = state

    def start(self):
        self.state.set_broker(True)

    def stop(self):
        pass


def test_routes_idle_startup_and_topic_selection():
    with TestClient(create_app(Settings(), worker_factory=OfflineWorker)) as client:
        for route in [
            "/",
            "/pyscript.json",
            "/cena.py",
            "/client/app.py",
            "/styles/app.css",
            "/health/ready",
        ]:
            assert client.get(route).status_code == 200
        assert client.get("/topicos").json()["topicos"] == ["Teste.Ponto3D.World3D"]
        assert client.put("/topicos/browser", json={"topicos": ["A", "B"]}).status_code == 200
        response = client.get("/ponto", params={"cliente": "browser"}).json()
        assert response["pontos"] == [] and response["erro"] is None
        assert response["topicos"] == {"A": 0, "B": 0}
        assert client.put("/topicos/browser", json={"topicos": ["*"]}).status_code == 400
        assert client.get("/ponto?cliente=expired").json()["registrado"] is False


def test_no_broker_web_stays_available():
    with TestClient(create_app(Settings(broker_uri=""))) as client:
        assert client.get("/").status_code == 200
        assert client.get("/health/ready").status_code == 200
        assert client.get("/ponto").json()["conectado"] is False


def test_environment_alias(monkeypatch):
    monkeypatch.delenv("BROKER_URI", raising=False)
    monkeypatch.setenv("IS_URI", "amqp://example.invalid")
    assert Settings.from_env().broker_uri == "amqp://example.invalid"
    monkeypatch.setenv("BROKER_URI", "amqp://preferred.invalid")
    assert Settings.from_env().broker_uri == "amqp://preferred.invalid"
