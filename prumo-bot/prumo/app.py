"""Servidor do webhook. Rode com:  uvicorn prumo.app:app --host 0.0.0.0 --port 8000"""
from __future__ import annotations

import json
import os
import logging
import threading
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse

from .api_app import criar_router
from .bot import Bot
from .config import Config
import hmac

from .whatsapp import assinatura_valida, ler_webhook, ler_webhook_waha

log = logging.getLogger(__name__)


class FilaPorPessoa:
    """Cada pessoa tem sua fila: as mensagens dela são tratadas em ordem, uma de cada vez.

    Pessoas diferentes são atendidas em paralelo. Sem isso, duas mensagens rápidas da
    mesma pessoa podiam ser tratadas fora de ordem, ou um toque duplo no botão "Fiz"
    podia somar os pontos errado.
    """

    def __init__(self, executor, funcao):
        self._executor, self._funcao = executor, funcao
        self._trava = threading.Lock()
        self._filas: dict[str, deque] = {}

    def adicionar(self, entrada) -> None:
        with self._trava:
            fila = self._filas.get(entrada.telefone)
            if fila is not None:  # já tem alguém cuidando dessa pessoa: entra no fim da fila
                fila.append(entrada)
                return
            self._filas[entrada.telefone] = deque([entrada])
        self._executor.submit(self._drenar, entrada.telefone)

    def _drenar(self, telefone: str) -> None:
        while True:
            with self._trava:
                fila = self._filas[telefone]
                if not fila:
                    del self._filas[telefone]
                    return
                entrada = fila.popleft()
            try:
                self._funcao(entrada)
            except Exception:
                log.exception("Erro ao processar mensagem")


def criar_app(bot: Bot, cfg: Config, agendar: bool = True, executor=None) -> FastAPI:
    # Transcrever e planejar leva alguns segundos. A Meta quer resposta rápida, então
    # o webhook responde 200 na hora e o trabalho roda em threads (16 pessoas em paralelo;
    # a maior parte do tempo é espera pela IA).
    fila = FilaPorPessoa(executor or ThreadPoolExecutor(max_workers=16), bot.receber)

    @asynccontextmanager
    async def ciclo(_app):
        agendador = None
        if agendar:
            agendador = BackgroundScheduler(timezone=cfg.fuso)
            agendador.add_job(bot.tick, "cron", second=5, max_instances=1, coalesce=True)
            agendador.start()
        yield
        if agendador:
            agendador.shutdown(wait=False)

    app = FastAPI(title=f"{cfg.bot_nome} bot", lifespan=ciclo)
    # O app usa token no cabeçalho (sem cookies), então liberar outras origens é seguro;
    # serve para a versão web do app e para testes no navegador.
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    app.include_router(criar_router(bot))

    @app.get("/saude")
    def saude():
        return {"ok": True}

    @app.get("/webhook")
    def verificar(request: Request):
        q = request.query_params
        if q.get("hub.mode") == "subscribe" and cfg.wa_verify_token and q.get("hub.verify_token") == cfg.wa_verify_token:
            return PlainTextResponse(q.get("hub.challenge", ""))
        raise HTTPException(status_code=403)

    @app.post("/webhook")
    async def receber(request: Request):
        corpo = await request.body()
        if not assinatura_valida(corpo, request.headers.get("x-hub-signature-256"), cfg.wa_app_secret):
            raise HTTPException(status_code=401)
        try:
            payload = json.loads(corpo)
        except ValueError:
            raise HTTPException(status_code=400)
        for entrada in ler_webhook(payload):
            fila.adicionar(entrada)
        return {"ok": True}

    @app.post("/waha/webhook")
    async def receber_waha(request: Request):
        # O WAHA manda o segredo num cabeçalho que nós mesmos configuramos na sessão.
        recebido = request.headers.get("x-prumo-segredo", "")
        if not cfg.waha_segredo or not hmac.compare_digest(recebido, cfg.waha_segredo):
            raise HTTPException(status_code=401)
        try:
            payload = await request.json()
        except ValueError:
            raise HTTPException(status_code=400)
        for entrada in ler_webhook_waha(payload, cfg.waha_sessao):
            fila.adicionar(entrada)
        return {"ok": True}

    if cfg.web_dir and os.path.isfile(os.path.join(cfg.web_dir, "index.html")):
        servir_app_web(app, cfg.web_dir)

    return app


def servir_app_web(app: FastAPI, pasta: str) -> None:
    """Entrega a versão web do app no mesmo endereço do bot. Fica por último: as rotas acima têm prioridade."""
    raiz = os.path.realpath(pasta)

    @app.get("/{caminho:path}", include_in_schema=False)
    def arquivo(caminho: str):
        alvo = os.path.realpath(os.path.join(raiz, caminho))
        if alvo.startswith(raiz + os.sep) and os.path.isfile(alvo):
            return FileResponse(alvo)
        if caminho.startswith(("app/v1", "waha", "webhook")):
            raise HTTPException(status_code=404)
        return FileResponse(os.path.join(raiz, "index.html"))  # rotas do app (/hoje, /entrar...)


def _app_de_producao() -> FastAPI:
    from .db import Banco
    from .planejador import PlanejadorClaude, PlanejadorGptOss
    from .transcricao import Transcritor
    from .whatsapp import PushExpo, WhatsAppCloud, WhatsAppWaha

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = Config()
    if cfg.provedor == "waha":
        obrigatorias = [("WAHA_URL", cfg.waha_url), ("WAHA_WEBHOOK_SEGREDO", cfg.waha_segredo),
                        ("WAHA_API_KEY ou WAHA_USUARIO/WAHA_SENHA", cfg.waha_api_key or cfg.waha_senha)]
        wa = WhatsAppWaha(cfg.waha_url, cfg.waha_sessao, cfg.waha_api_key, cfg.waha_usuario, cfg.waha_senha)
    else:
        obrigatorias = [("WHATSAPP_TOKEN", cfg.wa_token), ("WHATSAPP_PHONE_NUMBER_ID", cfg.wa_phone_id),
                        ("WHATSAPP_VERIFY_TOKEN", cfg.wa_verify_token), ("WHATSAPP_APP_SECRET", cfg.wa_app_secret)]
        wa = WhatsAppCloud(cfg.wa_token, cfg.wa_phone_id, cfg.graph_version, cfg.template_idioma)
    if cfg.ia_provedor == "claude":
        obrigatorias.append(("ANTHROPIC_API_KEY", os.environ.get("ANTHROPIC_API_KEY", "")))
        planejador = PlanejadorClaude(cfg.claude_model)
    else:
        obrigatorias.append(("IA_URL", cfg.ia_url))  # IA_CHAVE pode ficar vazia num Ollama local
        planejador = PlanejadorGptOss(cfg.ia_url, cfg.ia_chave, cfg.ia_modelo)
    faltando = [n for n, v in obrigatorias if not v]
    if faltando:
        raise SystemExit(f"Faltam variáveis de ambiente: {', '.join(faltando)} (veja .env.example)")
    bot = Bot(cfg, Banco(cfg.db_path), wa, planejador, Transcritor(cfg.whisper_model),
              push=PushExpo())
    return criar_app(bot, cfg)


def __getattr__(nome):  # cria o app só quando o uvicorn pedir `prumo.app:app`
    if nome == "app":
        globals()["app"] = _app_de_producao()
        return globals()["app"]
    raise AttributeError(nome)
