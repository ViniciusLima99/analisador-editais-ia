"""Extração determinística, sem IA, usada para conferir o que o modelo devolve."""

import re
from dataclasses import dataclass, field
from datetime import date

MESES = {
    "janeiro": 1, "fevereiro": 2, "março": 3, "marco": 3, "abril": 4, "maio": 5, "junho": 6,
    "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
}

RE_VALOR = re.compile(r"R\$\s*([\d]{1,3}(?:\.\d{3})*(?:,\d{2})?|\d+(?:,\d{2})?)")
RE_DATA_NUM = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
RE_DATA_EXT = re.compile(r"\b(\d{1,2})\s+de\s+([a-zç]+)\s+de\s+(\d{4})\b", re.IGNORECASE)
RE_CNPJ = re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b")

MODALIDADES = [
    ("pregao_eletronico", r"preg[aã]o\s+eletr[oô]nico"),
    ("pregao_presencial", r"preg[aã]o\s+presencial"),
    ("dialogo_competitivo", r"di[aá]logo\s+competitivo"),
    ("concorrencia", r"concorr[eê]ncia"),
    ("dispensa", r"dispensa\s+(de\s+licita[cç][aã]o|eletr[oô]nica)"),
    ("inexigibilidade", r"inexigibilidade"),
    ("leilao", r"leil[aã]o"),
    ("concurso", r"\bconcurso\b"),
]


@dataclass
class ResultadoRegras:
    valores: list[float] = field(default_factory=list)
    datas: list[date] = field(default_factory=list)
    modalidade: str | None = None
    cnpjs: list[str] = field(default_factory=list)

    @property
    def maior_valor(self) -> float | None:
        return max(self.valores) if self.valores else None


def para_float(texto: str) -> float:
    return float(texto.replace(".", "").replace(",", "."))


def extrair_valores(texto: str) -> list[float]:
    return [para_float(m.group(1)) for m in RE_VALOR.finditer(texto)]


def extrair_datas(texto: str) -> list[date]:
    datas = []
    for d, m, a in RE_DATA_NUM.findall(texto):
        try:
            datas.append(date(int(a), int(m), int(d)))
        except ValueError:
            continue
    for d, mes, a in RE_DATA_EXT.findall(texto):
        numero = MESES.get(mes.lower())
        if numero:
            try:
                datas.append(date(int(a), numero, int(d)))
            except ValueError:
                continue
    return sorted(set(datas))


def detectar_modalidade(texto: str) -> str | None:
    inicio = texto[:3000].lower()
    for nome, padrao in MODALIDADES:
        if re.search(padrao, inicio):
            return nome
    return None


def analisar(texto: str) -> ResultadoRegras:
    return ResultadoRegras(
        valores=extrair_valores(texto),
        datas=extrair_datas(texto),
        modalidade=detectar_modalidade(texto),
        cnpjs=sorted(set(RE_CNPJ.findall(texto))),
    )
