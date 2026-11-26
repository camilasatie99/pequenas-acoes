"""Regras puras do Pequenas Ações (sem banco e sem Flask), espelhando js/logica.js do front."""
import secrets
from datetime import date, datetime, timedelta

NIVEIS = [
    ("Iniciante", 0),
    ("Explorador", 150),
    ("Aventureiro", 400),
    ("Mestre das Ações", 800),
    ("Lenda de Mogi", 1500),
]

LETRAS_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem 0, O, 1 e I para não confundir


def nivel(pontos_ganhos: int) -> dict:
    indice = 0
    while indice + 1 < len(NIVEIS) and pontos_ganhos >= NIVEIS[indice + 1][1]:
        indice += 1
    nome, minimo = NIVEIS[indice]
    if indice + 1 < len(NIVEIS):
        proximo, minimo_proximo = NIVEIS[indice + 1]
        return {
            "nome": nome,
            "proximo": proximo,
            "faltam": minimo_proximo - pontos_ganhos,
            "progresso": round((pontos_ganhos - minimo) / (minimo_proximo - minimo), 4),
        }
    return {"nome": nome, "proximo": None, "faltam": 0, "progresso": 1}


def sequencia(dias_com_missao: set[str], hoje: date) -> int:
    """Dias seguidos com missão confirmada, contando de hoje (ou de ontem, se hoje ainda não teve) para trás."""
    dia = hoje if hoje.isoformat() in dias_com_missao else hoje - timedelta(days=1)
    total = 0
    while dia.isoformat() in dias_com_missao:
        total += 1
        dia -= timedelta(days=1)
    return total


def gerar_codigo(sortear=secrets.choice) -> str:
    return "PA-" + "".join(sortear(LETRAS_CODIGO) for _ in range(6))


def iso(momento: datetime) -> str:
    return momento.isoformat(timespec="seconds")
