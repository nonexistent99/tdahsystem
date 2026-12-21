import json
from concurrent.futures import Executor

import httpx
import pytest
from fastapi.testclient import TestClient

from prumo.app import criar_app
from prumo.whatsapp import WhatsAppWaha, ler_webhook_waha

CHAT = "5511999990000@c.us"


def evento(**msg):
    base = {"id": "false_5511999990000@c.us_ABC", "from": CHAT, "fromMe": False, "body": "", "hasMedia": False}
    return {"event": "message", "session": "prumo", "payload": {**base, **msg}}


def test_ler_texto_audio_e_ignorados():
    assert ler_webhook_waha(evento(body="oi"), "prumo")[0].texto == "oi"
    a = ler_webhook_waha(evento(hasMedia=True, media={"url": "https://w/api/files/prumo/a.oga",
                                                      "mimetype": "audio/ogg; codecs=opus"}), "prumo")[0]
    assert a.audio_id.endswith("/api/files/prumo/a.oga")
    assert ler_webhook_waha(evento(body="oi", fromMe=True), "prumo") == []
    assert ler_webhook_waha(evento(body="oi", **{"from": "123@g.us"}), "prumo") == []
    assert ler_webhook_waha(evento(body="oi"), "outra_sessao") == []       # nunca mistura sessões
    lid = ler_webhook_waha(evento(body="oi", **{"from": "111669753683998@lid"}), "prumo")[0]
    assert lid.telefone == "111669753683998@lid"                            # responde no mesmo chat


class Imediato(Executor):
    def submit(self, fn, *args, **kwargs):
        fn(*args, **kwargs)


def test_webhook_exige_segredo(ctx):
    ctx.cfg.waha_segredo = "s3gr3do"
    ctx.cfg.waha_sessao = "prumo"
    cliente = TestClient(criar_app(ctx.bot, ctx.cfg, agendar=False, executor=Imediato()))
    assert cliente.post("/waha/webhook", json=evento(body="oi")).status_code == 401
    assert cliente.post("/waha/webhook", json=evento(body="oi"), headers={"x-prumo-segredo": "errado"}).status_code == 401
    r = cliente.post("/waha/webhook", json=evento(body="oi"), headers={"x-prumo-segredo": "s3gr3do"})
    assert r.status_code == 200 and ctx.wa.enviadas


def test_opcoes_numeradas(ctx):
    """Sem botões nativos: o cadastro e os lembretes funcionam respondendo 1, 2, 3."""
    ctx.wa.botoes_nativos = False
    ctx.wa.janela_24h = False
    r = ctx.enviar("oi")
    assert r[0]["tipo"] == "texto" and "*1* - Aceito" in r[0]["texto"]
    ctx.enviar("1")
    ctx.enviar("Bia")
    r = ctx.enviar("3")  # Não, obrigado
    assert "primeiro *despejo*" in r[0]["texto"]
    ctx.enviar("muita coisa")
    ctx.relogio.agora = ctx.relogio.agora.replace(hour=10)
    ctx.bot.tick()
    lembrete = ctx.wa.enviadas[-1]
    assert "*1* - Fiz" in lembrete["texto"] and "*3* - Adiar 1h" in lembrete["texto"]
    assert "+20 pontos" in ctx.enviar("1")[0]["texto"]
    # "1" de novo, sem opções pendentes, não marca nada por engano
    assert ctx.db.usuario(ctx.wa.enviadas[0]["para"])["pontos"] == 20


def test_sem_janela_nunca_usa_modelo(ctx):
    ctx.wa.janela_24h = False
    ctx.enviar("oi"); ctx.enviar(botao="lgpd:sim"); ctx.enviar("Bia"); ctx.enviar(botao="fe:nenhuma")
    ctx.enviar("muita coisa")
    from datetime import timedelta
    ctx.relogio.agora = (ctx.relogio.agora + timedelta(days=3)).replace(hour=7, minute=31)
    ctx.bot.tick()
    assert all(m["tipo"] != "modelo" for m in ctx.wa.enviadas)


def test_cliente_waha_envia_e_protege_midia(monkeypatch):
    pedidos = []

    def h(req):
        pedidos.append(req)
        return httpx.Response(200, content=b"audio" if "/api/files/" in req.url.path else b"{}")

    wa = WhatsAppWaha("https://waha.exemplo", "prumo", usuario="admin", senha="x")
    wa.INTERVALO = 0
    wa._http = httpx.Client(transport=httpx.MockTransport(h), auth=("admin", "x"))
    wa.enviar_texto(CHAT, "olá")
    corpo = json.loads(pedidos[0].content)
    assert pedidos[0].url.path == "/api/sendText" and corpo == {"session": "prumo", "chatId": CHAT, "text": "olá"}
    assert pedidos[0].headers["authorization"].startswith("Basic ")
    # baixa só de /api/files no próprio WAHA, mesmo que o webhook aponte para outro lugar
    assert wa.baixar_midia("http://localhost:3000/api/files/prumo/a.oga") == b"audio"
    assert str(pedidos[-1].url) == "https://waha.exemplo/api/files/prumo/a.oga"
    with pytest.raises(ValueError):
        wa.baixar_midia("https://site-malicioso.com/qualquer")
