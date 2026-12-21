"""Lógica da conversa: cadastro, despejo -> plano, botões, comandos, lembretes e check-in."""
from __future__ import annotations

import json
import logging
import re
import threading
from collections import defaultdict
import unicodedata
from datetime import datetime, timedelta
from typing import Callable
from zoneinfo import ZoneInfo

from . import gamificacao as g
from . import textos as T
from .config import Config
from .crise import tem_sinal_de_crise
from .db import Banco
from .planejador import Planejador, PlanejadorErro
from .whatsapp import Botao, Entrada, WhatsApp

log = logging.getLogger(__name__)

SAUDACOES = {"oi", "ola", "oii", "opa", "eai", "e ai", "salve", "bom dia", "boa tarde", "boa noite", "fala"}


def _norm(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


class Bot:
    def __init__(self, cfg: Config, db: Banco, wa: WhatsApp, planejador: Planejador,
                 transcritor=None, relogio: Callable[[], datetime] | None = None, push=None):
        self.cfg, self.db, self.wa = cfg, db, wa
        self.planejador, self.transcritor, self.push = planejador, transcritor, push
        self._travas: dict[str, threading.Lock] = defaultdict(threading.Lock)
        self._trava_travas = threading.Lock()
        fuso = ZoneInfo(cfg.fuso)
        self.agora = relogio or (lambda: datetime.now(fuso))

    def trava(self, tel: str) -> threading.Lock:
        """Uma pessoa por vez: WhatsApp e app nunca mexem nos pontos dela ao mesmo tempo."""
        with self._trava_travas:
            return self._travas[tel]

    # ------------------------------------------------------------------ entrada
    def receber(self, e: Entrada) -> None:
        agora = self.agora()
        if self.db.ja_processada(e.msg_id, agora.isoformat()):
            return
        identificar = getattr(self.wa, "identificar", None)
        if identificar:  # WAHA: troca o código interno (@lid) pelo número, para bater com o app
            e.telefone = identificar(e.telefone)
        with self.trava(e.telefone):
            self._receber(e, agora)

    def _receber(self, e: Entrada, agora: datetime) -> None:
        self.wa.marcar_lida(e.msg_id, e.telefone)
        u = self.db.usuario(e.telefone) or self.db.criar_usuario(e.telefone, agora.isoformat())
        self.db.atualizar_usuario(e.telefone, ultima_mensagem_em=agora.isoformat())
        self._resposta_numerada(e, u)
        try:
            etapa = u["etapa"]
            if etapa == "consentimento":
                self._consentimento(e)
            elif etapa == "nome":
                self._nome(e)
            elif etapa == "fe":
                self._fe(e)
            else:
                self._ativo(e)
        except Exception:
            log.exception("Erro ao tratar mensagem %s", e.msg_id)
            self.wa.enviar_texto(e.telefone, T.ERRO_PLANO)

    # ---------------------------------------------------------- botões / opções
    def _botoes(self, tel: str, texto: str, botoes: list[Botao]) -> None:
        """Botões de verdade quando o WhatsApp tem; senão, opções numeradas no texto."""
        if getattr(self.wa, "botoes_nativos", True):
            self.wa.enviar_botoes(tel, texto, botoes)
            return
        self.db.atualizar_usuario(tel, opcoes=json.dumps([b.id for b in botoes]))
        linhas = "\n".join(f"*{i}* - {b.titulo}" for i, b in enumerate(botoes, start=1))
        self.wa.enviar_texto(tel, f"{texto}\n\n{T.RESPONDA_NUMERO}\n{linhas}")

    def _resposta_numerada(self, e: Entrada, u) -> None:
        """Se a última mensagem tinha opções numeradas e a pessoa respondeu "1", "2"..., vira botão."""
        if e.botao_id or not u["opcoes"]:
            return
        n = _norm(e.texto)
        if re.fullmatch(r"\d", n):
            opcoes = json.loads(u["opcoes"])
            if 1 <= int(n) <= len(opcoes):
                e.botao_id, e.texto = opcoes[int(n) - 1], ""
                self.db.atualizar_usuario(e.telefone, opcoes=None)

    # ---------------------------------------------------------------- cadastro
    def _consentimento(self, e: Entrada):
        if e.botao_id == "lgpd:sim":
            self.db.atualizar_usuario(e.telefone, consentiu_em=self.agora().isoformat(), etapa="nome")
            self.wa.enviar_texto(e.telefone, T.PEDIR_NOME)
        elif e.botao_id == "lgpd:nao":
            self.db.apagar_usuario(e.telefone)
            self.wa.enviar_texto(e.telefone, T.RECUSOU)
        else:
            self._botoes(e.telefone, T.BOAS_VINDAS.format(bot=self.cfg.bot_nome),
                                  [Botao("lgpd:sim", "Aceito"), Botao("lgpd:nao", "Não aceito")])

    def _nome(self, e: Entrada):
        nome = re.sub(r"\s+", " ", e.texto).strip(" .!,")
        if not nome or len(nome) > 40:
            self.wa.enviar_texto(e.telefone, T.PEDIR_NOME_TEXTO)
            return
        nome = " ".join(p.capitalize() for p in nome.split()[:3])
        self.db.atualizar_usuario(e.telefone, nome=nome, etapa="fe")
        self._perguntar_fe(e.telefone, nome)

    def _perguntar_fe(self, telefone: str, nome: str):
        self._botoes(telefone, T.PEDIR_FE.format(nome=nome), [
            Botao("fe:evangelica", "Sim, evangélica"),
            Botao("fe:catolica", "Sim, católica"),
            Botao("fe:nenhuma", "Não, obrigado"),
        ])

    def _fe(self, e: Entrada):
        if not e.botao_id.startswith("fe:"):
            u = self.db.usuario(e.telefone)
            self._perguntar_fe(e.telefone, u["nome"])
            return
        fe = e.botao_id.split(":", 1)[1]
        self.db.atualizar_usuario(e.telefone, fe=fe, etapa="ativo")
        u = self.db.usuario(e.telefone)
        self.wa.enviar_texto(e.telefone, T.PRONTO.format(nome=u["nome"]))

    # ------------------------------------------------------------------- ativo
    def _ativo(self, e: Entrada):
        tel = e.telefone
        if e.botao_id:
            self._botao(tel, e.botao_id)
            return
        if e.audio_id:
            self.wa.enviar_texto(tel, T.RECEBI_AUDIO)
            try:
                texto = self.transcritor.transcrever(self.wa.baixar_midia(e.audio_id))
            except Exception:
                log.exception("Falha ao transcrever")
                texto = ""
            if len(texto) < 3:
                self.wa.enviar_texto(tel, T.ERRO_AUDIO)
                return
            self._despejo(tel, texto, ja_avisou=True)
            return
        if not e.texto.strip():
            self.wa.enviar_texto(tel, T.NAO_ENTENDI_MIDIA)
            return
        if not self._comando(tel, e.texto):
            self._despejo(tel, e.texto)

    def _comando(self, tel: str, texto: str) -> bool:
        n = _norm(texto)
        u = self.db.usuario(tel)
        if n in ("menu", "ajuda", "comandos"):
            self.wa.enviar_texto(tel, T.MENU)
        elif n in SAUDACOES:
            self.wa.enviar_texto(tel, T.OI.format(nome=u["nome"]))
        elif n in ("hoje", "plano", "meu plano", "plano de hoje"):
            self.wa.enviar_texto(tel, self._texto_hoje(tel))
        elif n in ("semana", "esta semana"):
            self.wa.enviar_texto(tel, self._texto_semana(tel))
        elif n in ("pontos", "nivel", "meu nivel", "status", "sequencia"):
            self.wa.enviar_texto(tel, self._status(tel))
        elif n in ("parar", "pausar", "sair", "stop"):
            self.db.atualizar_usuario(tel, pausado=1)
            self.wa.enviar_texto(tel, T.PAUSADO)
        elif n in ("voltar", "continuar", "ligar"):
            self.db.atualizar_usuario(tel, pausado=0)
            self.wa.enviar_texto(tel, T.VOLTOU)
        elif n in ("apagar meus dados", "apagar dados", "apagar tudo", "excluir meus dados"):
            self._botoes(tel, T.APAGAR_PERGUNTA,
                                  [Botao("apagar:sim", "Sim, apagar tudo"), Botao("apagar:nao", "Não")])
        elif n in ("nenhuma", "nenhum", "nada") and self._prioridades_hoje(tel):
            self.wa.enviar_texto(tel, T.CHECKIN_NENHUMA)
        elif re.fullmatch(r"(fiz )?\d( (e )?\d)*", n) and self._prioridades_hoje(tel):
            self._checkin_numeros(tel, [int(x) for x in re.findall(r"\d", n)])
        else:
            return False
        return True

    # ----------------------------------------------------------------- despejo
    def _despejo(self, tel: str, texto: str, ja_avisou: bool = False):
        if tem_sinal_de_crise(texto):  # nem chega a chamar a IA
            self.wa.enviar_texto(tel, T.CRISE)
            return
        if not ja_avisou:
            self.wa.enviar_texto(tel, T.RECEBI_TEXTO)
        situacao, plano = self.montar_plano(tel, texto)
        if situacao != "ok":
            self.wa.enviar_texto(tel, T.CRISE if situacao == "crise" else T.ERRO_PLANO)
            return
        partes = [plano.acolhimento.strip(), self._texto_hoje(tel)]
        semana = [t for t in self.db.tarefas(tel, grupo="semana") if t["status"] != "feita"]
        if semana:
            partes.append(T.TITULO_SEMANA + "\n" + "\n".join(f"- {t['titulo']}" for t in semana))
        depois = [t for t in self.db.tarefas(tel, grupo="depois") if t["status"] != "feita"]
        if depois:
            partes.append(T.TITULO_DEPOIS + "\n" + "\n".join(f"- {t['titulo']}" for t in depois))
        fim = plano.fechamento.strip()
        if any(t["horario"] for t in self._prioridades_hoje(tel)):
            fim += " " + T.TE_CHAMO
        partes.append(fim)
        self.wa.enviar_texto(tel, "\n\n".join(p for p in partes if p))

    def montar_plano(self, tel: str, texto: str):
        """Chama a IA e salva o plano. Devolve ("ok" | "crise" | "erro", plano). Usado pelo WhatsApp e pelo app."""
        if tem_sinal_de_crise(texto):
            return "crise", None
        u = self.db.usuario(tel)
        agora = self.agora()
        try:
            plano = self.planejador.planejar(texto, self._contexto(u, agora))
        except PlanejadorErro as erro:
            log.warning("Planejador falhou: %s", erro)
            return "erro", None
        if plano.crise:
            return "crise", None
        hora_atual = agora.strftime("%H:%M")
        tarefas = []
        for t in plano.prioridades[:3]:  # regra de ouro: no máximo 3 por dia
            horario = t.horario if re.fullmatch(r"[0-2]\d:[0-5]\d", t.horario or "") else ""
            if horario and horario <= hora_atual:
                horario = ""  # nunca agendar no passado
            tarefas.append({**t.model_dump(), "grupo": "hoje", "horario": horario})
        tarefas += [{**t.model_dump(), "grupo": "semana", "horario": ""} for t in plano.semana]
        tarefas += [{"titulo": d[:80], "grupo": "depois", "pontos": 10} for d in plano.depois]
        for t in tarefas:
            t["minutos"] = max(2, min(int(t.get("minutos", 15)), 25))
            t["pontos"] = t.get("pontos", 10) if t.get("pontos") in (10, 20, 30) else 10
        self.db.substituir_plano(tel, agora.date().isoformat(), tarefas, agora.isoformat())
        return "ok", plano

    def _contexto(self, u, agora: datetime) -> str:
        fe = {"evangelica": "evangélica", "catolica": "católica"}.get(u["fe"] or "", "nenhuma")
        abertas = self.db.abertas(u["telefone"])
        linhas = [f"Nome: {u['nome']}", f"Fé informada: {fe}",
                  f"Agora: {T.DIAS[agora.weekday()]}, {agora.strftime('%d/%m/%Y %H:%M')}"]
        if abertas:
            linhas.append("Tarefas que ela já tinha em aberto:")
            linhas += [f"- [{t['grupo']}] {t['titulo']}" + (" (começou)" if t["status"] == "comecou" else "")
                       for t in abertas]
        else:
            linhas.append("Ela não tinha tarefas em aberto.")
        return "\n".join(linhas)

    # ------------------------------------------------------------------ botões
    def _botao(self, tel: str, botao_id: str):
        acao, _, arg = botao_id.partition(":")
        if acao == "apagar":
            if arg == "sim":
                self.db.apagar_usuario(tel)
                self.wa.enviar_texto(tel, T.APAGADO)
            else:
                self.wa.enviar_texto(tel, T.APAGAR_CANCELADO)
            return
        if acao in ("fiz", "comecei", "adiar"):
            t = self.db.tarefa(int(arg)) if arg.isdigit() else None
            if not t or t["telefone"] != tel:
                self.wa.enviar_texto(tel, T.TAREFA_SUMIU)
                return
            getattr(self, f"_{acao}")(tel, t)
            return
        self.wa.enviar_texto(tel, T.MENU)

    def _fiz(self, tel: str, t, avisar: bool = True) -> list[str]:
        r = self.concluir(tel, t)
        if avisar:
            if r["ja_feita"]:
                self.wa.enviar_texto(tel, T.FIZ_JA)
            else:
                msg = T.FIZ.format(pontos=t["pontos"], status=self._status(tel))
                self.wa.enviar_texto(tel, "\n\n".join([msg, *r["extras"]]))
        return r["extras"]

    def concluir(self, tel: str, t) -> dict:
        """Marca a tarefa como feita e dá os pontos. Não manda mensagem."""
        if t["status"] == "feita":
            return {"ja_feita": True, "ganhou": 0, "extras": [], "estrela": False, "subiu_nivel": False}
        agora = self.agora()
        u = self.db.usuario(tel)
        nivel_antes = g.nivel(u["pontos"])
        pontos = u["pontos"] + t["pontos"]
        self.db.atualizar_tarefa(t["id"], status="feita")

        seq, folga, usou_folga = g.atualizar_sequencia(u["sequencia"], u["ultimo_dia_ativo"],
                                                       u["folga_semana"], agora.date())
        extras = []
        if usou_folga:
            extras.append(T.FOLGA_USADA)
        estrelas = u["estrelas"]
        hoje = self._prioridades_hoje(tel)
        if t["grupo"] == "hoje" and hoje and all(x["status"] == "feita" for x in hoje):
            estrelas += 1
            pontos += g.BONUS_ESTRELA
            extras.append(T.ESTRELA.format(bonus=g.BONUS_ESTRELA))
        if g.nivel(pontos) > nivel_antes:
            extras.append(T.SUBIU_NIVEL.format(nivel=g.nivel(pontos)))
        self.db.atualizar_usuario(tel, pontos=pontos, sequencia=seq, melhor_sequencia=max(seq, u["melhor_sequencia"]),
                                  ultimo_dia_ativo=agora.date().isoformat(), folga_semana=folga, estrelas=estrelas)
        return {"ja_feita": False, "ganhou": pontos - u["pontos"], "extras": extras,
                "estrela": estrelas > u["estrelas"], "subiu_nivel": g.nivel(pontos) > nivel_antes}

    def comecar(self, tel: str, t) -> int:
        """Começar já vale ponto (uma vez por tarefa). Devolve quantos pontos ganhou."""
        if t["status"] != "pendente":
            return 0
        u = self.db.usuario(tel)
        self.db.atualizar_usuario(tel, pontos=u["pontos"] + g.PONTOS_COMECAR)
        self.db.atualizar_tarefa(t["id"], status="comecou")
        return g.PONTOS_COMECAR

    def _comecei(self, tel: str, t):
        ganhou = self.comecar(tel, t)
        self._botoes(tel, T.COMECEI.format(pontos=ganhou, passo=t["primeiro_passo"] or t["titulo"]),
                              [Botao(f"fiz:{t['id']}", T.BOTAO_FIZ)])

    def adiar(self, tel: str, t) -> str | None:
        """Adia 1h. Devolve a nova hora, ou None se foi para a semana (já era tarde)."""
        nova = (self.agora() + timedelta(hours=1)).replace(second=0, microsecond=0)
        if nova.date() != self.agora().date() or nova.hour >= 23:
            self.db.atualizar_tarefa(t["id"], grupo="semana", horario=None, lembrado_em=None, status="pendente")
            return None
        hora = nova.strftime("%H:%M")
        self.db.atualizar_tarefa(t["id"], horario=hora, lembrado_em=None, status="pendente")
        return hora

    def _adiar(self, tel: str, t):
        hora = self.adiar(tel, t)
        self.wa.enviar_texto(tel, T.ADIEI.format(hora=hora) if hora else T.ADIEI_SEMANA)

    def _checkin_numeros(self, tel: str, numeros: list[int]):
        hoje = self._prioridades_hoje(tel)
        feitas = 0
        extras: list[str] = []
        for n in sorted(set(numeros)):
            if 1 <= n <= len(hoje) and hoje[n - 1]["status"] != "feita":
                extras += self._fiz(tel, self.db.tarefa(hoje[n - 1]["id"]), avisar=False)
                feitas += 1
        msg = T.CHECKIN_FEITO.format(qtd=feitas, status=self._status(tel))
        self.wa.enviar_texto(tel, "\n\n".join([msg, *extras]))

    # ------------------------------------------------------------------ textos
    def _prioridades_hoje(self, tel: str):
        return self.db.tarefas(tel, dia=self.agora().date().isoformat(), grupo="hoje")

    def _texto_hoje(self, tel: str) -> str:
        hoje = self._prioridades_hoje(tel)
        if not hoje:
            return T.SEM_PLANO_HOJE
        linhas = [T.TITULO_HOJE.format(dia=T.DIAS[self.agora().weekday()])]
        for i, t in enumerate(hoje, start=1):
            feito = "~" if t["status"] == "feita" else ""
            hora = f"{t['horario']} · " if t["horario"] else ""
            linhas.append(f"{i}. {feito}{hora}{t['titulo']}{feito} ({t['minutos']} min, +{t['pontos']})")
            if t["primeiro_passo"] and t["status"] != "feita":
                linhas.append(f"   Primeiro passo: {t['primeiro_passo']}")
        return "\n".join(linhas)

    def _texto_semana(self, tel: str) -> str:
        semana = [t for t in self.db.tarefas(tel, grupo="semana") if t["status"] != "feita"]
        if not semana:
            return T.SEM_SEMANA
        return T.TITULO_SEMANA + "\n" + "\n".join(f"- {t['titulo']}" for t in semana)

    def _status(self, tel: str) -> str:
        u = self.db.usuario(tel)
        _, proximo = g.faixa(u["pontos"])
        return T.STATUS.format(nivel=g.nivel(u["pontos"]), barra=g.barra(u["pontos"]), pontos=u["pontos"],
                               proximo=proximo, sequencia=u["sequencia"], melhor=u["melhor_sequencia"],
                               estrelas=u["estrelas"])

    # -------------------------------------------------------------- agendador
    def _na_janela(self, u, agora: datetime) -> bool:
        """A Meta só deixa mandar mensagem livre até 24h depois da última mensagem da pessoa."""
        if not getattr(self.wa, "janela_24h", True):
            return True  # WAHA: não existe essa regra
        if not u["ultima_mensagem_em"]:
            return False
        return agora - datetime.fromisoformat(u["ultima_mensagem_em"]) < timedelta(hours=23, minutes=50)

    def tick(self) -> None:
        """Roda a cada minuto: lembretes, bom dia e check-in da noite."""
        agora = self.agora()
        dia, hora = agora.date().isoformat(), agora.strftime("%H:%M")
        for t in self.db.lembretes_vencidos(dia, hora):
            self.db.atualizar_tarefa(t["id"], lembrado_em=agora.isoformat())
            try:
                self._lembrar(self.db.usuario(t["telefone"]), t, agora)
            except Exception:
                log.exception("Falha ao lembrar tarefa %s", t["id"])
        for u in self.db.usuarios_ativos():
            try:
                if hora >= self.cfg.hora_bom_dia and u["ultimo_bom_dia"] != dia and hora < "12:00":
                    self.db.atualizar_usuario(u["telefone"], ultimo_bom_dia=dia)
                    if not self._prioridades_hoje(u["telefone"]):
                        if self._quer(u, "app"):
                            self._notificar(u, f"Bom dia, {u['nome']}!", "Bora organizar o dia? Grava seu despejo.")
                        if not self._quer(u, "whatsapp"):
                            pass
                        elif self._na_janela(u, agora):
                            self.wa.enviar_texto(u["telefone"], T.BOM_DIA.format(nome=u["nome"]))
                        else:
                            self.wa.enviar_modelo(u["telefone"], self.cfg.template_bom_dia, [u["nome"]])
                if hora >= self.cfg.hora_checkin and u["ultimo_checkin"] != dia:
                    self.db.atualizar_usuario(u["telefone"], ultimo_checkin=dia)
                    self._checkin(u, agora)
            except Exception:
                log.exception("Falha no agendador para %s", u["telefone"])

    def _quer(self, u, canal: str) -> bool:
        escolha = u["canal"] or "whatsapp"
        if canal == "app":
            return escolha in ("app", "ambos") and bool(u["push_token"]) and self.push is not None
        return escolha in ("whatsapp", "ambos")

    def _notificar(self, u, titulo: str, corpo: str, dados: dict | None = None):
        try:
            self.push.enviar(u["push_token"], titulo, corpo, dados or {})
        except Exception:
            log.exception("Falha no push para %s", u["telefone"])

    def _lembrar(self, u, t, agora: datetime):
        passo = t["primeiro_passo"] or t["titulo"]
        if self._quer(u, "app"):
            self._notificar(u, f"Hora de: {t['titulo']}", f"Primeiro passo: {passo}", {"tarefa": t["id"]})
        if not self._quer(u, "whatsapp"):
            return
        if self._na_janela(u, agora):
            self._botoes(u["telefone"],
                                  T.LEMBRETE.format(titulo=t["titulo"], minutos=t["minutos"], passo=passo),
                                  [Botao(f"fiz:{t['id']}", T.BOTAO_FIZ),
                                   Botao(f"comecei:{t['id']}", T.BOTAO_COMECEI),
                                   Botao(f"adiar:{t['id']}", T.BOTAO_ADIAR)])
        else:
            self.wa.enviar_modelo(u["telefone"], self.cfg.template_lembrete, [t["titulo"], passo],
                                  [f"fiz:{t['id']}", f"comecei:{t['id']}", f"adiar:{t['id']}"])

    def _checkin(self, u, agora: datetime):
        hoje = self._prioridades_hoje(u["telefone"])
        pendentes = [t for t in hoje if t["status"] != "feita"]
        if pendentes and self._quer(u, "app"):
            self._notificar(u, "Fechando o dia", f"Faltam {len(pendentes)}. Marca o que você fez.")
        if not pendentes or not self._quer(u, "whatsapp") or not self._na_janela(u, agora):
            return  # fora da janela de 24h o check-in custaria um modelo pago: melhor não mandar
        lista = "\n".join(f"{i}. {t['titulo']}" for i, t in enumerate(hoje, start=1) if t["status"] != "feita")
        self.db.atualizar_usuario(u["telefone"], opcoes=None)  # aqui os números são das tarefas
        self.wa.enviar_texto(u["telefone"], T.CHECKIN.format(nome=u["nome"], lista=lista))
