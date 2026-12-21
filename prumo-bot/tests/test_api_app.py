import re
from concurrent.futures import Executor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from prumo.app import criar_app


class Imediato(Executor):
    def submit(self, fn, *args, **kwargs):
        fn(*args, **kwargs)


class PushFalso:
    def __init__(self):
        self.enviados = []

    def enviar(self, token, titulo, corpo, dados):
        self.enviados.append((token, titulo, corpo, dados))


TEL = "5511999990000"  # o mesmo número que o conftest usa no WhatsApp


@pytest.fixture
def api(ctx):
    ctx.bot.push = PushFalso()
    c = TestClient(criar_app(ctx.bot, ctx.cfg, agendar=False, executor=Imediato()))
    c.ctx = ctx
    return c


def codigo_enviado(ctx):
    m = [x for x in ctx.wa.enviadas if "código" in x.get("texto", "")][-1]
    return re.search(r"\*(\d{6})\*", m["texto"]).group(1)


def entrar(api, aceitar=True, numero="(11) 99999-0000"):
    assert api.post("/app/v1/codigo", json={"telefone": numero}).status_code == 200
    r = api.post("/app/v1/entrar", json={"telefone": numero, "codigo": codigo_enviado(api.ctx),
                                         "aceito_termos": aceitar})
    return r


def test_cadastro_pelo_app(api):
    r = entrar(api)
    assert r.status_code == 200
    token = r.json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    assert r.json()["perfil"]["cadastro_completo"] is False
    p = api.put("/app/v1/eu", json={"nome": "ana clara", "fe": "nenhuma"}, headers=h).json()
    assert p["nome"] == "Ana Clara" and p["cadastro_completo"] and p["canal"] == "app"
    r = api.post("/app/v1/despejo", json={"texto": "pagar a luz e arrumar a cama"}, headers=h).json()
    assert r["situacao"] == "ok" and len(r["plano"]["hoje"]) == 3
    t = r["plano"]["hoje"][0]["id"]
    assert api.post(f"/app/v1/tarefas/{t}/comecei", headers=h).json()["ganhou"] == 5
    assert api.post(f"/app/v1/tarefas/{t}/fiz", headers=h).json()["ganhou"] == 20
    assert api.post(f"/app/v1/tarefas/{t}/fiz", headers=h).json()["ja_feita"] is True
    assert api.get("/app/v1/eu", headers=h).json()["pontos"] == 25


def test_precisa_aceitar_termos(api):
    r = entrar(api, aceitar=False)
    assert r.status_code == 400 and "termos" in r.json()["detail"]


def test_codigo_errado_e_limites(api):
    api.post("/app/v1/codigo", json={"telefone": "11999990000"})
    for _ in range(5):
        assert api.post("/app/v1/entrar", json={"telefone": "11999990000", "codigo": "000000",
                                                "aceito_termos": True}).status_code == 400
    # depois de 5 erros, nem o código certo serve
    certo = codigo_enviado(api.ctx)
    r = api.post("/app/v1/entrar", json={"telefone": "11999990000", "codigo": certo, "aceito_termos": True})
    assert r.status_code == 400 and "vencido" in r.json()["detail"]
    assert api.post("/app/v1/codigo", json={"telefone": "11999990000"}).status_code == 429  # 1 por minuto


def test_codigo_vence(api):
    api.post("/app/v1/codigo", json={"telefone": "11999990000"})
    api.ctx.relogio.agora += timedelta(minutes=11)
    r = api.post("/app/v1/entrar", json={"telefone": "11999990000", "codigo": codigo_enviado(api.ctx),
                                         "aceito_termos": True})
    assert r.status_code == 400


def test_sem_token(api):
    assert api.get("/app/v1/eu").status_code == 401
    assert api.get("/app/v1/plano", headers={"Authorization": "Bearer inventado"}).status_code == 401


def test_whatsapp_e_app_juntos(api, ativo):
    """Quem já usa pelo WhatsApp entra no app e vê o mesmo plano e os mesmos pontos."""
    ativo.enviar("muita coisa pra hoje")
    r = entrar(api)
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    assert r.json()["perfil"]["nome"] == "João Pedro" and r.json()["perfil"]["canal"] == "whatsapp"
    plano = api.get("/app/v1/plano", headers=h).json()
    assert [t["titulo"] for t in plano["hoje"]][0] == "Pedir desculpa pra mãe"
    t = plano["hoje"][0]["id"]
    api.post(f"/app/v1/tarefas/{t}/fiz", headers=h)
    # no WhatsApp a tarefa já aparece feita
    assert "~10:00 · Pedir desculpa pra mãe~" in ativo.enviar("hoje")[0]["texto"]


def test_lembrete_por_push(api, ativo):
    ativo.enviar("muita coisa")
    h = {"Authorization": f"Bearer {entrar(api).json()['token']}"}
    assert api.post("/app/v1/push", json={"token": "ExponentPushToken[abc]"}, headers=h).status_code == 200
    api.put("/app/v1/eu", json={"canal": "app"}, headers=h)
    n = len(ativo.wa.enviadas)
    ativo.relogio.agora = ativo.relogio.agora.replace(hour=10)
    ativo.bot.tick()
    assert api.ctx.bot.push.enviados[-1][1] == "Hora de: Pedir desculpa pra mãe"
    assert len(ativo.wa.enviadas) == n  # canal só app: não mandou WhatsApp


def test_tarefa_de_outra_pessoa(api, ativo):
    ativo.enviar("muita coisa")
    t = ativo.db.tarefas(TEL, grupo="hoje")[0]["id"]
    ativo.db.criar_usuario("5521888880000", "2026-12-22T09:00:00-03:00")
    api.post("/app/v1/codigo", json={"telefone": "21888880000"})
    r = api.post("/app/v1/entrar", json={"telefone": "21888880000", "codigo": codigo_enviado(api.ctx),
                                         "aceito_termos": True})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    assert api.post(f"/app/v1/tarefas/{t}/fiz", headers=h).status_code == 404


def test_apagar_conta(api):
    h = {"Authorization": f"Bearer {entrar(api).json()['token']}"}
    assert api.delete("/app/v1/eu", headers=h).status_code == 200
    assert api.get("/app/v1/eu", headers=h).status_code == 401
