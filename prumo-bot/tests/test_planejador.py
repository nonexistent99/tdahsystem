import json

import anthropic
import httpx2
import pytest

from prumo.planejador import PlanejadorClaude, PlanejadorErro

PLANO = {"crise": False, "acolhimento": "Pesado, mas dá.",
         "prioridades": [{"titulo": f"T{i}", "area": "casa", "minutos": 10, "horario": "", "primeiro_passo": "x",
                          "pontos": 10} for i in range(5)],
         "semana": [], "depois": [], "fechamento": "Bora."}


def cliente(stop_reason="end_turn", status=200, enviado=None):
    def h(req):
        if enviado is not None:
            enviado.append(json.loads(req.content))
        if status != 200:
            return httpx2.Response(status, json={"type": "error", "error": {"type": "api_error", "message": "x"}})
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": [{"type": "text", "text": json.dumps(PLANO)}] if stop_reason != "refusal" else [],
            "stop_reason": stop_reason, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}})
    return anthropic.Anthropic(api_key="teste", max_retries=0, http_client=httpx2.Client(transport=httpx2.MockTransport(h)))


def test_pedido_e_resposta():
    enviado = []
    plano = PlanejadorClaude(cliente=cliente(enviado=enviado)).planejar("despejo", "Nome: Rafa")
    assert len(plano.prioridades) == 3
    corpo = enviado[0]
    assert corpo["model"] == "claude-opus-5-5" and corpo["fallbacks"] == "default"
    assert corpo["output_config"]["format"]["type"] == "json_schema"
    assert "<despejo>\ndespejo\n</despejo>" in corpo["messages"][0]["content"]


def test_recusa_vira_erro():
    with pytest.raises(PlanejadorErro):
        PlanejadorClaude(cliente=cliente(stop_reason="refusal")).planejar("x", "y")


def test_erro_da_api_vira_erro():
    with pytest.raises(PlanejadorErro):
        PlanejadorClaude(cliente=cliente(status=500)).planejar("x", "y")
