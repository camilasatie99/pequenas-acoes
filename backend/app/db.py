"""Conexão com o SQLite e migrações versionadas (arquivos .sql numerados em app/migracoes)."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import current_app, g

PASTA_MIGRACOES = Path(__file__).parent / "migracoes"


def conectar(caminho: str) -> sqlite3.Connection:
    conexao = sqlite3.connect(caminho, isolation_level=None)  # transações controladas à mão
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.execute("PRAGMA busy_timeout = 5000")
    return conexao


def db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = conectar(current_app.config["BANCO"])
    return g.db


def fechar(_erro=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


@contextmanager
def transacao():
    """Bloqueia a escrita do banco do começo ao fim, para que dois resgates simultâneos não furem o estoque."""
    conexao = db()
    conexao.execute("BEGIN IMMEDIATE")
    try:
        yield conexao
        conexao.execute("COMMIT")
    except Exception:
        conexao.execute("ROLLBACK")
        raise


def migrar(caminho: str) -> list[str]:
    """Aplica, em ordem, as migrações que ainda não rodaram. Devolve a lista das aplicadas."""
    conexao = conectar(caminho)
    try:
        conexao.execute("CREATE TABLE IF NOT EXISTS schema_versao (arquivo TEXT PRIMARY KEY, aplicado_em TEXT NOT NULL)")
        feitas = {linha["arquivo"] for linha in conexao.execute("SELECT arquivo FROM schema_versao")}
        aplicadas = []
        for arquivo in sorted(PASTA_MIGRACOES.glob("*.sql")):
            if arquivo.name in feitas:
                continue
            script = arquivo.read_text(encoding="utf-8")
            conexao.executescript(
                "BEGIN;\n" + script +
                f"\nINSERT INTO schema_versao (arquivo, aplicado_em) VALUES ('{arquivo.name}', datetime('now'));\nCOMMIT;"
            )
            aplicadas.append(arquivo.name)
        return aplicadas
    finally:
        conexao.close()
