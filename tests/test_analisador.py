import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from editais_ia import analisar_texto
from editais_ia.__main__ import formatar
from editais_ia.modelos import Edital
from editais_ia.provedores import Claude, ErroDeExtracao, esquema_json

TEXTO = (Path(__file__).parent.parent / "exemplos" / "edital_ficticio.txt").read_text(encoding="utf-8")

RESPOSTA_CORRETA = {
    "orgao": "Prefeitura Municipal de Santa Aurora",
    "numero": "Pregão Eletrônico nº 045/2026",
    "modalidade": "pregao_eletronico",
    "objeto": "Manutenção preventiva e corretiva da iluminação pública com fornecimento de materiais.",
    "valor_estimado": 1284500.0,
    "criterio_julgamento": "Menor preço global",
    "prazos": [
        {"descricao": "Limite para envio das propostas", "data": "2027-01-15", "hora": "09:00"},
        {"descricao": "Pedidos de esclarecimento", "data": "2027-01-12", "hora": None},
    ],
    "documentos_habilitacao": ["CND federal", "CRF do FGTS", "CNDT", "Certidão de falência", "Balanço patrimonial"],
    "exigencias_tecnicas": ["Registro no CREA", "Atestado de 3.000 pontos", "Engenheiro eletricista"],
    "pontos_de_atencao": ["Garantia de 5%", "Consórcio vedado"],
    "resumo": "Pregão eletrônico para manutenção da iluminação pública por 12 meses.",
}


class ProvedorFalso:
    nome = "falso"
    modelo = "teste"

    def __init__(self, resposta):
        self.resposta = resposta

    def extrair(self, texto):
        return Edital.model_validate(self.resposta)


def test_analise_sem_divergencias():
    analise = analisar_texto(TEXTO, ProvedorFalso(RESPOSTA_CORRETA))
    assert analise.edital.valor_estimado == 1284500.0
    assert analise.divergencias == []


def test_aponta_valor_que_nao_esta_no_texto():
    resposta = {**RESPOSTA_CORRETA, "valor_estimado": 1824500.0}
    divergencias = analisar_texto(TEXTO, ProvedorFalso(resposta)).divergencias
    assert [d.campo for d in divergencias] == ["valor_estimado"]


def test_aponta_modalidade_e_data_divergentes():
    resposta = {
        **RESPOSTA_CORRETA,
        "modalidade": "concorrencia",
        "prazos": [{"descricao": "Abertura", "data": "2027-01-16", "hora": None}],
    }
    campos = sorted(d.campo for d in analisar_texto(TEXTO, ProvedorFalso(resposta)).divergencias)
    assert campos == ["modalidade", "prazos"]


def test_valor_nulo_nao_gera_divergencia():
    resposta = {**RESPOSTA_CORRETA, "valor_estimado": None}
    assert analisar_texto(TEXTO, ProvedorFalso(resposta)).divergencias == []


def test_texto_vazio():
    with pytest.raises(ValueError):
        analisar_texto("   ", ProvedorFalso(RESPOSTA_CORRETA))


def test_esquema_fechado_para_saida_estruturada():
    schema = esquema_json()
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(Edital.model_fields)
    prazo = schema["$defs"]["Prazo"]
    assert prazo["additionalProperties"] is False
    assert "default" not in json.dumps(schema)


def resposta_claude(texto, stop_reason="end_turn"):
    return SimpleNamespace(stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=texto)])


class ClienteFalso:
    def __init__(self, resposta):
        self.chamadas = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))
        self.resposta = resposta

    def _create(self, **kwargs):
        self.chamadas.append(kwargs)
        return self.resposta


def test_claude_monta_pedido_com_saida_estruturada():
    cliente = ClienteFalso(resposta_claude(json.dumps(RESPOSTA_CORRETA)))
    edital = Claude(client=cliente).extrair(TEXTO)

    pedido = cliente.chamadas[0]
    assert pedido["model"] == "claude-opus-5-5"
    assert pedido["output_config"]["format"]["type"] == "json_schema"
    assert pedido["fallbacks"] == "default"
    assert edital.orgao == "Prefeitura Municipal de Santa Aurora"


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_claude_trata_parada_inesperada(stop_reason):
    cliente = ClienteFalso(resposta_claude("{}", stop_reason))
    with pytest.raises(ErroDeExtracao):
        Claude(client=cliente).extrair(TEXTO)


def test_claude_resposta_invalida():
    cliente = ClienteFalso(resposta_claude('{"orgao": "X"}'))
    with pytest.raises(ErroDeExtracao):
        Claude(client=cliente).extrair(TEXTO)


def test_formatacao_em_texto():
    saida = formatar(analisar_texto(TEXTO, ProvedorFalso(RESPOSTA_CORRETA)))
    assert "R$ 1.284.500,00" in saida
    assert "Pontos de atenção" in saida
