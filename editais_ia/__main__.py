import argparse
import sys

from .analisador import analisar_arquivo, reais
from .modelos import Analise
from .provedores import Claude, ErroDeExtracao, Ollama


def formatar(analise: Analise) -> str:
    e = analise.edital
    linhas = [
        f"{e.orgao}" + (f" | {e.numero}" if e.numero else ""),
        f"Modalidade: {e.modalidade.replace('_', ' ')}",
        f"Objeto: {e.objeto}",
        "Valor estimado: " + (reais(e.valor_estimado) if e.valor_estimado is not None else "não informado"),
    ]
    if e.criterio_julgamento:
        linhas.append(f"Critério: {e.criterio_julgamento}")
    if e.prazos:
        linhas.append("\nPrazos:")
        linhas += [f"  - {p.data}{' ' + p.hora if p.hora else ''}: {p.descricao}" for p in e.prazos]
    for titulo, itens in [
        ("Documentos de habilitação", e.documentos_habilitacao),
        ("Exigências técnicas", e.exigencias_tecnicas),
        ("Pontos de atenção", e.pontos_de_atencao),
    ]:
        if itens:
            linhas.append(f"\n{titulo}:")
            linhas += [f"  - {item}" for item in itens]
    linhas.append(f"\nResumo: {e.resumo}")
    if analise.divergencias:
        linhas.append("\nConferir no edital (a IA e as regras não bateram):")
        linhas += [f"  - {d.campo}: {d.mensagem} (IA: {d.ia} | texto: {d.regras})" for d in analise.divergencias]
    linhas.append(f"\n[{analise.provedor} · {analise.modelo}]")
    return "\n".join(linhas)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="editais_ia", description="Extrai as informações principais de um edital de licitação.")
    parser.add_argument("arquivo", help="PDF ou TXT do edital")
    parser.add_argument("--provedor", choices=["claude", "ollama"], default="claude")
    parser.add_argument("--modelo", help="Modelo a usar (padrão: claude-opus-5-5 ou qwen2.5:7b)")
    parser.add_argument("--json", action="store_true", help="Imprime o resultado em JSON")
    args = parser.parse_args(argv)

    provedor = Claude(args.modelo) if args.provedor == "claude" else Ollama(args.modelo)
    try:
        analise = analisar_arquivo(args.arquivo, provedor)
    except (ErroDeExtracao, ValueError, FileNotFoundError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    print(analise.model_dump_json(indent=2) if args.json else formatar(analise))
    return 0


if __name__ == "__main__":
    sys.exit(main())
