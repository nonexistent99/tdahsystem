"""Converse com o bot no terminal, sem WhatsApp de verdade.

    python -m prumo.simulador            # usa a IA configurada no .env (IA_URL ou ANTHROPIC_API_KEY)
    python -m prumo.simulador --sem-ia   # usa o planejador simples de teste

Comandos dentro do simulador:
    (qualquer texto)      manda como mensagem
    /audio arquivo.m4a    manda um áudio (transcrito pelo Whisper)
    /1 /2 /3              aperta o botão 1, 2 ou 3 da última mensagem
    /b <id>               aperta um botão pelo id
    /hora 14:00           avança o relógio e roda os lembretes
    /sair
"""
import argparse
import itertools
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .bot import Bot
from .config import Config
from .db import Banco
from .planejador import PlanejadorClaude, PlanejadorDeTeste, PlanejadorGptOss
from .whatsapp import Entrada, WhatsAppFalso

TELEFONE = "5511900000000"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sem-ia", action="store_true", help="não chama o Claude")
    ap.add_argument("--db", default=str(Path(tempfile.gettempdir()) / "prumo-simulador.db"))
    args = ap.parse_args()

    cfg = Config()
    if args.sem_ia:
        planejador = PlanejadorDeTeste()
    elif cfg.ia_provedor == "claude" and os.environ.get("ANTHROPIC_API_KEY"):
        planejador = PlanejadorClaude(cfg.claude_model)
    elif cfg.ia_provedor != "claude" and cfg.ia_url:
        planejador = PlanejadorGptOss(cfg.ia_url, cfg.ia_chave, cfg.ia_modelo)
    else:
        planejador = PlanejadorDeTeste()
    relogio = {"agora": datetime.now(ZoneInfo(cfg.fuso))}
    wa = WhatsAppFalso(ecoar=True)
    transcritor = None
    bot = Bot(cfg, Banco(args.db), wa, planejador, relogio=lambda: relogio["agora"])
    ids = (f"sim-{i}" for i in itertools.count())
    print(f"Simulador do {cfg.bot_nome} ({type(planejador).__name__.replace('Planejador', '')}). Banco: {args.db}")
    print("Digite uma mensagem. /sair para sair, /hora HH:MM para avançar o relógio.\n")

    while True:
        try:
            linha = input("\033[1;34mVocê:\033[0m ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not linha:
            continue
        if linha == "/sair":
            break
        e = Entrada(msg_id=next(ids), telefone=TELEFONE, nome_perfil="Teste")
        if linha.startswith("/hora "):
            h, m = map(int, linha.split()[1].split(":"))
            novo = relogio["agora"].replace(hour=h, minute=m, second=0)
            if novo < relogio["agora"]:
                novo += timedelta(days=1)
            relogio["agora"] = novo
            print(f"(relógio: {novo:%d/%m %H:%M})")
            bot.tick()
            continue
        if linha.startswith("/audio "):
            if transcritor is None:
                from .transcricao import Transcritor
                transcritor = bot.transcritor = Transcritor(cfg.whisper_model)
            wa.midias["audio"] = Path(linha.split(" ", 1)[1]).expanduser().read_bytes()
            e.audio_id = "audio"
        elif linha.startswith("/b "):
            e.botao_id = linha.split(" ", 1)[1]
        elif linha in ("/1", "/2", "/3"):
            ultima = next((m for m in reversed(wa.enviadas) if m.get("botoes")), None)
            botoes = ultima["botoes"] if ultima else []
            i = int(linha[1]) - 1
            if i >= len(botoes):
                print("(a última mensagem não tem esse botão)")
                continue
            e.botao_id = botoes[i][0] if isinstance(botoes[i], tuple) else botoes[i]
        else:
            e.texto = linha
        bot.receber(e)


if __name__ == "__main__":
    main()
