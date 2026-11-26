from datetime import date

from app.regras import gerar_codigo, nivel, sequencia


def test_niveis():
    assert nivel(0)["nome"] == "Iniciante"
    assert nivel(150)["nome"] == "Explorador"
    n = nivel(300)
    assert n["proximo"] == "Aventureiro" and n["faltam"] == 100 and n["progresso"] == 0.6
    assert nivel(5000) == {"nome": "Lenda de Mogi", "proximo": None, "faltam": 0, "progresso": 1}


def test_sequencia_conta_de_hoje_ou_de_ontem():
    dias = {"2026-11-23", "2026-11-24", "2026-11-25"}
    assert sequencia(dias, date(2026, 11, 25)) == 3
    assert sequencia(dias, date(2026, 11, 26)) == 3
    assert sequencia(dias, date(2026, 11, 27)) == 0


def test_codigo_tem_formato_e_evita_letras_confusas():
    codigo = gerar_codigo()
    assert codigo.startswith("PA-") and len(codigo) == 9
    assert not set(codigo[3:]) & set("01IO")
