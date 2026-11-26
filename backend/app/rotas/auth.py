"""Cadastro e login de responsáveis."""
import sqlite3

from flask import Blueprint, current_app, g, request

from ..db import db, transacao
from ..erros import Conflito, NaoAutenticado
from ..esquemas import Cadastro, Login
from ..regras import iso
from ..seguranca import confere, emitir_token, gerar_hash, requer_login

bp = Blueprint("auth", __name__, url_prefix="/api")


def _conta(linha) -> dict:
    return {"id": linha["id"], "nome": linha["nome"], "email": linha["email"], "papel": linha["papel"]}


@bp.post("/auth/cadastro")
def cadastro():
    dados = Cadastro.model_validate(request.get_json(silent=True) or {})
    try:
        with transacao() as c:
            cursor = c.execute(
                "INSERT INTO responsaveis (nome, email, senha_hash, pin_hash, criado_em) VALUES (?, ?, ?, ?, ?)",
                (dados.nome, dados.email, gerar_hash(dados.senha), gerar_hash(dados.pin), iso(current_app.config["RELOGIO"]())),
            )
    except sqlite3.IntegrityError:
        raise Conflito("Já existe uma conta com esse e-mail.", "email_em_uso")
    linha = db().execute("SELECT id, nome, email, papel FROM responsaveis WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return {"token": emitir_token(linha["id"], linha["papel"]), "conta": _conta(linha)}, 201


@bp.post("/auth/login")
def login():
    dados = Login.model_validate(request.get_json(silent=True) or {})
    linha = db().execute("SELECT id, nome, email, papel, senha_hash FROM responsaveis WHERE email = ?", (dados.email,)).fetchone()
    if linha is None or not confere(linha["senha_hash"], dados.senha):
        raise NaoAutenticado("E-mail ou senha incorretos.", "credenciais_invalidas")
    return {"token": emitir_token(linha["id"], linha["papel"]), "conta": _conta(linha)}


@bp.get("/eu")
@requer_login
def eu():
    return {"conta": _conta(g.responsavel)}
