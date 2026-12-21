"""Cliente da WhatsApp Cloud API (Meta) e leitura dos webhooks."""
from __future__ import annotations

import hashlib
import hmac
import logging
from dataclasses import dataclass, field
from typing import Protocol

import httpx

log = logging.getLogger(__name__)


@dataclass
class Botao:
    id: str
    titulo: str  # a Meta aceita até 20 caracteres


@dataclass
class Entrada:
    """Uma mensagem recebida, já simplificada."""
    msg_id: str
    telefone: str
    nome_perfil: str = ""
    texto: str = ""
    audio_id: str = ""
    botao_id: str = ""  # id de botão de resposta (interativo ou de modelo)


class WhatsApp(Protocol):
    botoes_nativos: bool   # False: o bot mostra as opções numeradas no texto
    janela_24h: bool       # True: fora de 24h da última mensagem, só modelo aprovado
    def enviar_texto(self, telefone: str, texto: str) -> None: ...
    def enviar_botoes(self, telefone: str, texto: str, botoes: list[Botao]) -> None: ...
    def enviar_modelo(self, telefone: str, nome: str, parametros: list[str],
                      botoes_payload: list[str] | None = None) -> None: ...
    def baixar_midia(self, midia_id: str) -> bytes: ...
    def marcar_lida(self, msg_id: str, telefone: str = "") -> None: ...


class WhatsAppCloud:
    botoes_nativos = True
    janela_24h = True

    def __init__(self, token: str, phone_id: str, versao: str = "v23.0", idioma: str = "pt_BR"):
        self.idioma = idioma
        self._base = f"https://graph.facebook.com/{versao}"
        self._phone_id = phone_id
        self._http = httpx.Client(timeout=30, headers={"Authorization": f"Bearer {token}"})

    def _enviar(self, corpo: dict) -> None:
        corpo = {"messaging_product": "whatsapp", **corpo}
        r = self._http.post(f"{self._base}/{self._phone_id}/messages", json=corpo)
        if r.status_code >= 400:
            log.error("WhatsApp recusou o envio (%s): %s", r.status_code, r.text[:500])
            r.raise_for_status()

    def enviar_texto(self, telefone: str, texto: str) -> None:
        self._enviar({"to": telefone, "type": "text", "text": {"body": texto[:4096]}})

    def enviar_botoes(self, telefone: str, texto: str, botoes: list[Botao]) -> None:
        self._enviar({
            "to": telefone,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": texto[:1024]},
                "action": {"buttons": [
                    {"type": "reply", "reply": {"id": b.id, "title": b.titulo[:20]}} for b in botoes[:3]
                ]},
            },
        })

    def enviar_modelo(self, telefone: str, nome: str, parametros: list[str],
                      botoes_payload: list[str] | None = None) -> None:
        componentes = []
        if parametros:
            componentes.append({"type": "body", "parameters": [{"type": "text", "text": p} for p in parametros]})
        for i, payload in enumerate(botoes_payload or []):
            componentes.append({"type": "button", "sub_type": "quick_reply", "index": str(i),
                                "parameters": [{"type": "payload", "payload": payload}]})
        self._enviar({"to": telefone, "type": "template",
                      "template": {"name": nome, "language": {"code": self.idioma}, "components": componentes}})

    def baixar_midia(self, midia_id: str) -> bytes:
        info = self._http.get(f"{self._base}/{midia_id}")
        info.raise_for_status()
        arquivo = self._http.get(info.json()["url"])
        arquivo.raise_for_status()
        return arquivo.content

    def id_do_numero(self, numero: str) -> str | None:
        return numero  # na API oficial o id do chat é o próprio número (só dígitos)

    def marcar_lida(self, msg_id: str, telefone: str = "") -> None:
        try:
            self._enviar({"status": "read", "message_id": msg_id})
        except httpx.HTTPError:
            pass  # não é grave


def assinatura_valida(corpo: bytes, cabecalho: str | None, app_secret: str) -> bool:
    """Confere o X-Hub-Signature-256 que a Meta manda em todo webhook."""
    if not app_secret or not cabecalho or not cabecalho.startswith("sha256="):
        return False
    esperado = hmac.new(app_secret.encode(), corpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, cabecalho.removeprefix("sha256="))


def ler_webhook(payload: dict) -> list[Entrada]:
    """Extrai as mensagens de um webhook. Ignora status de entrega e tipos não usados."""
    entradas = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            valor = change.get("value", {})
            nomes = {c.get("wa_id"): c.get("profile", {}).get("name", "") for c in valor.get("contacts", [])}
            for m in valor.get("messages", []):
                e = Entrada(msg_id=m.get("id", ""), telefone=m.get("from", ""),
                            nome_perfil=nomes.get(m.get("from"), ""))
                tipo = m.get("type")
                if tipo == "text":
                    e.texto = m.get("text", {}).get("body", "")
                elif tipo == "audio":
                    e.audio_id = m.get("audio", {}).get("id", "")
                elif tipo == "interactive":
                    i = m.get("interactive", {})
                    e.botao_id = (i.get("button_reply") or i.get("list_reply") or {}).get("id", "")
                elif tipo == "button":  # botão de modelo de mensagem
                    e.botao_id = m.get("button", {}).get("payload", "")
                    e.texto = "" if e.botao_id else m.get("button", {}).get("text", "")
                else:
                    e.texto = ""  # figurinha, imagem etc.: o bot responde com a ajuda
                if e.msg_id and e.telefone:
                    entradas.append(e)
    return entradas


class WhatsAppWaha:
    """Servidor WAHA (WhatsApp HTTP API), que conecta pelo WhatsApp Web.

    Sem botões confiáveis e sem janela de 24h. Os envios são espaçados um pouco,
    para o número não parecer robô disparando em massa.
    """
    botoes_nativos = False
    janela_24h = False
    INTERVALO = 0.4  # segundos entre envios

    def __init__(self, url: str, sessao: str, api_key: str = "", usuario: str = "", senha: str = ""):
        import threading

        self._url, self.sessao = url.rstrip("/"), sessao
        headers = {"X-Api-Key": api_key} if api_key else {}
        auth = (usuario, senha) if (usuario and not api_key) else None
        self._http = httpx.Client(timeout=60, headers=headers, auth=auth)
        self._trava = threading.Lock()
        self._ultimo = 0.0
        self._lids: dict[str, str] = {}

    def identificar(self, chat_id: str) -> str:
        """Troca "123@lid" por "5511...@c.us" quando o WAHA souber o número."""
        if not chat_id.endswith("@lid"):
            return chat_id
        if chat_id not in self._lids:
            try:
                r = self._http.get(f"{self._url}/api/{self.sessao}/lids/{chat_id}")
                pn = r.json().get("pn") if r.status_code == 200 else None
            except (httpx.HTTPError, ValueError):
                pn = None
            if not pn:
                return chat_id  # tenta de novo na próxima mensagem
            self._lids[chat_id] = pn
        return self._lids[chat_id]

    def id_do_numero(self, numero: str) -> str | None:
        """Confere se o número tem WhatsApp e devolve o id certo (resolve o 9º dígito)."""
        r = self._http.get(f"{self._url}/api/contacts/check-exists",
                           params={"phone": numero, "session": self.sessao})
        r.raise_for_status()
        d = r.json()
        return d.get("chatId") if d.get("numberExists") else None

    def _post(self, caminho: str, corpo: dict) -> None:
        import time

        with self._trava:
            espera = self.INTERVALO - (time.monotonic() - self._ultimo)
            if espera > 0:
                time.sleep(espera)
            r = self._http.post(f"{self._url}{caminho}", json={"session": self.sessao, **corpo})
            self._ultimo = time.monotonic()
        if r.status_code >= 400:
            log.error("WAHA recusou %s (%s): %s", caminho, r.status_code, r.text[:300])
            r.raise_for_status()

    def enviar_texto(self, telefone: str, texto: str) -> None:
        self._post("/api/sendText", {"chatId": telefone, "text": texto})

    def enviar_botoes(self, telefone: str, texto: str, botoes: list[Botao]) -> None:
        # Normalmente o Bot já transforma botões em opções numeradas; isto é só uma rede de segurança.
        opcoes = "\n".join(f"*{i}* - {b.titulo}" for i, b in enumerate(botoes, start=1))
        self.enviar_texto(telefone, f"{texto}\n\nResponda com o número:\n{opcoes}")

    def enviar_modelo(self, telefone: str, nome: str, parametros: list[str],
                      botoes_payload: list[str] | None = None) -> None:
        self.enviar_texto(telefone, "\n".join(parametros))

    def baixar_midia(self, midia_id: str) -> bytes:
        # Só baixa arquivos do próprio WAHA (o endereço vem do webhook; não seguimos links de fora).
        from urllib.parse import urlparse

        caminho = urlparse(midia_id).path
        if not caminho.startswith("/api/files/"):
            raise ValueError("endereço de mídia inesperado")
        r = self._http.get(f"{self._url}{caminho}")
        r.raise_for_status()
        return r.content

    def marcar_lida(self, msg_id: str, telefone: str = "") -> None:
        if not telefone:
            return
        try:
            self._post("/api/sendSeen", {"chatId": telefone})
        except httpx.HTTPError:
            pass


def ler_webhook_waha(payload: dict, sessao: str) -> list[Entrada]:
    """Evento "message" do WAHA. Ignora grupos, status, canais e mensagens do próprio número."""
    if payload.get("event") != "message" or payload.get("session") != sessao:
        return []
    m = payload.get("payload") or {}
    remetente = m.get("from", "")
    if (m.get("fromMe") or not remetente or not m.get("id")
            or remetente.endswith(("@g.us", "@newsletter", "@broadcast"))):
        return []
    e = Entrada(msg_id=m["id"], telefone=remetente,
                nome_perfil=((m.get("_data") or {}).get("pushName") or ""))
    midia = m.get("media") or {}
    if m.get("hasMedia") and str(midia.get("mimetype", "")).startswith("audio"):
        e.audio_id = midia.get("url") or ""
        if not e.audio_id:
            e.audio_id = "sem-url"  # o bot vai pedir para mandar de novo
    elif m.get("hasMedia"):
        e.texto = ""  # imagem, figurinha etc.
    else:
        e.texto = m.get("body") or ""
    return [e]


@dataclass
class WhatsAppFalso:
    """Guarda as mensagens enviadas na memória. Usado nos testes e no simulador."""
    enviadas: list[dict] = field(default_factory=list)
    midias: dict[str, bytes] = field(default_factory=dict)
    ecoar: bool = False
    botoes_nativos: bool = True
    janela_24h: bool = True

    def _guardar(self, item: dict):
        self.enviadas.append(item)
        if self.ecoar:
            print(formatar_para_terminal(item))

    def enviar_texto(self, telefone, texto):
        self._guardar({"para": telefone, "tipo": "texto", "texto": texto})

    def enviar_botoes(self, telefone, texto, botoes):
        self._guardar({"para": telefone, "tipo": "botoes", "texto": texto,
                       "botoes": [(b.id, b.titulo) for b in botoes]})

    def enviar_modelo(self, telefone, nome, parametros, botoes_payload=None):
        self._guardar({"para": telefone, "tipo": "modelo", "nome": nome, "parametros": parametros,
                       "botoes": botoes_payload or []})

    def baixar_midia(self, midia_id):
        return self.midias[midia_id]

    def id_do_numero(self, numero):
        return numero

    def marcar_lida(self, msg_id, telefone=""):
        pass


def formatar_para_terminal(item: dict) -> str:
    if item["tipo"] == "modelo":
        corpo = f"[modelo {item['nome']}] {' | '.join(item['parametros'])}"
    else:
        corpo = item["texto"]
    linhas = [f"\n\033[1;32mBot:\033[0m {corpo}"]
    for i, b in enumerate(item.get("botoes", []), start=1):
        titulo = b[1] if isinstance(b, tuple) else b
        ident = b[0] if isinstance(b, tuple) else b
        linhas.append(f"   [{i}] {titulo}  (/b {ident})")
    return "\n".join(linhas)


class PushExpo:
    """Notificações do app pelo serviço do Expo (funciona para iPhone e Android)."""
    URL = "https://exp.host/--/api/v2/push/send"

    def __init__(self):
        self._http = httpx.Client(timeout=20)

    def enviar(self, token: str, titulo: str, corpo: str, dados: dict) -> None:
        r = self._http.post(self.URL, json={"to": token, "title": titulo, "body": corpo,
                                            "data": dados, "sound": "default"})
        r.raise_for_status()
