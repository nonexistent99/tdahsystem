from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from prumo.bot import Bot
from prumo.config import Config
from prumo.db import Banco
from prumo.planejador import Plano, Tarefa
from prumo.whatsapp import Entrada, WhatsAppFalso

FUSO = ZoneInfo("America/Sao_Paulo")
TEL = "5511999990000"


class PlanejadorFixo:
    def __init__(self):
        self.chamadas = []
        self.crise = False

    def planejar(self, despejo, contexto):
        self.chamadas.append((despejo, contexto))
        t = lambda titulo, h, p, area="casa": Tarefa(titulo=titulo, area=area, minutos=15, horario=h,
                                                    primeiro_passo=f"Comece: {titulo}", pontos=p)
        return Plano(
            crise=self.crise,
            acolhimento="Entendi, é muita coisa.",
            prioridades=[t("Pedir desculpa pra mãe", "10:00", 20, "mente"),
                         t("Criar perfil da loja", "14:00", 30, "profissional"),
                         t("Arrumar a cama", "08:00", 10),  # antes da hora atual: fica sem horário
                         t("Quarta tarefa que deve ser cortada", "16:00", 10)],
            semana=[t("Arrumar o armário", "", 10)],
            depois=["Pensar em viagem"],
            fechamento="Bora.",
        )


class Relogio:
    def __init__(self):
        self.agora = datetime(2026, 12, 22, 9, 0, tzinfo=FUSO)  # terça

    def __call__(self):
        return self.agora


class Transcritor:
    def __init__(self, texto="lavar a louça e pagar a conta de luz"):
        self.texto = texto

    def transcrever(self, audio):
        return self.texto


@pytest.fixture
def ctx():
    cfg = Config()
    cfg.wa_app_secret = "segredo"
    cfg.wa_verify_token = "verifica"
    relogio = Relogio()
    wa = WhatsAppFalso()
    planejador = PlanejadorFixo()
    bot = Bot(cfg, Banco(":memory:"), wa, planejador, Transcritor(), relogio=relogio)
    contador = iter(range(10_000))

    def enviar(texto="", botao="", audio=""):
        n = len(wa.enviadas)
        bot.receber(Entrada(msg_id=f"m{next(contador)}", telefone=TEL, texto=texto, botao_id=botao, audio_id=audio))
        return wa.enviadas[n:]

    class C:
        pass

    c = C()
    c.bot, c.wa, c.relogio, c.planejador, c.enviar, c.cfg = bot, wa, relogio, planejador, enviar, cfg
    c.db = bot.db
    return c


@pytest.fixture
def ativo(ctx):
    ctx.enviar("oi")
    ctx.enviar(botao="lgpd:sim")
    ctx.enviar("joão pedro")
    ctx.enviar(botao="fe:catolica")
    return ctx
