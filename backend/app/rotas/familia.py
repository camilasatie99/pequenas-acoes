"""Área do responsável: crianças, missões concluídas, confirmação com PIN e resgate de prêmios."""
import sqlite3
from datetime import date

from flask import Blueprint, current_app, g, request

from ..db import db, transacao
from ..erros import Conflito, ErroDeNegocio, NaoEncontrado, Proibido
from ..esquemas import Decisao, NovaConclusao, NovaCrianca, NovoResgate
from ..regras import gerar_codigo, iso, nivel, sequencia
from ..seguranca import confere, requer_login

bp = Blueprint("familia", __name__, url_prefix="/api")


def _agora():
    return current_app.config["RELOGIO"]()


def _crianca_do_responsavel(crianca_id: int):
    linha = db().execute(
        "SELECT id, nome, avatar, pontos FROM criancas WHERE id = ? AND responsavel_id = ?",
        (crianca_id, g.responsavel["id"]),
    ).fetchone()
    if linha is None:
        raise NaoEncontrado("Criança não encontrada nesta conta.", "crianca_inexistente")
    return linha


@bp.get("/criancas")
@requer_login
def listar_criancas():
    linhas = db().execute(
        "SELECT id, nome, avatar, pontos FROM criancas WHERE responsavel_id = ? ORDER BY id", (g.responsavel["id"],)
    ).fetchall()
    return {"criancas": [dict(l) for l in linhas]}


@bp.post("/criancas")
@requer_login
def criar_crianca():
    dados = NovaCrianca.model_validate(request.get_json(silent=True) or {})
    try:
        with transacao() as c:
            cursor = c.execute(
                "INSERT INTO criancas (responsavel_id, nome, avatar, criado_em) VALUES (?, ?, ?, ?)",
                (g.responsavel["id"], dados.nome, dados.avatar, iso(_agora())),
            )
    except sqlite3.IntegrityError:
        raise Conflito("Já existe um perfil com esse nome.", "nome_repetido")
    return {"id": cursor.lastrowid, "nome": dados.nome, "avatar": dados.avatar, "pontos": 0}, 201


@bp.get("/criancas/<int:crianca_id>")
@requer_login
def detalhar_crianca(crianca_id: int):
    crianca = _crianca_do_responsavel(crianca_id)
    c = db()
    hoje = _agora().date()
    ganhos = c.execute(
        "SELECT COALESCE(SUM(pontos), 0) FROM conclusoes WHERE crianca_id = ? AND status = 'aprovado'", (crianca_id,)
    ).fetchone()[0]
    dias = {l["dia"] for l in c.execute(
        "SELECT DISTINCT dia FROM conclusoes WHERE crianca_id = ? AND status = 'aprovado'", (crianca_id,))}
    de_hoje = c.execute(
        "SELECT missao_id, status FROM conclusoes WHERE crianca_id = ? AND dia = ?", (crianca_id, hoje.isoformat())
    ).fetchall()
    resgates = c.execute(
        "SELECT premio_id AS premioId, codigo, criado_em AS quando, entregue_em AS entregueEm "
        "FROM resgates WHERE crianca_id = ? ORDER BY id DESC", (crianca_id,)
    ).fetchall()
    return {
        **dict(crianca),
        "pontosGanhos": ganhos,
        "nivel": nivel(ganhos),
        "sequencia": sequencia(dias, hoje),
        "feitasHoje": sum(1 for l in de_hoje if l["status"] != "recusado"),
        "statusHoje": {l["missao_id"]: l["status"] for l in de_hoje},
        "resgates": [dict(r) for r in resgates],
    }


@bp.post("/criancas/<int:crianca_id>/conclusoes")
@requer_login
def concluir_missao(crianca_id: int):
    _crianca_do_responsavel(crianca_id)
    dados = NovaConclusao.model_validate(request.get_json(silent=True) or {})
    missao = db().execute("SELECT id, titulo, pontos, minutos FROM missoes WHERE id = ? AND ativa = 1", (dados.missao_id,)).fetchone()
    if missao is None:
        raise NaoEncontrado("Missão não encontrada.", "missao_inexistente")
    agora = _agora()
    try:
        with transacao() as c:
            cursor = c.execute(
                "INSERT INTO conclusoes (crianca_id, missao_id, dia, pontos, minutos, criado_em) VALUES (?, ?, ?, ?, ?, ?)",
                (crianca_id, missao["id"], agora.date().isoformat(), missao["pontos"], missao["minutos"], iso(agora)),
            )
    except sqlite3.IntegrityError:
        raise Conflito("Essa missão já foi feita hoje.", "missao_repetida")
    return {"id": cursor.lastrowid, "missaoId": missao["id"], "status": "pendente", "pontos": missao["pontos"]}, 201


@bp.get("/conclusoes/pendentes")
@requer_login
def pendentes():
    linhas = db().execute(
        """SELECT co.id, co.criado_em AS quando, co.pontos, cr.id AS criancaId, cr.nome, cr.avatar, m.titulo
           FROM conclusoes co
           JOIN criancas cr ON cr.id = co.crianca_id
           JOIN missoes m ON m.id = co.missao_id
           WHERE cr.responsavel_id = ? AND co.status = 'pendente'
           ORDER BY co.id""",
        (g.responsavel["id"],),
    ).fetchall()
    return {"pendentes": [dict(l) for l in linhas]}


@bp.post("/conclusoes/<int:conclusao_id>/decisao")
@requer_login
def decidir(conclusao_id: int):
    dados = Decisao.model_validate(request.get_json(silent=True) or {})
    if not confere(g.responsavel["pin_hash"], dados.pin):
        raise Proibido("PIN incorreto.", "pin_incorreto")
    with transacao() as c:
        linha = c.execute(
            """SELECT co.id, co.crianca_id, co.pontos, co.status FROM conclusoes co
               JOIN criancas cr ON cr.id = co.crianca_id
               WHERE co.id = ? AND cr.responsavel_id = ?""",
            (conclusao_id, g.responsavel["id"]),
        ).fetchone()
        if linha is None:
            raise NaoEncontrado("Missão não encontrada.", "conclusao_inexistente")
        if linha["status"] != "pendente":
            raise Conflito("Essa missão já foi decidida.", "ja_decidida")
        novo = "aprovado" if dados.aprovar else "recusado"
        c.execute("UPDATE conclusoes SET status = ?, decidido_em = ? WHERE id = ?", (novo, iso(_agora()), conclusao_id))
        if dados.aprovar:
            c.execute("UPDATE criancas SET pontos = pontos + ? WHERE id = ?", (linha["pontos"], linha["crianca_id"]))
    return {"id": conclusao_id, "status": novo}


@bp.post("/criancas/<int:crianca_id>/resgates")
@requer_login
def resgatar(crianca_id: int):
    _crianca_do_responsavel(crianca_id)
    dados = NovoResgate.model_validate(request.get_json(silent=True) or {})
    with transacao() as c:
        premio = c.execute("SELECT id, nome, custo, estoque FROM premios WHERE id = ? AND ativo = 1", (dados.premio_id,)).fetchone()
        if premio is None:
            raise NaoEncontrado("Prêmio não encontrado.", "premio_inexistente")
        # As duas baixas só acontecem se houver estoque e pontos suficientes, dentro da mesma transação.
        baixou_estoque = c.execute("UPDATE premios SET estoque = estoque - 1 WHERE id = ? AND estoque > 0", (premio["id"],)).rowcount
        if not baixou_estoque:
            raise Conflito("Esse prêmio esgotou.", "esgotado")
        pagou = c.execute(
            "UPDATE criancas SET pontos = pontos - ? WHERE id = ? AND pontos >= ?", (premio["custo"], crianca_id, premio["custo"])
        ).rowcount
        if not pagou:
            raise ErroDeNegocio("Ainda faltam pontos para esse prêmio.", "pontos_insuficientes")
        codigo = _codigo_livre(c)
        c.execute(
            "INSERT INTO resgates (crianca_id, premio_id, codigo, custo, criado_em) VALUES (?, ?, ?, ?, ?)",
            (crianca_id, premio["id"], codigo, premio["custo"], iso(_agora())),
        )
        pontos = c.execute("SELECT pontos FROM criancas WHERE id = ?", (crianca_id,)).fetchone()[0]
    return {"codigo": codigo, "premio": premio["nome"], "pontosRestantes": pontos}, 201


def _codigo_livre(c) -> str:
    sortear = current_app.config.get("SORTEIO_CODIGO")
    for _ in range(20):
        codigo = gerar_codigo(sortear) if sortear else gerar_codigo()
        if c.execute("SELECT 1 FROM resgates WHERE codigo = ?", (codigo,)).fetchone() is None:
            return codigo
    raise ErroDeNegocio("Não foi possível gerar o código. Tente de novo.", "codigo_indisponivel")
