from datetime import date
from pathlib import Path

from editais_ia import regras

TEXTO = (Path(__file__).parent.parent / "exemplos" / "edital_ficticio.txt").read_text(encoding="utf-8")


def test_extrai_valores_em_reais():
    assert regras.extrair_valores(TEXTO) == [1284500.0, 185.40]


def test_valor_sem_centavos_e_sem_milhar():
    assert regras.extrair_valores("até R$ 500 por item e R$ 12.000 no total") == [500.0, 12000.0]


def test_extrai_datas_numericas_e_por_extenso():
    datas = regras.extrair_datas(TEXTO)
    assert date(2027, 1, 15) in datas
    assert date(2027, 1, 12) in datas
    assert date(2026, 12, 18) in datas


def test_ignora_data_invalida():
    assert regras.extrair_datas("em 31/02/2027") == []


def test_detecta_modalidade():
    assert regras.detectar_modalidade(TEXTO) == "pregao_eletronico"
    assert regras.detectar_modalidade("EDITAL DE CONCORRÊNCIA Nº 3/2026") == "concorrencia"
    assert regras.detectar_modalidade("aviso de dispensa eletrônica") == "dispensa"
    assert regras.detectar_modalidade("texto sem modalidade") is None


def test_resultado_completo():
    r = regras.analisar(TEXTO)
    assert r.maior_valor == 1284500.0
    assert r.cnpjs == ["00.000.000/0001-00"]
