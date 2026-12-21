"""API usada pelo app (iPhone/Android). Mesmo banco e mesmas regras do bot do WhatsApp.

Login: a pessoa digita o número, recebe um código de 6 dígitos no WhatsApp e entra.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from pydantic import BaseModel

from . import gamificacao as g
from . import textos as T
from .bot import Bot

VALIDADE_CODIGO = timedelta(minutes=10)
MAX_TENTATIVAS = 5
MAX_CODIGOS_POR_HORA = 5
INTERVALO_REENVIO = timedelta(seconds=60)
MAX_AUDIO = 15 * 1024 * 1024  # 15 MB (uns 15 minutos de voz)


class PedidoCodigo(BaseModel):
    telefone: str


class PedidoEntrar(BaseModel):
    telefone: str
    codigo: str
    aceito_termos: bool = False


class PedidoPerfil(BaseModel):
    nome: str | None = None
    fe: str | None = None      # evangelica | catolica | nenhuma
    canal: str | None = None   # whatsapp | app | ambos


class PedidoDespejo(BaseModel):
    texto: str


class PedidoPush(BaseModel):
    token: str


def _hash(valor: str) -> str:
    return hashlib.sha256(valor.encode()).hexdigest()


def normalizar_numero(telefone: str) -> str:
    """Aceita (11) 99999-0000, 11999990000 ou +55 11 99999-0000. Devolve 5511999990000."""
    d = re.sub(r"\D", "", telefone)
    if len(d) in (10, 11):
        d = "55" + d
    if not (12 <= len(d) <= 15):
        raise HTTPException(400, "Número inválido. Use DDD + número.")
    return d


def criar_router(bot: Bot) -> APIRouter:
    db = bot.db
    r = APIRouter(prefix="/app/v1")

    def usuario_logado(authorization: str = Header(default="")):
        token = authorization.removeprefix("Bearer ").strip()
        s = db.sessao(_hash(token)) if token else None
        if not s:
            raise HTTPException(401, "Entre de novo.")
        u = db.usuario(s["telefone"])
        if not u:
            raise HTTPException(401, "Entre de novo.")
        return u

    def perfil(tel: str) -> dict:
        u = db.usuario(tel)
        ini, fim = g.faixa(u["pontos"])
        return {"nome": u["nome"], "fe": u["fe"], "canal": u["canal"], "cadastro_completo": u["etapa"] == "ativo",
                "pontos": u["pontos"], "nivel": g.nivel(u["pontos"]), "nivel_inicio": ini, "nivel_fim": fim,
                "sequencia": u["sequencia"], "melhor_sequencia": u["melhor_sequencia"], "estrelas": u["estrelas"]}

    def tarefa_json(t) -> dict:
        return {k: t[k] for k in ("id", "titulo", "area", "minutos", "horario", "primeiro_passo",
                                  "pontos", "status", "grupo")}

    def plano(tel: str) -> dict:
        hoje = bot.agora().date()
        abertas = lambda grupo: [tarefa_json(t) for t in db.tarefas(tel, grupo=grupo) if t["status"] != "feita"]
        return {"dia": hoje.isoformat(), "dia_semana": T.DIAS[hoje.weekday()],
                "hoje": [tarefa_json(t) for t in db.tarefas(tel, dia=hoje.isoformat(), grupo="hoje")],
                "semana": abertas("semana"), "depois": abertas("depois")}

    # ------------------------------------------------------------- login
    @r.post("/codigo")
    def pedir_codigo(p: PedidoCodigo):
        numero = normalizar_numero(p.telefone)
        try:
            chat = bot.wa.id_do_numero(numero)
        except Exception:
            raise HTTPException(503, "Não consegui falar com o WhatsApp agora. Tenta daqui a pouco.")
        if not chat:
            raise HTTPException(404, "Esse número não tem WhatsApp.")
        agora = bot.agora()
        atual = db.codigo(chat)
        enviados, inicio = 0, agora
        if atual:
            if agora - datetime.fromisoformat(atual["ultimo_envio"]) < INTERVALO_REENVIO:
                raise HTTPException(429, "Espera um minuto para pedir outro código.")
            if agora - datetime.fromisoformat(atual["hora_inicio"]) < timedelta(hours=1):
                enviados, inicio = atual["enviados_hora"], datetime.fromisoformat(atual["hora_inicio"])
            if enviados >= MAX_CODIGOS_POR_HORA:
                raise HTTPException(429, "Muitos códigos pedidos. Tenta de novo mais tarde.")
        codigo = f"{secrets.randbelow(10**6):06d}"
        db.salvar_codigo(chat, hash=_hash(chat + codigo), expira_em=(agora + VALIDADE_CODIGO).isoformat(),
                         tentativas=0, enviados_hora=enviados + 1, hora_inicio=inicio.isoformat(),
                         ultimo_envio=agora.isoformat())
        bot.wa.enviar_texto(chat, T.CODIGO_APP.format(codigo=codigo, bot=bot.cfg.bot_nome))
        return {"ok": True}

    @r.post("/entrar")
    def entrar(p: PedidoEntrar):
        numero = normalizar_numero(p.telefone)
        chat = bot.wa.id_do_numero(numero)
        c = db.codigo(chat) if chat else None
        agora = bot.agora()
        if not c or agora > datetime.fromisoformat(c["expira_em"]) or c["tentativas"] >= MAX_TENTATIVAS:
            raise HTTPException(400, "Código vencido. Pede um novo.")
        if not hmac.compare_digest(c["hash"], _hash(chat + p.codigo.strip())):
            db.salvar_codigo(chat, tentativas=c["tentativas"] + 1)
            raise HTTPException(400, "Código errado.")
        with bot.trava(chat):
            u = db.usuario(chat)
            if not u or not u["consentiu_em"]:
                if not p.aceito_termos:
                    raise HTTPException(400, "Precisa aceitar os termos.")
                if not u:
                    u = db.criar_usuario(chat, agora.isoformat())
                    # quem chegou pelo app recebe os lembretes no app (não manda WhatsApp sem a pessoa pedir)
                    db.atualizar_usuario(chat, canal="app")
                db.atualizar_usuario(chat, consentiu_em=agora.isoformat(),
                                     etapa="nome" if not u["nome"] else ("fe" if not u["fe"] else "ativo"))
            db.apagar_codigo(chat)
            token = secrets.token_urlsafe(32)
            db.criar_sessao(_hash(token), chat, agora.isoformat())
        return {"token": token, "perfil": perfil(chat)}

    @r.post("/sair")
    def sair(authorization: str = Header(default=""), u=Depends(usuario_logado)):
        db.apagar_sessao(_hash(authorization.removeprefix("Bearer ").strip()))
        return {"ok": True}

    # ------------------------------------------------------------ perfil
    @r.get("/eu")
    def eu(u=Depends(usuario_logado)):
        return perfil(u["telefone"])

    @r.put("/eu")
    def atualizar_eu(p: PedidoPerfil, u=Depends(usuario_logado)):
        campos = {}
        if p.nome is not None:
            nome = " ".join(x.capitalize() for x in p.nome.split()[:3])[:40]
            if not nome:
                raise HTTPException(400, "Nome vazio.")
            campos["nome"] = nome
        if p.fe is not None:
            if p.fe not in ("evangelica", "catolica", "nenhuma"):
                raise HTTPException(400, "Fé inválida.")
            campos["fe"] = p.fe
        if p.canal is not None:
            if p.canal not in ("whatsapp", "app", "ambos"):
                raise HTTPException(400, "Canal inválido.")
            campos["canal"] = p.canal
        with bot.trava(u["telefone"]):
            db.atualizar_usuario(u["telefone"], **campos)
            novo = db.usuario(u["telefone"])
            if novo["etapa"] != "ativo" and novo["nome"] and novo["fe"]:
                db.atualizar_usuario(u["telefone"], etapa="ativo")
        return perfil(u["telefone"])

    @r.delete("/eu")
    def apagar_conta(u=Depends(usuario_logado)):
        with bot.trava(u["telefone"]):
            db.apagar_usuario(u["telefone"])
        return {"ok": True}

    @r.post("/push")
    def salvar_push(p: PedidoPush, u=Depends(usuario_logado)):
        if not p.token.startswith(("ExponentPushToken[", "ExpoPushToken[")):
            raise HTTPException(400, "Token inválido.")
        db.atualizar_usuario(u["telefone"], push_token=p.token)
        return {"ok": True}

    # ------------------------------------------------------------- plano
    @r.get("/plano")
    def ver_plano(u=Depends(usuario_logado)):
        return plano(u["telefone"])

    def _despejar(u, texto: str) -> dict:
        if u["etapa"] != "ativo":
            raise HTTPException(400, "Termine o cadastro primeiro.")
        tel = u["telefone"]
        with bot.trava(tel):
            situacao, p = bot.montar_plano(tel, texto)
        if situacao == "crise":
            return {"situacao": "crise", "mensagem": T.CRISE}
        if situacao == "erro":
            raise HTTPException(503, T.ERRO_PLANO)
        return {"situacao": "ok", "acolhimento": p.acolhimento, "fechamento": p.fechamento,
                "plano": plano(tel), "perfil": perfil(tel)}

    @r.post("/despejo")
    def despejo_texto(p: PedidoDespejo, u=Depends(usuario_logado)):
        if len(p.texto.strip()) < 3:
            raise HTTPException(400, "Conta um pouco mais.")
        return _despejar(u, p.texto[:8000])

    @r.post("/despejo/audio")
    def despejo_audio(audio: UploadFile = File(...), u=Depends(usuario_logado)):
        dados = audio.file.read(MAX_AUDIO + 1)
        if len(dados) > MAX_AUDIO:
            raise HTTPException(413, "Áudio grande demais.")
        try:
            texto = bot.transcritor.transcrever(dados)
        except Exception:
            raise HTTPException(400, T.ERRO_AUDIO)
        if len(texto) < 3:
            raise HTTPException(400, T.ERRO_AUDIO)
        return {"transcricao": texto, **_despejar(u, texto)}

    # ----------------------------------------------------------- tarefas
    def _tarefa_minha(tarefa_id: int, u):
        t = db.tarefa(tarefa_id)
        if not t or t["telefone"] != u["telefone"]:
            raise HTTPException(404, T.TAREFA_SUMIU)
        return t

    @r.post("/tarefas/{tarefa_id}/fiz")
    def fiz(tarefa_id: int, u=Depends(usuario_logado)):
        with bot.trava(u["telefone"]):
            res = bot.concluir(u["telefone"], _tarefa_minha(tarefa_id, u))
        return {**{k: res[k] for k in ("ja_feita", "ganhou", "estrela", "subiu_nivel")},
                "perfil": perfil(u["telefone"]), "plano": plano(u["telefone"])}

    @r.post("/tarefas/{tarefa_id}/comecei")
    def comecei(tarefa_id: int, u=Depends(usuario_logado)):
        with bot.trava(u["telefone"]):
            ganhou = bot.comecar(u["telefone"], _tarefa_minha(tarefa_id, u))
        return {"ganhou": ganhou, "perfil": perfil(u["telefone"]), "plano": plano(u["telefone"])}

    @r.post("/tarefas/{tarefa_id}/adiar")
    def adiar(tarefa_id: int, u=Depends(usuario_logado)):
        with bot.trava(u["telefone"]):
            hora = bot.adiar(u["telefone"], _tarefa_minha(tarefa_id, u))
        return {"nova_hora": hora, "foi_para_semana": hora is None, "plano": plano(u["telefone"])}

    return r
