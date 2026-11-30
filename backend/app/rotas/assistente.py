"""Assistente dos responsáveis: um agente que consulta o progresso das crianças e sugere missões."""
from flask import Blueprint, current_app, g, request

from ..assistente import agente
from ..assistente.ferramentas import Contexto
from ..assistente.provedores import ProvedorIndisponivel, criar_provedor
from ..db import db, transacao
from ..erros import Indisponivel, MuitasTentativas
from ..esquemas import PerguntaAssistente
from ..regras import iso
from ..seguranca import requer_login

bp = Blueprint("assistente", __name__, url_prefix="/api/assistente")


@bp.get("/status")
def status():
    provedor = criar_provedor(current_app.config)
    return {"ligado": provedor is not None, "limitePorDia": current_app.config["IA_LIMITE_DIA"]}


@bp.post("")
@requer_login
def perguntar():
    dados = PerguntaAssistente.model_validate(request.get_json(silent=True) or {})
    provedor = criar_provedor(current_app.config)
    if provedor is None:
        raise Indisponivel("O assistente não está ligado neste servidor.", "assistente_desligado")

    agora = current_app.config["RELOGIO"]()
    hoje = agora.date()
    usadas = db().execute(
        "SELECT COUNT(*) FROM assistente_chamadas WHERE responsavel_id = ? AND dia = ?",
        (g.responsavel["id"], hoje.isoformat()),
    ).fetchone()[0]
    limite = current_app.config["IA_LIMITE_DIA"]
    if usadas >= limite:
        raise MuitasTentativas(f"Você já fez {limite} perguntas hoje. Amanhã tem mais.", "limite_diario")

    ctx = Contexto(conexao=db(), responsavel_id=g.responsavel["id"], hoje=hoje)
    try:
        r = agente.perguntar(provedor, ctx, dados.pergunta)
    except ProvedorIndisponivel as erro:
        current_app.logger.warning("assistente indisponível: %s", erro)
        _registrar(provedor, hoje, agora, agente.Resultado(texto="", status="provedor_indisponivel"))
        raise Indisponivel("O assistente não respondeu agora. Tente de novo em instantes.", "provedor_indisponivel")

    _registrar(provedor, hoje, agora, r)
    return {
        "resposta": r.texto,
        "sugestoes": r.sugestoes,
        "uso": {"passos": r.passos, "tokensEntrada": r.tokens_entrada, "tokensSaida": r.tokens_saida,
                "perguntasRestantesHoje": max(limite - usadas - 1, 0)},
    }


def _registrar(provedor, hoje, agora, r) -> None:
    with transacao() as c:
        c.execute(
            """INSERT INTO assistente_chamadas (responsavel_id, dia, provedor, modelo, passos, tokens_entrada, tokens_saida,
               sugestoes_aceitas, sugestoes_descartadas, status, milissegundos, criado_em)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (g.responsavel["id"], hoje.isoformat(), provedor.nome, getattr(provedor, "modelo", "?"), r.passos,
             r.tokens_entrada, r.tokens_saida, len(r.sugestoes), len(r.descartadas), r.status, r.milissegundos, iso(agora)),
        )
