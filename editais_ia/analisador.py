from datetime import date
from pathlib import Path

from . import regras
from .modelos import Analise, Divergencia, Edital
from .provedores import Provedor

TOLERANCIA_VALOR = 0.01


def reais(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ler_documento(caminho: str | Path) -> str:
    caminho = Path(caminho)
    if caminho.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        paginas = [pagina.extract_text() or "" for pagina in PdfReader(caminho).pages]
        texto = "\n".join(paginas)
        if not texto.strip():
            raise ValueError("O PDF não tem texto selecionável (provavelmente é uma imagem escaneada).")
        return texto
    return caminho.read_text(encoding="utf-8")


def conferir(edital: Edital, texto: str) -> list[Divergencia]:
    achados = regras.analisar(texto)
    divergencias = []

    if edital.valor_estimado is not None:
        if not any(abs(v - edital.valor_estimado) <= TOLERANCIA_VALOR * max(v, 1) for v in achados.valores):
            divergencias.append(Divergencia(
                campo="valor_estimado",
                ia=reais(edital.valor_estimado),
                regras=", ".join(reais(v) for v in achados.valores) or "nenhum valor em R$ no texto",
                mensagem="O valor informado pela IA não aparece no texto do edital.",
            ))

    if achados.modalidade and achados.modalidade != edital.modalidade:
        divergencias.append(Divergencia(
            campo="modalidade",
            ia=edital.modalidade,
            regras=achados.modalidade,
            mensagem="A modalidade escrita no início do edital é diferente da extraída pela IA.",
        ))

    datas_texto = set(achados.datas)
    for prazo in edital.prazos:
        try:
            data_ia = date.fromisoformat(prazo.data)
        except ValueError:
            divergencias.append(Divergencia(
                campo="prazos", ia=prazo.data, regras="-", mensagem=f"Data inválida em '{prazo.descricao}'."
            ))
            continue
        if data_ia not in datas_texto:
            divergencias.append(Divergencia(
                campo="prazos",
                ia=f"{prazo.descricao}: {prazo.data}",
                regras="data não encontrada no texto",
                mensagem="Confira esta data no edital original.",
            ))

    return divergencias


def analisar_texto(texto: str, provedor: Provedor) -> Analise:
    if not texto.strip():
        raise ValueError("O documento está vazio.")
    edital = provedor.extrair(texto)
    return Analise(edital=edital, provedor=provedor.nome, modelo=provedor.modelo, divergencias=conferir(edital, texto))


def analisar_arquivo(caminho: str | Path, provedor: Provedor) -> Analise:
    return analisar_texto(ler_documento(caminho), provedor)
