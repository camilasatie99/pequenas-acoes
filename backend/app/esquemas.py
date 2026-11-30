"""Validação dos dados que chegam na API (Pydantic)."""
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
AVATARES = {"🦊", "🐼", "🦁", "🐸", "🐙", "🦄", "🐢", "🐝"}


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True)


def _email(valor: str) -> str:
    valor = valor.lower()
    if not EMAIL.match(valor):
        raise ValueError("Digite um e-mail válido.")
    return valor


class Cadastro(Base):
    nome: str = Field(min_length=2, max_length=60)
    email: str = Field(max_length=120)
    senha: str = Field(min_length=8, max_length=128)
    pin: str

    _email = field_validator("email")(_email)

    @field_validator("pin")
    @classmethod
    def _pin(cls, valor: str) -> str:
        if not re.fullmatch(r"\d{4}", valor):
            raise ValueError("O PIN precisa ter 4 números.")
        return valor


class Login(Base):
    email: str
    senha: str

    _email = field_validator("email")(_email)


class NovaCrianca(Base):
    nome: str = Field(min_length=2, max_length=20)
    avatar: str

    @field_validator("avatar")
    @classmethod
    def _avatar(cls, valor: str) -> str:
        if valor not in AVATARES:
            raise ValueError("Escolha um dos bichinhos da lista.")
        return valor


class NovaConclusao(Base):
    missao_id: str = Field(alias="missaoId")


class Decisao(Base):
    aprovar: bool
    pin: str


class NovoResgate(Base):
    premio_id: str = Field(alias="premioId")


class NovaDoacao(Base):
    nome: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=120)
    item: str = Field(min_length=2, max_length=120)
    quantidade: int = Field(ge=1, le=500)
    mensagem: str | None = Field(default=None, max_length=500)

    _email = field_validator("email")(_email)


class DecisaoDoacao(Base):
    aprovar: bool
    premio_id: str | None = Field(default=None, alias="premioId")


class PerguntaAssistente(Base):
    pergunta: str = Field(min_length=3, max_length=500)
