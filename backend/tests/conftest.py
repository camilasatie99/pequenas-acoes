from datetime import datetime, timedelta, timezone

import pytest

from app import create_app

FUSO = timezone(timedelta(hours=-3))


class Relogio:
    """Relógio controlado pelos testes, para simular dias diferentes."""

    def __init__(self):
        self.agora = datetime(2026, 11, 23, 10, 0, tzinfo=FUSO)

    def __call__(self):
        return self.agora

    def avancar(self, dias=1):
        self.agora += timedelta(days=dias)


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def app(tmp_path, relogio):
    return create_app({
        "TESTING": True,
        "BANCO": str(tmp_path / "teste.db"),
        "SEGREDO_JWT": "segredo-de-teste-com-mais-de-32-caracteres",
        "RELOGIO": relogio,
        "ADMIN_EMAIL": "equipe@pequenasacoes.org",
        "ADMIN_SENHA": "senha-da-equipe",
        "SORTEIO_CODIGO": lambda letras: letras[0],
    })


@pytest.fixture
def cliente(app):
    return app.test_client()


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def familia(cliente):
    """Responsável cadastrado com uma criança. Devolve (cabeçalhos, id da criança)."""
    r = cliente.post("/api/auth/cadastro", json={"nome": "Maria", "email": "maria@exemplo.com", "senha": "senha-forte-1", "pin": "1234"})
    cab = auth(r.get_json()["token"])
    crianca = cliente.post("/api/criancas", json={"nome": "Ana", "avatar": "🦊"}, headers=cab).get_json()
    return cab, crianca["id"]


@pytest.fixture
def admin(cliente):
    r = cliente.post("/api/auth/login", json={"email": "equipe@pequenasacoes.org", "senha": "senha-da-equipe"})
    return auth(r.get_json()["token"])
