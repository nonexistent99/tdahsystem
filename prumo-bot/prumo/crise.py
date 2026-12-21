"""Sinais de risco. Na dúvida, o bot sai do modo coach e indica ajuda humana."""
import re
import unicodedata

_PADROES = [
    r"\bme mat(ar|o)\b(?! de\b)",  # "me matar de rir/tédio" não conta
r"\bsuicid", r"\bquero morrer\b", r"\bvontade de morrer\b",
    r"\btirar (a )?minha (propria )?vida\b", r"\bacabar com (a )?minha vida\b",
    r"\bnao (aguento|quero) mais viver\b", r"\bmelhor (eu )?(estar|ta) mort[oa]\b",
    r"\bme (cortar|corto|machucar|machuco)\b", r"\bsumir (pra|para) sempre\b",
    r"\bnao vale a pena (viver|continuar)\b", r"\bme enforc", r"\bcomprimidos? (pra|para) morrer\b",
]
_RE = re.compile("|".join(_PADROES))


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower()


def tem_sinal_de_crise(texto: str) -> bool:
    return bool(_RE.search(_normalizar(texto)))
