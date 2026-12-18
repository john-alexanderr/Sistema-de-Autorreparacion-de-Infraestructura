"""Stubs de prueba para notificaciones: simulan Telegram sin enviar mensajes reales."""

from fenix.services import notifications


class FakeTelegramResponse:
    """Respuesta HTTP de Telegram controlada por el test."""

    def __init__(
        self,
        status_code: int = 200,
        *,
        headers: dict[str, str] | None = None,
        payload: dict | None = None,
        invalid_json: bool = False,
    ) -> None:
        self.status_code = status_code
        self.headers = dict(headers or {})
        self._payload = {"ok": True} if payload is None else payload
        self._invalid_json = invalid_json

    def json(self) -> dict:
        if self._invalid_json:
            raise ValueError("stub response is not valid JSON")
        return self._payload


class TelegramStub:
    """Reemplaza ``notifications.requests.post`` por respuestas programadas."""

    def __init__(self, responses: list | None = None) -> None:
        self.responses = list(responses or [])
        self.calls: list[tuple[str, dict]] = []

    def post(self, url: str, **kwargs):
        self.calls.append((url, kwargs))
        if not self.responses:
            raise AssertionError("Unexpected notification without a scripted stub response")
        item = self.responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def install_telegram_stub(monkeypatch, responses: list | None = None) -> TelegramStub:
    """Instala el stub de Telegram para un test y devuelve el espía de llamadas."""
    stub = TelegramStub(responses)
    monkeypatch.setenv("NOTIFY_PROVIDER", "telegram")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123456:stub-token-never-sent")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "-100123456")
    monkeypatch.setattr(notifications.requests, "post", stub.post)
    return stub
