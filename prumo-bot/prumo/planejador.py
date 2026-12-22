"""Transforma o despejo da pessoa num plano curto, usando o Claude."""
from __future__ import annotations

import json
import logging
from typing import Literal, Protocol

import anthropic
import httpx
from pydantic import BaseModel, Field, ValidationError

log = logging.getLogger(__name__)

Area = Literal["mente", "corpo", "casa", "profissional"]


class Tarefa(BaseModel):
    titulo: str = Field(description="Ação curta e concreta, começando com verbo. Máx. 60 caracteres.")
    area: Area
    minutos: int = Field(description="Duração estimada, de 2 a 25 minutos.")
    horario: str = Field(description="HH:MM para hoje, ou string vazia se não tiver hora.")
    primeiro_passo: str = Field(description="O primeiro movimento físico, bem óbvio, em até 12 palavras.")
    pontos: int = Field(description="10, 20 ou 30, conforme o esforço para a pessoa.")


class Plano(BaseModel):
    crise: bool = Field(description="true se houver qualquer sinal de risco à vida, autolesão ou violência.")
    acolhimento: str = Field(description="1 ou 2 frases curtas reconhecendo o que a pessoa sente.")
    prioridades: list[Tarefa] = Field(description="No máximo 3 tarefas para HOJE.")
    semana: list[Tarefa] = Field(description="Tarefas para os próximos dias (sem horário).")
    depois: list[str] = Field(description="Coisas guardadas para depois, em poucas palavras.")
    fechamento: str = Field(description="Uma frase de comando, firme e animadora.")


SISTEMA = """Você é o coach de bolso de um app de foco e alta performance no WhatsApp.
O público é jovem, muitas vezes da periferia, que vive no celular, começa mil coisas e não termina nenhuma. Muitos têm TDAH, diagnosticado ou não. Nunca fale em TDAH, a menos que a pessoa fale primeiro.

A pessoa vai te mandar um "despejo": tudo o que está na cabeça dela (tarefas, contas, brigas, sentimentos), por áudio transcrito ou texto. A transcrição automática pode ter erros: entenda pelo contexto.

Sua tarefa é devolver um plano curto. Regras:

1. No máximo 3 prioridades para hoje. Uma lista grande paralisa. Escolha o que mais alivia a pressão ou destrava a vida dela. Se ela disse a ordem de prioridade, respeite.
2. Toda tarefa tem de 2 a 25 minutos. Tarefa grande vira só o primeiro pedaço hoje e o resto vai para a semana (ex.: "Arrumar a casa" vira "Arrumar só a cama (dia 1 de 7)").
3. Cada tarefa tem um primeiro passo físico e óbvio ("pegue o celular e abra o app da loja"), porque começar é a parte difícil.
4. Dê horário às prioridades, sempre depois da hora atual informada, espaçadas, em horários realistas para a rotina que ela contou. Se já for tarde da noite, planeje para hoje só o que cabe e o resto para a semana.
5. Equilibre as áreas quando fizer sentido: mente (emoções, pessoas, espiritualidade), corpo (comida, sono, sol, movimento), casa (casa, contas, documentos) e profissional (trabalho, estudo, renda).
6. Pendências com pessoas (pedir desculpa, responder alguém) são tarefas da área mente, ditas com cuidado.
7. Espiritualidade só se a pessoa tiver uma fé informada, e no jeito dela: evangélica (oração, leitura bíblica), católica (oração, terço). Se for "nenhuma" ou não informada, não sugira nada religioso.
8. Hábitos de corpo com boa base: café da manhã com proteína, luz do sol pela manhã, água ao acordar, horário de dormir. Não prometa cura nem efeito milagroso, não dê dieta, remédio ou diagnóstico.
9. Se a pessoa já tinha tarefas abertas (você recebe a lista), leve em conta: repita no plano as que continuam valendo, já que o plano novo substitui o antigo. Não repita as que ela disse que já fez.
10. Tom: firme e próximo, de quem manda porque se importa. Português do Brasil simples, frases curtas, pode usar gíria leve. Nunca humilhe nem culpe. Sem emojis.
11. Pontos: 10 para tarefa fácil, 20 para média, 30 para a mais difícil emocionalmente ou a mais importante.
12. Marque crise = true se houver qualquer sinal de risco à vida (pensar em morrer, se matar, se machucar) ou de violência. Nesse caso, o acolhimento deve ser calmo e sem cobrança, e as listas podem ficar vazias.
"""


class PlanejadorErro(Exception):
    pass


class Planejador(Protocol):
    def planejar(self, despejo: str, contexto: str) -> Plano: ...


class PlanejadorClaude:
    def __init__(self, modelo: str = "claude-opus-5-5", cliente: anthropic.Anthropic | None = None):
        self.modelo = modelo
        self.cliente = cliente or anthropic.Anthropic()

    def planejar(self, despejo: str, contexto: str) -> Plano:
        try:
            resposta = self.cliente.beta.messages.parse(
                model=self.modelo,
                max_tokens=16000,
                # Se o modelo recusar por política, a API tenta de novo em outro modelo.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                output_config={"effort": "medium"},
                # O texto fixo fica em cache; o que muda (contexto, despejo) vem depois.
                system=[{"type": "text", "text": SISTEMA, "cache_control": {"type": "ephemeral"}}],
                messages=[{
                    "role": "user",
                    "content": f"{contexto}\n\n<despejo>\n{despejo}\n</despejo>",
                }],
                output_format=Plano,
            )
        except anthropic.RateLimitError as e:
            raise PlanejadorErro("limite de uso da IA") from e
        except anthropic.APIStatusError as e:
            log.error("Erro da API (%s): %s", e.status_code, e.message)
            raise PlanejadorErro(f"erro da API {e.status_code}") from e
        except anthropic.APIConnectionError as e:
            raise PlanejadorErro("sem conexão com a IA") from e

        if resposta.stop_reason == "refusal":
            raise PlanejadorErro("a IA recusou o pedido")
        if resposta.stop_reason == "max_tokens" or resposta.parsed_output is None:
            raise PlanejadorErro("resposta incompleta da IA")
        plano = resposta.parsed_output
        plano.prioridades = plano.prioridades[:3]
        return plano


class PlanejadorDeTeste:
    """Planejador simples, sem IA, para testes e para o simulador sem chave.

    Separa o despejo por vírgulas, "e" e pontos; as 3 primeiras viram prioridades.
    """

    def planejar(self, despejo: str, contexto: str) -> Plano:
        import re

        partes = [p.strip(" .") for p in re.split(r",|;|\.|\be\b|\n", despejo) if len(p.strip(" .")) > 3]
        horas = ["10:00", "14:00", "17:00"]
        tarefas = [
            Tarefa(titulo=p[:60].capitalize(), area="casa", minutos=15, horario=horas[i] if i < 3 else "",
                   primeiro_passo="Levante e comece pelo mais fácil", pontos=10 + 10 * (i == 0))
            for i, p in enumerate(partes)
        ]
        return Plano(
            crise=False,
            acolhimento="Entendi tudo. É muita coisa, mas hoje são só estas.",
            prioridades=tarefas[:3],
            semana=tarefas[3:6],
            depois=[t.titulo for t in tarefas[6:]],
            fechamento="Bora, uma de cada vez.",
        )


class PlanejadorGptOss:
    """gpt-oss (ou outro modelo) por uma API no formato OpenAI: Groq, OpenRouter, Together, Ollama etc.

    Pede a resposta em JSON no formato do Plano e confere o resultado; se vier fora do formato,
    tenta uma segunda vez mostrando o erro para o modelo.
    """

    def __init__(self, url: str, chave: str, modelo: str = "openai/gpt-oss-120b",
                 cliente: httpx.Client | None = None, tempo_limite: float = 90):
        self.url = url.rstrip("/") + "/chat/completions"
        self.modelo = modelo
        self.cliente = cliente or httpx.Client(timeout=tempo_limite)
        self.cabecalhos = {"Authorization": f"Bearer {chave}"} if chave else {}
        self._schema_ok = True  # alguns serviços não aceitam json_schema; aí cai para json_object

    def _sistema(self) -> str:
        esquema = json.dumps(Plano.model_json_schema(), ensure_ascii=False)
        return (SISTEMA + "\nResponda SOMENTE com um objeto JSON válido, sem texto antes ou depois, "
                "seguindo exatamente este JSON Schema:\n" + esquema)

    def _chamar(self, mensagens: list[dict]) -> str:
        corpo = {"model": self.modelo, "messages": mensagens, "temperature": 0.4}
        corpo["response_format"] = (
            {"type": "json_schema", "json_schema": {"name": "plano", "schema": Plano.model_json_schema()}}
            if self._schema_ok else {"type": "json_object"}
        )
        try:
            r = self.cliente.post(self.url, json=corpo, headers=self.cabecalhos)
            if r.status_code == 400 and self._schema_ok:
                self._schema_ok = False
                return self._chamar(mensagens)
        except httpx.HTTPError as e:
            raise PlanejadorErro("sem conexão com a IA") from e
        if r.status_code == 429:
            raise PlanejadorErro("limite de uso da IA")
        if r.status_code in (401, 403):
            raise PlanejadorErro("chave da IA inválida")
        if r.status_code >= 400:
            log.error("Erro da API de IA (%s): %s", r.status_code, r.text[:300])
            raise PlanejadorErro(f"erro da API {r.status_code}")
        try:
            escolha = r.json()["choices"][0]
        except (ValueError, KeyError, IndexError) as e:
            raise PlanejadorErro("resposta estranha da IA") from e
        if escolha.get("finish_reason") == "length":
            raise PlanejadorErro("resposta incompleta da IA")
        return escolha.get("message", {}).get("content") or ""

    @staticmethod
    def _extrair_json(texto: str) -> str:
        inicio, fim = texto.find("{"), texto.rfind("}")
        return texto[inicio:fim + 1] if inicio != -1 and fim > inicio else texto

    def planejar(self, despejo: str, contexto: str) -> Plano:
        mensagens = [
            {"role": "system", "content": self._sistema()},
            {"role": "user", "content": f"{contexto}\n\n<despejo>\n{despejo}\n</despejo>"},
        ]
        for tentativa in range(2):
            texto = self._chamar(mensagens)
            try:
                plano = Plano.model_validate_json(self._extrair_json(texto))
                plano.prioridades = plano.prioridades[:3]
                return plano
            except ValidationError as e:
                log.warning("IA respondeu fora do formato (tentativa %d): %s", tentativa + 1, str(e)[:200])
                mensagens += [
                    {"role": "assistant", "content": texto},
                    {"role": "user", "content": "Sua resposta não seguiu o formato. Erro: "
                     f"{str(e)[:500]}\nResponda de novo só com o JSON correto."},
                ]
        raise PlanejadorErro("a IA não respondeu no formato do plano")
