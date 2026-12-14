# Analisador de Editais com IA

Lê um edital de licitação (PDF ou texto) e devolve as informações que uma empresa precisa para decidir se participa: órgão, modalidade, objeto, valor estimado, prazos, documentos de habilitação, exigências técnicas, pontos de atenção e um resumo.

A extração é feita por um modelo de linguagem com **saída estruturada** (JSON Schema validado com Pydantic) e depois **conferida por regras determinísticas**: valores em reais, datas e modalidade são procurados no próprio texto, e tudo o que a IA devolver e não estiver no documento é apontado para revisão humana.

**Stack:** Python · Claude API (Anthropic SDK) · Ollama · Pydantic · pypdf · pytest · GitHub Actions

## Por que a conferência

Modelos de linguagem erram números e datas com confiança. Num edital, um dígito trocado no valor ou um dia a mais no prazo muda a decisão. Por isso o resultado vem em duas camadas:

1. **IA:** interpreta o texto e preenche o esquema (o que é o objeto, quais documentos importam, o que pode eliminar o participante).
2. **Regras:** extraem com expressões regulares todos os valores em R$, datas e a modalidade declarada no cabeçalho, e comparam com a resposta da IA.

```
Conferir no edital (a IA e as regras não bateram):
  - valor_estimado: O valor informado pela IA não aparece no texto do edital. (IA: R$ 1.824.500,00 | texto: R$ 1.284.500,00, R$ 185,40)
```

## Uso

```bash
python -m venv .venv
source .venv/bin/activate      # no Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m editais_ia exemplos/edital_ficticio.txt
python -m editais_ia edital.pdf --json
python -m editais_ia edital.pdf --provedor ollama --modelo qwen2.5:7b
```

### Provedores

| Provedor | Quando usar | Configuração |
|---|---|---|
| `claude` (padrão) | Melhor qualidade, editais longos (contexto de 1 milhão de tokens) | `ant auth login` ou a variável `ANTHROPIC_API_KEY`. Modelo padrão `claude-opus-5-5`, trocável por `--modelo` ou `EDITAIS_MODELO_CLAUDE` |
| `ollama` | Rodar sem enviar o documento para fora da máquina | [Ollama](https://ollama.com) rodando localmente com um modelo baixado (`ollama pull qwen2.5:7b`). URL em `OLLAMA_URL` |

Os dois usam o mesmo esquema e as mesmas instruções. No Claude, a resposta é restrita ao esquema pela própria API (`output_config.format`). No Ollama, pelo parâmetro `format`. Recusas e respostas cortadas viram erros com mensagem clara, em vez de um JSON incompleto.

### Como biblioteca

```python
from editais_ia import analisar_arquivo
from editais_ia.provedores import Claude

analise = analisar_arquivo("edital.pdf", Claude())
print(analise.edital.valor_estimado)
for d in analise.divergencias:
    print(d.campo, d.mensagem)
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```

Os testes não chamam nenhuma API. Eles cobrem:

- extração por regras de valores (com e sem centavos), datas numéricas e por extenso, modalidade e CNPJ;
- conferência entre IA e regras: valor trocado, modalidade diferente, data inexistente no texto;
- montagem do pedido ao Claude (saída estruturada, modelo, fallback) com um cliente falso;
- tratamento de recusa, resposta cortada e JSON fora do esquema;
- esquema JSON fechado (`additionalProperties: false`), exigido pela saída estruturada.

O arquivo `exemplos/edital_ficticio.txt` é um edital inventado, usado nos testes.

## Estrutura

```
editais_ia/
  modelos.py       esquema do edital (Pydantic)
  provedores.py    Claude e Ollama, instruções e validação da resposta
  regras.py        extração determinística de valores, datas e modalidade
  analisador.py    leitura de PDF/TXT e conferência entre IA e regras
  __main__.py      linha de comando
tests/             testes com pytest
exemplos/          edital fictício
```
