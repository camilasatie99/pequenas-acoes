"""Área da equipe do projeto: aprovar doações (que viram estoque) e confirmar a entrega dos prêmios."""
from flask import Blueprint, current_app, request

from ..db import db, transacao
from ..erros import Conflito, ErroDeNegocio, NaoEncontrado
from ..esquemas import DecisaoDoacao
from ..regras import iso
from ..seguranca import requer_admin

bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@bp.get("/doacoes")
@requer_admin
def listar_doacoes():
    status = request.args.get("status", "pendente")
    if status not in ("pendente", "aprovada", "recusada"):
        raise ErroDeNegocio("Status inválido.", "status_invalido")
    linhas = db().execute(
        """SELECT id, nome_doador AS nome, email, item, quantidade, mensagem, status, premio_id AS premioId,
                  criado_em AS criadoEm FROM doacoes WHERE status = ? ORDER BY id""",
        (status,),
    ).fetchall()
    return {"doacoes": [dict(l) for l in linhas]}


@bp.post("/doacoes/<int:doacao_id>/decisao")
@requer_admin
def decidir_doacao(doacao_id: int):
    dados = DecisaoDoacao.model_validate(request.get_json(silent=True) or {})
    with transacao() as c:
        doacao = c.execute("SELECT id, quantidade, status FROM doacoes WHERE id = ?", (doacao_id,)).fetchone()
        if doacao is None:
            raise NaoEncontrado("Doação não encontrada.", "doacao_inexistente")
        if doacao["status"] != "pendente":
            raise Conflito("Essa doação já foi decidida.", "ja_decidida")
        if dados.aprovar:
            if not dados.premio_id:
                raise ErroDeNegocio("Escolha a qual prêmio a doação será somada.", "premio_obrigatorio")
            somou = c.execute(
                "UPDATE premios SET estoque = estoque + ? WHERE id = ?", (doacao["quantidade"], dados.premio_id)
            ).rowcount
            if not somou:
                raise NaoEncontrado("Prêmio não encontrado.", "premio_inexistente")
        c.execute(
            "UPDATE doacoes SET status = ?, premio_id = ?, decidido_em = ? WHERE id = ?",
            ("aprovada" if dados.aprovar else "recusada", dados.premio_id if dados.aprovar else None,
             iso(current_app.config["RELOGIO"]()), doacao_id),
        )
        estoque = c.execute("SELECT estoque FROM premios WHERE id = ?", (dados.premio_id,)).fetchone() if dados.aprovar else None
    return {"id": doacao_id, "status": "aprovada" if dados.aprovar else "recusada",
            "estoqueAtual": estoque[0] if estoque else None}


@bp.get("/resgates/<codigo>")
@requer_admin
def consultar_resgate(codigo: str):
    linha = db().execute(
        """SELECT r.codigo, r.criado_em AS criadoEm, r.entregue_em AS entregueEm, p.nome AS premio, cr.nome AS crianca
           FROM resgates r JOIN premios p ON p.id = r.premio_id JOIN criancas cr ON cr.id = r.crianca_id
           WHERE r.codigo = ?""",
        (codigo.upper(),),
    ).fetchone()
    if linha is None:
        raise NaoEncontrado("Código não encontrado.", "codigo_inexistente")
    return dict(linha)


@bp.post("/resgates/<codigo>/entrega")
@requer_admin
def entregar(codigo: str):
    with transacao() as c:
        linha = c.execute("SELECT entregue_em FROM resgates WHERE codigo = ?", (codigo.upper(),)).fetchone()
        if linha is None:
            raise NaoEncontrado("Código não encontrado.", "codigo_inexistente")
        if linha["entregue_em"]:
            raise Conflito("Esse prêmio já foi entregue.", "ja_entregue")
        quando = iso(current_app.config["RELOGIO"]())
        c.execute("UPDATE resgates SET entregue_em = ? WHERE codigo = ?", (quando, codigo.upper()))
    return {"codigo": codigo.upper(), "entregueEm": quando}
