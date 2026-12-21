"""Teste de carga: muitas pessoas usando ao mesmo tempo, pelo webhook de verdade.

Confere que ninguém recebe mensagem de outra pessoa, que os pontos batem e que
nada se perde quando a mesma pessoa aperta vários botões de uma vez.
"""
import hashlib
import hmac
import json
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from prumo.app import criar_app
from prumo.bot import Bot
from prumo.config import Config
from prumo.db import Banco
from prumo.planejador import Plano, Tarefa
from prumo.whatsapp import WhatsAppFalso

PESSOAS = 200


class PlanejadorLento:
    """Imita o Claude: demora um pouco e põe o código da pessoa no título das tarefas."""

    def planejar(self, despejo, contexto):
        time.sleep(random.uniform(0.05, 0.25))
        codigo = despejo.split()[-1]
        t = lambda i, h: Tarefa(titulo=f"Tarefa {i} de {codigo}", area="casa", minutos=10, horario=h,
                                primeiro_passo=f"passo {codigo}", pontos=10)
        return Plano(crise=False, acolhimento=f"Oi {codigo}", prioridades=[t(1, "10:00"), t(2, "11:00"), t(3, "12:00")],
                     semana=[], depois=[], fechamento="Bora.")


class WhatsAppSeguro(WhatsAppFalso):
    """Mesmo falso, mas com trava: vários threads mandam ao mesmo tempo."""

    def __init__(self):
        super().__init__()
        self._trava = threading.Lock()

    def _guardar(self, item):
        with self._trava:
            self.enviadas.append(item)


def montar(tmp_path):
    cfg = Config()
    cfg.wa_app_secret = "segredo"
    agora = {"t": datetime(2026, 12, 22, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))}
    wa = WhatsAppSeguro()
    bot = Bot(cfg, Banco(str(tmp_path / "carga.db")), wa, PlanejadorLento(), relogio=lambda: agora["t"])
    fila = ThreadPoolExecutor(max_workers=16)
    cliente = TestClient(criar_app(bot, cfg, agendar=False, executor=fila))
    contador = iter(range(10**9))
    trava_id = threading.Lock()

    def postar(tel, msg):
        with trava_id:
            mid = f"wamid.{next(contador)}"
        payload = {"entry": [{"changes": [{"value": {"messages": [{"from": tel, "id": mid, **msg}]}}]}]}
        corpo = json.dumps(payload).encode()
        assin = "sha256=" + hmac.new(b"segredo", corpo, hashlib.sha256).hexdigest()
        r = cliente.post("/webhook", content=corpo, headers={"x-hub-signature-256": assin})
        assert r.status_code == 200

    return bot, wa, fila, postar, agora


def texto(t):
    return {"type": "text", "text": {"body": t}}


def botao(b):
    return {"type": "interactive", "interactive": {"type": "button_reply", "button_reply": {"id": b, "title": "x"}}}


def esperar(fila):
    fila.shutdown(wait=True)


def test_muitas_pessoas_ao_mesmo_tempo(tmp_path):
    bot, wa, fila, postar, agora = montar(tmp_path)
    telefones = [f"55119{n:08d}" for n in range(PESSOAS)]
    codigo = {tel: f"COD{n:04d}X" for n, tel in enumerate(telefones)}

    def jornada(tel):
        # Cada pessoa manda as mensagens em sequência, como no celular, mas todas ao mesmo tempo.
        for msg in [texto("oi"), botao("lgpd:sim"), texto(f"Pessoa {codigo[tel]}"), botao("fe:nenhuma"),
                    texto(f"tenho muita coisa pra fazer hoje {codigo[tel]}")]:
            postar(tel, msg)
            time.sleep(random.uniform(0, 0.02))

    inicio = time.time()
    with ThreadPoolExecutor(max_workers=50) as clientes:
        wait([clientes.submit(jornada, t) for t in telefones])
    # Espera a fila do bot terminar
    for _ in range(600):
        if sum(1 for m in list(wa.enviadas) if m["texto"].startswith("Oi COD")) >= PESSOAS:
            break
        time.sleep(0.05)
    duracao = time.time() - inicio

    # Ninguém recebeu nada com o código de outra pessoa
    for m in wa.enviadas:
        meu = codigo[m["para"]]
        outros = {c for c in codigo.values() if c != meu}
        achados = [c for c in outros if c.lower() in m["texto"].lower()]
        assert not achados, f"{m['para']} recebeu dados de outra pessoa: {achados}"

    for tel in telefones:
        u = bot.db.usuario(tel)
        assert u["etapa"] == "ativo", f"{tel} parou na etapa {u['etapa']}"
        hoje = bot.db.tarefas(tel, grupo="hoje")
        assert len(hoje) == 3 and all(codigo[tel] in t["titulo"] for t in hoje)
    print(f"\n{PESSOAS} pessoas, {len(wa.enviadas)} mensagens enviadas em {duracao:.1f}s")

    # Agora todo mundo aperta "Fiz" nas 3 tarefas AO MESMO TEMPO (toque duplo incluso).
    def apertar_tudo(tel):
        ids = [t["id"] for t in bot.db.tarefas(tel, grupo="hoje")]
        with ThreadPoolExecutor(max_workers=6) as dedos:
            wait([dedos.submit(postar, tel, botao(f"fiz:{i}")) for i in ids + ids])

    with ThreadPoolExecutor(max_workers=50) as clientes:
        wait([clientes.submit(apertar_tudo, t) for t in telefones])
    esperar(fila)

    erros = []
    for tel in telefones:
        u = bot.db.usuario(tel)
        # 3 tarefas x 10 pontos + 20 da estrela, cada uma contada uma vez só
        if u["pontos"] != 50 or u["estrelas"] != 1:
            erros.append((tel, u["pontos"], u["estrelas"]))
    assert not erros, f"{len(erros)} pessoas com pontos errados, ex.: {erros[:5]}"
