import json
import os
import urllib.error
import urllib.request
from typing import Protocol

from pydantic import ValidationError

from .modelos import Edital

INSTRUCOES = """Você analisa editais de licitações públicas brasileiras para empresas que decidem se vão participar.

Extraia as informações do edital abaixo seguindo exatamente o esquema JSON pedido.
- Use apenas o que está no texto. Se uma informação não aparecer, use null ou lista vazia; não invente.
- Valores em reais como número (1.250.000,00 vira 1250000.0). Se houver vários lotes, use o valor total.
- Datas no formato AAAA-MM-DD e horas no formato HH:MM.
- Em pontos_de_atencao, liste o que pode eliminar ou prejudicar um participante.
- O resumo deve ser em português, objetivo, em até 5 frases."""


class ErroDeExtracao(Exception):
    pass


class Provedor(Protocol):
    nome: str
    modelo: str

    def extrair(self, texto: str) -> Edital: ...


def esquema_json() -> dict:
    schema = Edital.model_json_schema()

    def fechar(no):
        if isinstance(no, dict):
            no.pop("default", None)
            if no.get("type") == "object":
                no["additionalProperties"] = False
                no["required"] = list(no.get("properties", {}))
            for valor in no.values():
                fechar(valor)
        elif isinstance(no, list):
            for item in no:
                fechar(item)

    fechar(schema)
    return schema


def validar(conteudo: str) -> Edital:
    try:
        return Edital.model_validate_json(conteudo)
    except ValidationError as erro:
        raise ErroDeExtracao(f"Resposta fora do formato esperado: {erro}") from erro


class Claude:
    nome = "claude"

    def __init__(self, modelo: str | None = None, esforco: str = "medium", client=None):
        import anthropic

        self.modelo = modelo or os.getenv("EDITAIS_MODELO_CLAUDE", "claude-opus-5-5")
        self.esforco = esforco
        self.client = client or anthropic.Anthropic()

    def extrair(self, texto: str) -> Edital:
        resposta = self.client.beta.messages.create(
            model=self.modelo,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=INSTRUCOES,
            messages=[{"role": "user", "content": f"<edital>\n{texto}\n</edital>"}],
            output_config={
                "effort": self.esforco,
                "format": {"type": "json_schema", "schema": esquema_json()},
            },
        )

        if resposta.stop_reason == "refusal":
            raise ErroDeExtracao("O modelo recusou a análise deste documento.")
        if resposta.stop_reason == "max_tokens":
            raise ErroDeExtracao("A resposta foi cortada por limite de tamanho.")

        texto_resposta = "".join(b.text for b in resposta.content if b.type == "text")
        return validar(texto_resposta)


class Ollama:
    nome = "ollama"

    def __init__(self, modelo: str | None = None, url: str | None = None, contexto: int = 16384):
        self.modelo = modelo or os.getenv("EDITAIS_MODELO_OLLAMA", "qwen2.5:7b")
        self.url = (url or os.getenv("OLLAMA_URL", "http://localhost:11434")).rstrip("/")
        self.contexto = contexto

    def extrair(self, texto: str) -> Edital:
        corpo = {
            "model": self.modelo,
            "stream": False,
            "format": esquema_json(),
            "options": {"temperature": 0, "num_ctx": self.contexto},
            "messages": [
                {"role": "system", "content": INSTRUCOES},
                {"role": "user", "content": f"<edital>\n{texto}\n</edital>"},
            ],
        }
        pedido = urllib.request.Request(
            f"{self.url}/api/chat",
            data=json.dumps(corpo).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(pedido, timeout=600) as r:
                dados = json.load(r)
        except urllib.error.URLError as erro:
            raise ErroDeExtracao(f"Não foi possível falar com o Ollama em {self.url}: {erro}") from erro
        return validar(dados["message"]["content"])
