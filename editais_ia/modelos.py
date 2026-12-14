from typing import Literal

from pydantic import BaseModel, Field

Modalidade = Literal[
    "pregao_eletronico",
    "pregao_presencial",
    "concorrencia",
    "concurso",
    "leilao",
    "dialogo_competitivo",
    "dispensa",
    "inexigibilidade",
    "outra",
]


class Prazo(BaseModel):
    descricao: str = Field(description="O que acontece nessa data, por exemplo 'abertura das propostas'")
    data: str = Field(description="Data no formato AAAA-MM-DD")
    hora: str | None = Field(default=None, description="Hora no formato HH:MM, se informada")


class Edital(BaseModel):
    orgao: str = Field(description="Órgão ou entidade que publica o edital")
    numero: str | None = Field(default=None, description="Número do edital ou do processo, como aparece no texto")
    modalidade: Modalidade
    objeto: str = Field(description="O que está sendo contratado, em uma ou duas frases")
    valor_estimado: float | None = Field(
        default=None, description="Valor total estimado em reais, sem símbolo; null se o edital não informar ou for sigiloso"
    )
    criterio_julgamento: str | None = Field(default=None, description="Por exemplo: menor preço, técnica e preço")
    prazos: list[Prazo] = Field(default_factory=list)
    documentos_habilitacao: list[str] = Field(
        default_factory=list, description="Documentos exigidos para habilitação, um por item"
    )
    exigencias_tecnicas: list[str] = Field(
        default_factory=list, description="Atestados, registros ou qualificações técnicas exigidas"
    )
    pontos_de_atencao: list[str] = Field(
        default_factory=list,
        description="Riscos ou exigências que podem eliminar um participante: garantia, visita técnica obrigatória, prazos curtos",
    )
    resumo: str = Field(description="Resumo em até 5 frases, em português, para quem decide se vai participar")


class Divergencia(BaseModel):
    campo: str
    ia: str
    regras: str
    mensagem: str


class Analise(BaseModel):
    edital: Edital
    provedor: str
    modelo: str
    divergencias: list[Divergencia] = Field(default_factory=list)
