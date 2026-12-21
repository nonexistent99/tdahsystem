"""Pontos, níveis, estrelas e uma sequência que perdoa um dia por semana."""
from datetime import date, timedelta

# Pontos acumulados para chegar a cada nível (nível 1 começa em 0).
NIVEIS = [0, 50, 150, 300, 500, 750, 1050, 1400, 1800, 2250, 2750, 3300, 3900, 4550, 5250]
PONTOS_COMECAR = 5      # começar já vale ponto: começar é a parte difícil
BONUS_ESTRELA = 20      # todas as prioridades do dia feitas


def nivel(pontos: int) -> int:
    n = 1
    for i, minimo in enumerate(NIVEIS, start=1):
        if pontos >= minimo:
            n = i
    if pontos >= NIVEIS[-1]:  # depois da tabela, um nível a cada 700 pontos
        n = len(NIVEIS) + (pontos - NIVEIS[-1]) // 700
    return n


def faixa(pontos: int) -> tuple[int, int]:
    """Pontos do começo do nível atual e do próximo nível."""
    n = nivel(pontos)
    if n < len(NIVEIS):
        return NIVEIS[n - 1], NIVEIS[n]
    inicio = NIVEIS[-1] + (n - len(NIVEIS)) * 700
    return inicio, inicio + 700


def barra(pontos: int, largura: int = 10) -> str:
    ini, fim = faixa(pontos)
    cheio = round((pontos - ini) / (fim - ini) * largura)
    return "▓" * cheio + "░" * (largura - cheio)


def semana_iso(d: date) -> str:
    ano, semana, _ = d.isocalendar()
    return f"{ano}-W{semana:02d}"


def atualizar_sequencia(sequencia: int, ultimo_dia: str | None, folga_semana: str | None,
                        hoje: date) -> tuple[int, str | None, bool]:
    """Chamada quando a pessoa conclui algo no dia `hoje`.

    Devolve (nova_sequencia, folga_semana, usou_folga). Se a pessoa pulou exatamente
    um dia e ainda não usou a folga daquela semana, a sequência continua.
    """
    if ultimo_dia is None:
        return 1, folga_semana, False
    ultimo = date.fromisoformat(ultimo_dia)
    if ultimo >= hoje:
        return max(sequencia, 1), folga_semana, False
    pulo = (hoje - ultimo).days
    if pulo == 1:
        return sequencia + 1, folga_semana, False
    dia_perdido = hoje - timedelta(days=1)
    if pulo == 2 and folga_semana != semana_iso(dia_perdido):
        return sequencia + 1, semana_iso(dia_perdido), True
    return 1, folga_semana, False
