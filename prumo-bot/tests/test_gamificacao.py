from datetime import date

from prumo import gamificacao as g


def test_niveis():
    assert g.nivel(0) == 1
    assert g.nivel(49) == 1
    assert g.nivel(50) == 2
    assert g.nivel(5250) == 15
    assert g.nivel(5250 + 700) == 16
    assert g.faixa(60) == (50, 150)


def test_barra():
    assert g.barra(100) == "▓▓▓▓▓░░░░░"


def test_sequencia_basica():
    hoje = date(2026, 12, 22)
    assert g.atualizar_sequencia(0, None, None, hoje) == (1, None, False)
    assert g.atualizar_sequencia(3, "2026-12-21", None, hoje) == (4, None, False)
    assert g.atualizar_sequencia(3, "2026-12-22", None, hoje) == (3, None, False)


def test_sequencia_perdoa_um_dia_por_semana():
    hoje = date(2026, 12, 22)
    seq, folga, usou = g.atualizar_sequencia(5, "2026-12-20", None, hoje)
    assert (seq, usou) == (6, True) and folga == g.semana_iso(date(2026, 12, 21))
    # segunda falha na mesma semana zera
    assert g.atualizar_sequencia(6, "2026-12-22", folga, date(2026, 12, 24))[0] == 1


def test_sequencia_zera_depois_de_dois_dias():
    assert g.atualizar_sequencia(5, "2026-12-19", None, date(2026, 12, 22))[0] == 1
