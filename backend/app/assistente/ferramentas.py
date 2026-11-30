"""Ferramentas que o modelo pode chamar. Todas são só de leitura e enxergam apenas a conta logada.

Proteções que não dependem do modelo (determinísticas):
- a conta vem do token de login, nunca de um argumento que o modelo escreve;
- as crianças aparecem para o modelo como "Criança 1", "Criança 2"... e o nome real só volta na resposta final;
- não existe ferramenta para aprovar missão, resgatar prêmio ou mudar pontos. Isso continua com o adulto e o PIN.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from sqlite3 import Connection

from ..regras import nivel, sequencia

LIMITE_SUGESTOES_POR_CRIANCA = 3


@dataclass
class Contexto:
    conexao: Connection
    responsavel_id: int
    hoje: date
    apelidos: dict[str, dict] = field(default_factory=dict)  # "Criança 1" -> {id, nome, avatar}

    def carregar_criancas(self) -> None:
        linhas = self.conexao.execute(
            "SELECT id, nome, avatar, pontos FROM criancas WHERE responsavel_id = ? ORDER BY id", (self.responsavel_id,)
        ).fetchall()
        self.apelidos = {f"Criança {i}": dict(l) for i, l in enumerate(linhas, start=1)}

    def crianca(self, apelido: str) -> dict | None:
        numero = "".join(ch for ch in str(apelido) if ch.isdigit())
        return self.apelidos.get(f"Criança {numero}") if numero else None


DEFINICOES = [
    {
        "nome": "listar_criancas",
        "descricao": "Lista as crianças da família, identificadas por apelido (Criança 1, Criança 2...), com pontos atuais.",
        "parametros": {"type": "object", "properties": {}},
    },
    {
        "nome": "ver_progresso",
        "descricao": "Mostra o progresso de uma criança: pontos, nível, dias seguidos, missões de hoje e o que ela fez "
                     "nos últimos 7 dias, por tipo de missão.",
        "parametros": {
            "type": "object",
            "properties": {"crianca": {"type": "string", "description": "Apelido, por exemplo 'Criança 1'."}},
            "required": ["crianca"],
        },
    },
    {
        "nome": "listar_missoes",
        "descricao": "Catálogo de missões ativas, com id, título, tipo, pontos e minutos longe das telas.",
        "parametros": {
            "type": "object",
            "properties": {"categoria": {
                "type": "string", "enum": ["leitura", "movimento", "arte", "casa", "natureza", "aprender"],
                "description": "Opcional: filtra por tipo.",
            }},
        },
    },
    {
        "nome": "responder",
        "descricao": "Entrega a resposta final ao responsável. Chame sempre no fim, uma única vez.",
        "parametros": {
            "type": "object",
            "properties": {
                "texto": {"type": "string", "description": "Resposta curta, em português, para o responsável."},
                "sugestoes": {
                    "type": "array",
                    "description": f"Até {LIMITE_SUGESTOES_POR_CRIANCA} missões sugeridas por criança.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "crianca": {"type": "string"},
                            "missao_id": {"type": "string"},
                            "motivo": {"type": "string"},
                        },
                        "required": ["crianca", "missao_id", "motivo"],
                    },
                },
            },
            "required": ["texto"],
        },
    },
]

NOMES = {d["nome"] for d in DEFINICOES}


def executar(ctx: Contexto, nome: str, args: dict) -> dict:
    """Roda a ferramenta pedida. Erros voltam como {'erro': ...} para o modelo poder se corrigir."""
    if nome == "listar_criancas":
        return {"criancas": [{"crianca": a, "avatar": c["avatar"], "pontos": c["pontos"]} for a, c in ctx.apelidos.items()]}
    if nome == "listar_missoes":
        sql, params = "SELECT id, categoria, titulo, pontos, minutos FROM missoes WHERE ativa = 1", []
        if args.get("categoria"):
            sql, params = sql + " AND categoria = ?", [args["categoria"]]
        return {"missoes": [dict(l) for l in ctx.conexao.execute(sql + " ORDER BY id", params)]}
    if nome == "ver_progresso":
        return _progresso(ctx, args.get("crianca", ""))
    return {"erro": f"Ferramenta desconhecida: {nome}. Use apenas: {', '.join(sorted(NOMES))}."}


def _progresso(ctx: Contexto, apelido: str) -> dict:
    crianca = ctx.crianca(apelido)
    if crianca is None:
        return {"erro": f"'{apelido}' não existe. Crianças disponíveis: {', '.join(ctx.apelidos) or 'nenhuma'}."}
    c, cid = ctx.conexao, crianca["id"]
    ganhos = c.execute(
        "SELECT COALESCE(SUM(pontos), 0) FROM conclusoes WHERE crianca_id = ? AND status = 'aprovado'", (cid,)
    ).fetchone()[0]
    dias = {l["dia"] for l in c.execute("SELECT DISTINCT dia FROM conclusoes WHERE crianca_id = ? AND status = 'aprovado'", (cid,))}
    hoje = c.execute(
        "SELECT missao_id, status FROM conclusoes WHERE crianca_id = ? AND dia = ?", (cid, ctx.hoje.isoformat())
    ).fetchall()
    inicio = (ctx.hoje - timedelta(days=6)).isoformat()
    semana = c.execute(
        """SELECT m.categoria, COUNT(*) AS vezes, SUM(co.minutos) AS minutos
           FROM conclusoes co JOIN missoes m ON m.id = co.missao_id
           WHERE co.crianca_id = ? AND co.status = 'aprovado' AND co.dia >= ?
           GROUP BY m.categoria ORDER BY m.categoria""",
        (cid, inicio),
    ).fetchall()
    return {
        "crianca": apelido,
        "pontos_disponiveis": crianca["pontos"],
        "nivel": nivel(ganhos)["nome"],
        "pontos_para_proximo_nivel": nivel(ganhos)["faltam"],
        "dias_seguidos": sequencia(dias, ctx.hoje),
        "missoes_hoje": {l["missao_id"]: l["status"] for l in hoje},
        "ultimos_7_dias_por_tipo": [dict(l) for l in semana],
    }


def ocupadas_hoje(ctx: Contexto, crianca_id: int) -> set[str]:
    linhas = ctx.conexao.execute(
        "SELECT missao_id FROM conclusoes WHERE crianca_id = ? AND dia = ? AND status != 'recusado'",
        (crianca_id, ctx.hoje.isoformat()),
    ).fetchall()
    return {l["missao_id"] for l in linhas}
