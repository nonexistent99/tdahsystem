"""Planejador gpt-oss por API no formato OpenAI, com servidor falso."""
import json

import httpx
import pytest

from prumo.planejador import PlanejadorErro, PlanejadorGptOss

PLANO = {
    "crise": False, "acolhimento": "Entendi.", "fechamento": "Bora.", "depois": ["viagem"],
    "prioridades": [{"titulo": f"Tarefa {i}", "area": "casa", "minutos": 10, "horario": "", "primeiro_passo": "Levanta",
                     "pontos": 10} for i in range(4)],
    "semana": [],
}


def planejador(respostas, pedidos=None):
    fila = list(respostas)

    def h(req):
        if pedidos is not None:
            pedidos.append(json.loads(req.content))
        status, corpo = fila.pop(0)
        return httpx.Response(status, json=corpo)

    return PlanejadorGptOss("https://ia.exemplo/v1/", "chave", "openai/gpt-oss-120b",
                            cliente=httpx.Client(transport=httpx.MockTransport(h)))


def ok(conteudo, fim="stop"):
    return 200, {"choices": [{"message": {"content": conteudo}, "finish_reason": fim}]}


def test_plano_valido_corta_em_3_e_manda_chave_e_modelo():
    pedidos = []
    p = planejador([ok("```json\n" + json.dumps(PLANO) + "\n```")], pedidos)
    plano = p.planejar("despejo", "Nome: Rafa")
    assert len(plano.prioridades) == 3
    assert pedidos[0]["model"] == "openai/gpt-oss-120b"
    assert pedidos[0]["response_format"]["type"] == "json_schema"
    assert "despejo" in pedidos[0]["messages"][1]["content"]


def test_formato_errado_tenta_de_novo_mostrando_o_erro():
    pedidos = []
    p = planejador([ok('{"crise": false}'), ok(json.dumps(PLANO))], pedidos)
    assert p.planejar("x", "y").acolhimento == "Entendi."
    assert "não seguiu o formato" in pedidos[1]["messages"][-1]["content"]


def test_servico_sem_json_schema_cai_para_json_object():
    pedidos = []
    p = planejador([(400, {"error": "response_format"}), ok(json.dumps(PLANO))], pedidos)
    p.planejar("x", "y")
    assert pedidos[1]["response_format"] == {"type": "json_object"}


@pytest.mark.parametrize("resposta,erro", [
    ((401, {"error": "x"}), "chave"),
    ((429, {"error": "x"}), "limite"),
    ((500, {"error": "x"}), "500"),
    (ok("{", fim="length"), "incompleta"),
])
def test_erros_viram_planejador_erro(resposta, erro):
    with pytest.raises(PlanejadorErro, match=erro):
        planejador([resposta]).planejar("x", "y")


def test_desiste_depois_de_duas_respostas_ruins():
    with pytest.raises(PlanejadorErro):
        planejador([ok("não sei"), ok("também não")]).planejar("x", "y")
