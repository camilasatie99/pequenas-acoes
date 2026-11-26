"""Rotas abertas: saúde da API, catálogo de missões e prêmios, impacto e cadastro de doações."""
from flask import Blueprint, current_app, request

from ..db import db, transacao
from ..esquemas import NovaDoacao
from ..regras import iso

bp = Blueprint("publico", __name__, url_prefix="/api")


@bp.get("/saude")
def saude():
    db().execute("SELECT 1")
    return {"status": "ok"}


@bp.get("/missoes")
def missoes():
    linhas = db().execute(
        "SELECT id, categoria, icone, titulo, descricao, pontos, minutos FROM missoes WHERE ativa = 1 ORDER BY rowid"
    ).fetchall()
    return {"missoes": [dict(l) for l in linhas]}


@bp.get("/premios")
def premios():
    linhas = db().execute(
        "SELECT id, icone, nome, descricao, custo, estoque, doador FROM premios WHERE ativo = 1 ORDER BY custo"
    ).fetchall()
    return {"premios": [dict(l) for l in linhas]}


@bp.get("/impacto")
def impacto():
    c = db()
    criancas = c.execute("SELECT COUNT(*) FROM criancas").fetchone()[0]
    missoes, minutos = c.execute(
        "SELECT COUNT(*), COALESCE(SUM(minutos), 0) FROM conclusoes WHERE status = 'aprovado'"
    ).fetchone()
    premios = c.execute("SELECT COUNT(*) FROM resgates").fetchone()[0]
    doacoes = c.execute("SELECT COALESCE(SUM(quantidade), 0) FROM doacoes WHERE status = 'aprovada'").fetchone()[0]
    return {"criancas": criancas, "missoes": missoes, "minutos": minutos, "premios": premios, "itensDoados": doacoes}


@bp.post("/doacoes")
def doar():
    dados = NovaDoacao.model_validate(request.get_json(silent=True) or {})
    with transacao() as c:
        cursor = c.execute(
            "INSERT INTO doacoes (nome_doador, email, item, quantidade, mensagem, criado_em) VALUES (?, ?, ?, ?, ?, ?)",
            (dados.nome, dados.email, dados.item, dados.quantidade, dados.mensagem, iso(current_app.config["RELOGIO"]())),
        )
    return {"id": cursor.lastrowid, "status": "pendente",
            "mensagem": "Obrigada! A equipe do projeto vai entrar em contato para combinar a entrega."}, 201
