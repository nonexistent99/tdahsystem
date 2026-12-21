from datetime import timedelta

from conftest import TEL


def test_cadastro_completo(ctx):
    r = ctx.enviar("oi")
    assert r[0]["tipo"] == "botoes" and "Você aceita?" in r[0]["texto"]
    assert ctx.enviar(botao="lgpd:sim")[0]["texto"].startswith("Fechou")
    r = ctx.enviar("joão pedro")
    assert "Prazer, João Pedro" in r[0]["texto"]
    r = ctx.enviar(botao="fe:evangelica")
    assert "primeiro *despejo*" in r[0]["texto"]
    u = ctx.db.usuario(TEL)
    assert u["etapa"] == "ativo" and u["fe"] == "evangelica" and u["consentiu_em"]


def test_recusar_consentimento_apaga(ctx):
    ctx.enviar("oi")
    ctx.enviar(botao="lgpd:nao")
    assert ctx.db.usuario(TEL) is None


def test_despejo_monta_plano(ativo):
    r = ativo.enviar("preciso pedir desculpa pra minha mãe, criar a loja e arrumar a casa")
    plano = r[-1]["texto"]
    assert "*Hoje · terça*" in plano
    assert "10:00 · Pedir desculpa pra mãe" in plano
    assert "Quarta tarefa" not in plano           # no máximo 3 prioridades
    assert "08:00" not in plano                   # horário no passado foi removido
    assert "*Esta semana*" in plano and "Pensar em viagem" in plano
    assert "Eu te chamo" in plano
    _, contexto = ativo.planejador.chamadas[-1]
    assert "Fé informada: católica" in contexto and "terça" in contexto


def test_audio_vira_despejo(ativo):
    ativo.wa.midias["midia1"] = b"bytes do audio"
    r = ativo.enviar(audio="midia1")
    assert r[0]["texto"].startswith("Recebi. Tô ouvindo")
    assert ativo.planejador.chamadas[-1][0] == "lavar a louça e pagar a conta de luz"


def test_crise_nao_vira_plano(ativo):
    r = ativo.enviar("não aguento mais viver, só quero sumir pra sempre")
    assert "188" in r[0]["texto"] and len(r) == 1
    assert ativo.planejador.chamadas == []


def test_crise_detectada_pela_ia(ativo):
    ativo.planejador.crise = True
    r = ativo.enviar("tá tudo muito pesado")
    assert "188" in r[-1]["texto"]
    assert ativo.db.tarefas(TEL) == []


def test_lembrete_e_botoes(ativo):
    ativo.enviar("muita coisa pra hoje")
    ativo.relogio.agora = ativo.relogio.agora.replace(hour=10, minute=0)
    n = len(ativo.wa.enviadas)
    ativo.bot.tick()
    lembrete = ativo.wa.enviadas[n]
    assert lembrete["tipo"] == "botoes" and "Pedir desculpa" in lembrete["texto"]
    fiz, comecei, adiar = [b[0] for b in lembrete["botoes"]]

    # não lembra duas vezes
    ativo.bot.tick()
    assert len(ativo.wa.enviadas) == n + 1

    r = ativo.enviar(botao=comecei)
    assert "+5 pontos" in r[0]["texto"]
    r = ativo.enviar(botao=fiz)
    assert "+20 pontos" in r[0]["texto"]
    u = ativo.db.usuario(TEL)
    assert u["pontos"] == 25 and u["sequencia"] == 1
    assert "Essa já estava feita" in ativo.enviar(botao=fiz)[0]["texto"]


def test_adiar(ativo):
    ativo.enviar("muita coisa")
    ativo.relogio.agora = ativo.relogio.agora.replace(hour=10, minute=0)
    ativo.bot.tick()
    adiar = ativo.wa.enviadas[-1]["botoes"][2][0]
    assert "11:00" in ativo.enviar(botao=adiar)[0]["texto"]
    ativo.relogio.agora = ativo.relogio.agora.replace(hour=11, minute=0)
    ativo.bot.tick()
    assert "Pedir desculpa" in ativo.wa.enviadas[-1]["texto"]


def test_adiar_de_noite_vai_pra_semana(ativo):
    ativo.enviar("muita coisa")
    t = ativo.db.tarefas(TEL, grupo="hoje")[0]
    ativo.relogio.agora = ativo.relogio.agora.replace(hour=22, minute=30)
    assert "semana" in ativo.enviar(botao=f"adiar:{t['id']}")[0]["texto"]
    assert ativo.db.tarefa(t["id"])["grupo"] == "semana"


def test_estrela_e_nivel(ativo):
    ativo.enviar("muita coisa")
    hoje = ativo.db.tarefas(TEL, grupo="hoje")
    for t in hoje[:-1]:
        ativo.enviar(botao=f"fiz:{t['id']}")
    r = ativo.enviar(botao=f"fiz:{hoje[-1]['id']}")
    texto = r[0]["texto"]
    assert "Estrela do dia" in texto
    u = ativo.db.usuario(TEL)
    assert u["estrelas"] == 1 and u["pontos"] == 20 + 30 + 10 + 20


def test_checkin_da_noite(ativo):
    ativo.enviar("muita coisa")
    ativo.relogio.agora = ativo.relogio.agora.replace(hour=21, minute=0)
    ativo.bot.tick()
    checkin = [m for m in ativo.wa.enviadas if "Fechando o dia" in m.get("texto", "")]
    assert checkin and "1. Pedir desculpa" in checkin[0]["texto"]
    r = ativo.enviar("fiz 1 e 3")
    assert "Marquei 2" in r[0]["texto"]
    assert ativo.db.usuario(TEL)["pontos"] == 30


def test_fora_da_janela_usa_modelo(ativo):
    ativo.enviar("muita coisa")
    # a pessoa sumiu por mais de 24h: amanhã os lembretes de hoje não valem,
    # então simulamos um plano novo antigo mudando só a última mensagem
    u = ativo.db.usuario(TEL)
    ativo.db.atualizar_usuario(TEL, ultima_mensagem_em=(ativo.relogio.agora - timedelta(hours=30)).isoformat())
    ativo.relogio.agora = ativo.relogio.agora.replace(hour=10, minute=0)
    ativo.bot.tick()
    m = ativo.wa.enviadas[-1]
    assert m["tipo"] == "modelo" and m["nome"] == ativo.cfg.template_lembrete
    assert m["botoes"][0].startswith("fiz:")


def test_bom_dia(ativo):
    ativo.relogio.agora = (ativo.relogio.agora + timedelta(days=2)).replace(hour=7, minute=30)
    ativo.bot.tick()
    assert ativo.wa.enviadas[-1]["tipo"] == "modelo"  # passou de 24h desde a última mensagem
    n = len(ativo.wa.enviadas)
    ativo.bot.tick()
    assert len(ativo.wa.enviadas) == n  # só uma vez por dia


def test_pausar_nao_lembra(ativo):
    ativo.enviar("muita coisa")
    ativo.enviar("parar")
    ativo.relogio.agora = ativo.relogio.agora.replace(hour=10, minute=0)
    n = len(ativo.wa.enviadas)
    ativo.bot.tick()
    assert len(ativo.wa.enviadas) == n
    assert "ligados" in ativo.enviar("voltar")[0]["texto"]


def test_nivel_sobe(ativo):
    ativo.enviar("muita coisa")
    hoje = ativo.db.tarefas(TEL, grupo="hoje")
    ativo.enviar(botao=f"fiz:{hoje[0]['id']}")
    assert "*nível 2*" in ativo.enviar(botao=f"fiz:{hoje[1]['id']}")[0]["texto"]


def test_comandos(ativo):
    assert "Comandos" in ativo.enviar("Menu")[0]["texto"]
    assert "ainda não tem plano" in ativo.enviar("hoje")[0]["texto"]
    assert "Nível 1" in ativo.enviar("pontos")[0]["texto"]
    assert "Fala, João Pedro" in ativo.enviar("Oi!")[0]["texto"]


def test_apagar_dados(ativo):
    ativo.enviar("muita coisa")
    assert ativo.enviar("apagar meus dados")[0]["tipo"] == "botoes"
    ativo.enviar(botao="apagar:sim")
    assert ativo.db.usuario(TEL) is None and ativo.db.tarefas(TEL) == []


def test_botao_de_outra_pessoa(ativo):
    ativo.enviar("muita coisa")
    t = ativo.db.tarefas(TEL, grupo="hoje")[0]
    ativo.db.criar_usuario("5511000000000", "2026-12-22T09:00:00-03:00")
    ativo.db.atualizar_tarefa(t["id"], telefone="5511000000000")
    assert "não está mais" in ativo.enviar(botao=f"fiz:{t['id']}")[0]["texto"]


def test_mensagem_repetida_ignorada(ctx):
    from prumo.whatsapp import Entrada
    e = Entrada(msg_id="igual", telefone=TEL, texto="oi")
    ctx.bot.receber(e)
    ctx.bot.receber(e)
    assert len(ctx.wa.enviadas) == 1
