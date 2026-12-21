import pytest

from prumo.crise import tem_sinal_de_crise


@pytest.mark.parametrize("texto", [
    "às vezes eu penso em me matar", "Não aguento mais viver assim", "QUERO MORRER",
    "tô pensando em suicídio", "vontade de me cortar", "acho que seria melhor eu estar morto",
])
def test_detecta(texto):
    assert tem_sinal_de_crise(texto)


@pytest.mark.parametrize("texto", [
    "preciso matar essa tarefa hoje", "morrendo de sono", "a reunião vai me matar de tédio kkk",
    "cortar o cabelo e pagar a luz",
])
def test_nao_detecta(texto):
    assert not tem_sinal_de_crise(texto)
