"""Clientes dos modelos de linguagem (LLM).

Cada provedor guarda o histórico da conversa no formato nativo da sua API e devolve uma `Resposta` neutra.
Assim o laço do agente (agente.py) não depende de qual modelo está do outro lado.

Os clientes usam só a biblioteca padrão (urllib), sem SDK: menos dependências para instalar e auditar.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field


class ProvedorIndisponivel(Exception):
    """O modelo não respondeu (rede, chave inválida, limite do provedor)."""


@dataclass
class Chamada:
    id: str
    nome: str
    argumentos: dict


@dataclass
class Resposta:
    texto: str = ""
    chamadas: list[Chamada] = field(default_factory=list)
    tokens_entrada: int = 0
    tokens_saida: int = 0


def _post(url: str, cabecalhos: dict, corpo: dict, tempo: int) -> dict:
    pedido = urllib.request.Request(
        url, data=json.dumps(corpo).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json", **cabecalhos},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=tempo) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detalhe = e.read().decode("utf-8", "replace")[:300]
        raise ProvedorIndisponivel(f"HTTP {e.code}: {detalhe}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise ProvedorIndisponivel(str(e)) from e


class ProvedorAnthropic:
    """API Messages da Anthropic (modelos Claude), com tool use."""

    nome = "anthropic"
    URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, chave: str, modelo: str = "claude-haiku-4-5-20251001", tempo: int = 30):
        self.chave, self.modelo, self.tempo = chave, modelo, tempo
        self.historico: list[dict] = []

    def iniciar(self, sistema: str, ferramentas: list[dict], pergunta: str) -> Resposta:
        self.sistema = sistema
        self.ferramentas = [
            {"name": f["nome"], "description": f["descricao"], "input_schema": f["parametros"]} for f in ferramentas
        ]
        self.historico = [{"role": "user", "content": pergunta}]
        return self._chamar()

    def continuar(self, resultados: list[tuple[Chamada, dict]]) -> Resposta:
        self.historico.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": c.id, "content": json.dumps(r, ensure_ascii=False)}
            for c, r in resultados
        ]})
        return self._chamar()

    def _chamar(self) -> Resposta:
        dados = _post(self.URL, {"x-api-key": self.chave, "anthropic-version": "2023-06-01"}, {
            "model": self.modelo, "max_tokens": 1024, "system": self.sistema,
            "tools": self.ferramentas, "messages": self.historico,
        }, self.tempo)
        self.historico.append({"role": "assistant", "content": dados.get("content", [])})
        resposta = Resposta(
            tokens_entrada=dados.get("usage", {}).get("input_tokens", 0),
            tokens_saida=dados.get("usage", {}).get("output_tokens", 0),
        )
        for bloco in dados.get("content", []):
            if bloco.get("type") == "text":
                resposta.texto += bloco.get("text", "")
            elif bloco.get("type") == "tool_use":
                resposta.chamadas.append(Chamada(bloco["id"], bloco["name"], bloco.get("input") or {}))
        return resposta


class ProvedorGemini:
    """API Gemini do Google (generateContent), com function calling. Tem camada gratuita no Google AI Studio."""

    nome = "gemini"
    URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"

    def __init__(self, chave: str, modelo: str = "gemini-2.5-flash", tempo: int = 30):
        self.chave, self.modelo, self.tempo = chave, modelo, tempo
        self.historico: list[dict] = []

    def iniciar(self, sistema: str, ferramentas: list[dict], pergunta: str) -> Resposta:
        self.sistema = sistema
        self.ferramentas = [{"functionDeclarations": [
            {"name": f["nome"], "description": f["descricao"], "parameters": f["parametros"]} for f in ferramentas
        ]}]
        self.historico = [{"role": "user", "parts": [{"text": pergunta}]}]
        return self._chamar()

    def continuar(self, resultados: list[tuple[Chamada, dict]]) -> Resposta:
        self.historico.append({"role": "user", "parts": [
            {"functionResponse": {"name": c.nome, "response": r}} for c, r in resultados
        ]})
        return self._chamar()

    def _chamar(self) -> Resposta:
        dados = _post(self.URL.format(modelo=self.modelo), {"x-goog-api-key": self.chave}, {
            "systemInstruction": {"parts": [{"text": self.sistema}]},
            "contents": self.historico, "tools": self.ferramentas,
        }, self.tempo)
        candidatos = dados.get("candidates") or []
        conteudo = candidatos[0].get("content", {}) if candidatos else {}
        self.historico.append({"role": "model", "parts": conteudo.get("parts", [])})
        uso = dados.get("usageMetadata", {})
        resposta = Resposta(tokens_entrada=uso.get("promptTokenCount", 0), tokens_saida=uso.get("candidatesTokenCount", 0))
        for i, parte in enumerate(conteudo.get("parts", [])):
            if "text" in parte:
                resposta.texto += parte["text"]
            elif "functionCall" in parte:
                chamada = parte["functionCall"]
                resposta.chamadas.append(Chamada(f"g{len(self.historico)}-{i}", chamada["name"], chamada.get("args") or {}))
        return resposta


class ProvedorRoteirizado:
    """Provedor falso para testes e avaliações: devolve respostas prontas, na ordem, e guarda o que recebeu.

    Cada item do roteiro é uma `Resposta` ou uma função que recebe os últimos resultados e devolve uma `Resposta`.
    """

    nome = "roteiro"
    modelo = "roteiro"

    def __init__(self, roteiro: list):
        self.roteiro = list(roteiro)
        self.recebido: list = []

    def iniciar(self, sistema, ferramentas, pergunta):
        self.recebido.append({"sistema": sistema, "ferramentas": ferramentas, "pergunta": pergunta})
        return self._proxima(None)

    def continuar(self, resultados):
        self.recebido.append({"resultados": [(c.nome, r) for c, r in resultados]})
        return self._proxima(resultados)

    def _proxima(self, resultados):
        if not self.roteiro:
            return Resposta(texto="(fim do roteiro)")
        item = self.roteiro.pop(0)
        return item(resultados) if callable(item) else item


def criar_provedor(config: dict):
    """Monta o provedor a partir da configuração. Devolve None quando o assistente está desligado."""
    fabrica = config.get("IA_FABRICA")  # usado pelos testes para injetar um provedor falso
    if fabrica:
        return fabrica()
    provedor, chave = (config.get("IA_PROVEDOR") or "").lower(), config.get("IA_CHAVE")
    if not chave or provedor not in ("anthropic", "gemini"):
        return None
    classe = ProvedorAnthropic if provedor == "anthropic" else ProvedorGemini
    modelo = config.get("IA_MODELO")
    return classe(chave, modelo) if modelo else classe(chave)
