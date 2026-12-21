import hashlib
import hmac
import json
from concurrent.futures import Executor

from fastapi.testclient import TestClient

from prumo.app import criar_app
from prumo.whatsapp import ler_webhook

from conftest import TEL


class Imediato(Executor):
    def submit(self, fn, *args, **kwargs):
        fn(*args, **kwargs)


def payload(msg):
    return {"entry": [{"changes": [{"value": {
        "contacts": [{"wa_id": TEL, "profile": {"name": "Ana"}}],
        "messages": [{"from": TEL, "id": "wamid.1", "timestamp": "1", **msg}],
    }}]}]}


def assinar(corpo: bytes, segredo="segredo"):
    return "sha256=" + hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()


def test_ler_tipos():
    assert ler_webhook(payload({"type": "text", "text": {"body": "oi"}}))[0].texto == "oi"
    assert ler_webhook(payload({"type": "audio", "audio": {"id": "A1"}}))[0].audio_id == "A1"
    e = ler_webhook(payload({"type": "interactive", "interactive": {"type": "button_reply",
                                                                   "button_reply": {"id": "fiz:3", "title": "Fiz"}}}))[0]
    assert e.botao_id == "fiz:3" and e.nome_perfil == "Ana"
    assert ler_webhook(payload({"type": "button", "button": {"payload": "adiar:2", "text": "Adiar 1h"}}))[0].botao_id == "adiar:2"
    assert ler_webhook({"entry": [{"changes": [{"value": {"statuses": [{"id": "x"}]}}]}]}) == []


def test_verificacao(ctx):
    cliente = TestClient(criar_app(ctx.bot, ctx.cfg, agendar=False, executor=Imediato()))
    r = cliente.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "verifica", "hub.challenge": "123"})
    assert r.status_code == 200 and r.text == "123"
    assert cliente.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "errado"}).status_code == 403


def test_post_assinado(ctx):
    cliente = TestClient(criar_app(ctx.bot, ctx.cfg, agendar=False, executor=Imediato()))
    corpo = json.dumps(payload({"type": "text", "text": {"body": "oi"}})).encode()
    assert cliente.post("/webhook", content=corpo, headers={"x-hub-signature-256": "sha256=errada"}).status_code == 401
    r = cliente.post("/webhook", content=corpo, headers={"x-hub-signature-256": assinar(corpo),
                                                          "content-type": "application/json"})
    assert r.status_code == 200
    assert ctx.wa.enviadas[0]["tipo"] == "botoes"  # boas-vindas com consentimento
