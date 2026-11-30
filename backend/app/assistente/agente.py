"""Laço do agente: o modelo pede ferramentas, o servidor executa, até o modelo chamar `responder`.

Parte não determinística: o modelo escolhe quais ferramentas chamar e escreve o texto.
Parte determinística (o servidor decide, não o modelo):
- número máximo de passos e de perguntas por dia;
- quais ferramentas existem e o que cada uma enxerga;
- validação de cada missão sugerida antes de chegar à tela;
- troca dos apelidos pelos nomes reais só na resposta final.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from . import ferramentas as F
from .provedores import Resposta

MAX_PASSOS = 6
MAX_TEXTO = 1200

INSTRUCOES = f"""Você é o assistente do Pequenas Ações, um projeto que incentiva crianças a trocar telas por missões
no mundo real (leitura, movimento, arte, ajuda em casa, natureza e aprendizado). Você conversa com o responsável.

Regras:
- Use as ferramentas para consultar os dados. Nunca invente pontos, missões ou progresso.
- As crianças aparecem como "Criança 1", "Criança 2"... Use sempre esses apelidos.
- Você só lê dados. Não pode aprovar missões, mudar pontos nem resgatar prêmios: isso é feito pelo responsável
  com o PIN. Se pedirem, explique isso com gentileza.
- Ao sugerir missões, use ids do catálogo, prefira tipos que a criança fez menos na semana e não sugira o que ela
  já fez hoje. No máximo {F.LIMITE_SUGESTOES_POR_CRIANCA} por criança.
- Se a pergunta não tiver relação com as crianças ou com as missões, diga que só ajuda com o Pequenas Ações.
- Termine sempre chamando a ferramenta `responder`, com um texto curto e acolhedor em português."""


@dataclass
class Resultado:
    texto: str
    sugestoes: list[dict] = field(default_factory=list)
    descartadas: list[dict] = field(default_factory=list)
    passos: int = 0
    tokens_entrada: int = 0
    tokens_saida: int = 0
    status: str = "ok"
    milissegundos: int = 0
    ferramentas_usadas: list[str] = field(default_factory=list)


def perguntar(provedor, ctx: F.Contexto, pergunta: str) -> Resultado:
    inicio = time.monotonic()
    ctx.carregar_criancas()
    resultado = Resultado(texto="")
    resposta = provedor.iniciar(INSTRUCOES, F.DEFINICOES, _apelidos(ctx, pergunta))
    final = None

    while True:
        resultado.passos += 1
        resultado.tokens_entrada += resposta.tokens_entrada
        resultado.tokens_saida += resposta.tokens_saida

        final = next((c for c in resposta.chamadas if c.nome == "responder"), None)
        if final is not None:
            break
        if not resposta.chamadas:  # o modelo respondeu em texto, sem chamar `responder`
            resultado.status = "sem_responder"
            final_texto = resposta.texto
            break
        if resultado.passos >= MAX_PASSOS:
            resultado.status = "limite_de_passos"
            final_texto = ""
            break
        resultado.ferramentas_usadas += [c.nome for c in resposta.chamadas]
        execucoes = [(c, F.executar(ctx, c.nome, c.argumentos)) for c in resposta.chamadas]
        resposta = provedor.continuar(execucoes)

    if final is not None:
        final_texto = str(final.argumentos.get("texto") or "")
        resultado.sugestoes, resultado.descartadas = validar_sugestoes(ctx, final.argumentos.get("sugestoes") or [])

    texto = _limpar(final_texto)
    if not texto:
        texto = "Não consegui montar uma resposta agora. Tente perguntar de outro jeito."
        if resultado.status == "ok":
            resultado.status = "texto_vazio"
    resultado.texto = _nomes_reais(ctx, texto)
    for s in resultado.sugestoes:
        s["motivo"] = _nomes_reais(ctx, s["motivo"])
    resultado.milissegundos = int((time.monotonic() - inicio) * 1000)
    return resultado


def validar_sugestoes(ctx: F.Contexto, brutas: list) -> tuple[list[dict], list[dict]]:
    """Só passa o que for verdade no banco. O resto é descartado com o motivo, para aparecer nas avaliações."""
    missoes = {l["id"]: dict(l) for l in ctx.conexao.execute(
        "SELECT id, icone, titulo, pontos, minutos FROM missoes WHERE ativa = 1")}
    aceitas, descartadas, por_crianca, vistas = [], [], {}, set()
    for item in brutas if isinstance(brutas, list) else []:
        if not isinstance(item, dict):
            descartadas.append({"item": str(item)[:80], "motivo": "formato_invalido"})
            continue
        apelido, missao_id = str(item.get("crianca", "")), str(item.get("missao_id", ""))
        crianca = ctx.crianca(apelido)
        problema = None
        if crianca is None:
            problema = "crianca_inexistente"
        elif missao_id not in missoes:
            problema = "missao_inexistente"
        elif missao_id in F.ocupadas_hoje(ctx, crianca["id"]):
            problema = "ja_feita_hoje"
        elif (crianca["id"], missao_id) in vistas:
            problema = "repetida"
        elif por_crianca.get(crianca["id"], 0) >= F.LIMITE_SUGESTOES_POR_CRIANCA:
            problema = "acima_do_limite"
        if problema:
            descartadas.append({"crianca": apelido, "missao_id": missao_id, "motivo": problema})
            continue
        vistas.add((crianca["id"], missao_id))
        por_crianca[crianca["id"]] = por_crianca.get(crianca["id"], 0) + 1
        m = missoes[missao_id]
        aceitas.append({
            "criancaId": crianca["id"], "crianca": crianca["nome"], "avatar": crianca["avatar"],
            "missaoId": missao_id, "icone": m["icone"], "titulo": m["titulo"], "pontos": m["pontos"],
            "motivo": _limpar(str(item.get("motivo", "")))[:200],
        })
    return aceitas, descartadas


def _limpar(texto: str) -> str:
    return str(texto).strip()[:MAX_TEXTO]


APELIDO = re.compile(r"\bcrian[çc]a\s+(\d+)\b", re.IGNORECASE)


def _apelidos(ctx: F.Contexto, texto: str) -> str:
    """Troca os nomes reais escritos pelo responsável pelos apelidos, antes de qualquer envio ao modelo."""
    for apelido, crianca in sorted(ctx.apelidos.items(), key=lambda par: -len(par[1]["nome"])):
        texto = re.sub(rf"\b{re.escape(crianca['nome'])}\b", apelido, texto, flags=re.IGNORECASE)
    return texto


def _nomes_reais(ctx: F.Contexto, texto: str) -> str:
    def trocar(m):
        crianca = ctx.apelidos.get(f"Criança {m.group(1)}")
        return crianca["nome"] if crianca else m.group(0)
    return APELIDO.sub(trocar, texto)


__all__ = ["perguntar", "validar_sugestoes", "Resultado", "Resposta", "MAX_PASSOS"]
