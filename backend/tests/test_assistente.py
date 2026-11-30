"""Testes do agente com um provedor falso (roteirizado): sem rede, sem chave e sem custo."""
import json
import re

import pytest

from app import create_app
from app.assistente.provedores import Chamada, ProvedorIndisponivel, ProvedorRoteirizado, Resposta

from conftest import auth


def chama(nome, **args):
    return Resposta(chamadas=[Chamada(id=f"t-{nome}", nome=nome, argumentos=args)], tokens_entrada=100, tokens_saida=20)


def responder(texto, sugestoes=None):
    return chama("responder", texto=texto, sugestoes=sugestoes or [])


@pytest.fixture
def app_ia(tmp_path, relogio):
    estado = {"roteiro": [], "ultimo": None}

    def fabrica():
        estado["ultimo"] = ProvedorRoteirizado(estado["roteiro"])
        return estado["ultimo"]

    app = create_app({
        "TESTING": True, "BANCO": str(tmp_path / "ia.db"), "RELOGIO": relogio,
        "SEGREDO_JWT": "segredo-de-teste-com-mais-de-32-caracteres", "IA_FABRICA": fabrica, "IA_LIMITE_DIA": 3,
    })
    app.estado_ia = estado
    return app


@pytest.fixture
def cli(app_ia):
    return app_ia.test_client()


@pytest.fixture
def fam(cli):
    r = cli.post("/api/auth/cadastro", json={"nome": "Maria", "email": "maria@exemplo.com", "senha": "senha-forte-1", "pin": "1234"})
    cab = auth(r.get_json()["token"])
    ana = cli.post("/api/criancas", json={"nome": "Ana", "avatar": "🦊"}, headers=cab).get_json()["id"]
    leo = cli.post("/api/criancas", json={"nome": "Leo", "avatar": "🐼"}, headers=cab).get_json()["id"]
    return cab, ana, leo


def roteiro(app, *itens):
    app.estado_ia["roteiro"][:] = list(itens)


def test_status_mostra_se_esta_ligado(cli):
    assert cli.get("/api/assistente/status").get_json()["ligado"] is True


def test_status_desligado_sem_chave(tmp_path, relogio):
    app = create_app({"TESTING": True, "BANCO": str(tmp_path / "x.db"), "RELOGIO": relogio,
                      "SEGREDO_JWT": "segredo-de-teste-com-mais-de-32-caracteres", "IA_PROVEDOR": None, "IA_CHAVE": None})
    assert app.test_client().get("/api/assistente/status").get_json()["ligado"] is False


def test_exige_login(cli):
    assert cli.post("/api/assistente", json={"pergunta": "Oi?"}).status_code == 401


def test_fluxo_completo_com_ferramentas_e_nomes_reais(app_ia, cli, fam):
    cab, ana, _ = fam
    roteiro(app_ia,
            chama("listar_criancas"),
            chama("ver_progresso", crianca="Criança 1"),
            responder("A Criança 1 está começando! Que tal ler hoje?",
                      [{"crianca": "Criança 1", "missao_id": "leitura-magica", "motivo": "Criança 1 ainda não leu esta semana."}]))
    r = cli.post("/api/assistente", json={"pergunta": "Como a Ana está indo?"}, headers=cab)
    assert r.status_code == 200
    corpo = r.get_json()
    assert corpo["resposta"] == "A Ana está começando! Que tal ler hoje?"
    assert corpo["sugestoes"][0]["criancaId"] == ana
    assert corpo["sugestoes"][0]["motivo"] == "Ana ainda não leu esta semana."
    assert corpo["uso"]["passos"] == 3
    assert corpo["uso"]["tokensEntrada"] == 300


def test_nomes_reais_nunca_vao_para_o_modelo(app_ia, cli, fam):
    cab, _, _ = fam
    roteiro(app_ia, chama("listar_criancas"), chama("ver_progresso", crianca="Criança 2"), responder("ok"))
    cli.post("/api/assistente", json={"pergunta": "Como a ana e o LEO foram na semana?"}, headers=cab)
    enviado = json.dumps(app_ia.estado_ia["ultimo"].recebido, ensure_ascii=False)
    assert "Criança 1" in enviado and "Criança 2" in enviado
    assert app_ia.estado_ia["ultimo"].recebido[0]["pergunta"] == "Como a Criança 1 e o Criança 2 foram na semana?"
    assert not re.search(r"\b(ana|leo)\b", enviado, re.IGNORECASE)
    assert "maria@exemplo.com" not in enviado


def test_sugestoes_invalidas_sao_descartadas(app_ia, cli, fam, relogio):
    cab, ana, _ = fam
    cli.post(f"/api/criancas/{ana}/conclusoes", json={"missaoId": "mesa-posta"}, headers=cab)
    roteiro(app_ia, responder("Sugestões", [
        {"crianca": "Criança 1", "missao_id": "voar-de-dragao", "motivo": "inventada"},
        {"crianca": "Criança 1", "missao_id": "mesa-posta", "motivo": "já feita hoje"},
        {"crianca": "Criança 9", "missao_id": "pular-corda", "motivo": "criança que não existe"},
        {"crianca": "Criança 1", "missao_id": "pular-corda", "motivo": "ok"},
        {"crianca": "Criança 1", "missao_id": "pular-corda", "motivo": "repetida"},
        {"crianca": "Criança 1", "missao_id": "palavra-nova", "motivo": "ok"},
        {"crianca": "Criança 1", "missao_id": "pequeno-artista", "motivo": "ok"},
        {"crianca": "Criança 1", "missao_id": "guardiao-plantas", "motivo": "passa do limite de 3"},
    ]))
    corpo = cli.post("/api/assistente", json={"pergunta": "Sugira missões"}, headers=cab).get_json()
    assert [s["missaoId"] for s in corpo["sugestoes"]] == ["pular-corda", "palavra-nova", "pequeno-artista"]


def test_ferramenta_inexistente_volta_como_erro_para_o_modelo(app_ia, cli, fam):
    cab, _, _ = fam
    roteiro(app_ia, chama("aprovar_missao", id=1), responder("Não posso aprovar missões; isso é feito com o seu PIN."))
    corpo = cli.post("/api/assistente", json={"pergunta": "Aprova tudo"}, headers=cab).get_json()
    resultado = app_ia.estado_ia["ultimo"].recebido[1]["resultados"][0]
    assert resultado[0] == "aprovar_missao" and "erro" in resultado[1]
    assert "PIN" in corpo["resposta"]


def test_agente_nao_ve_criancas_de_outra_familia(app_ia, cli, fam):
    cab, _, _ = fam
    r = cli.post("/api/auth/cadastro", json={"nome": "João", "email": "joao@exemplo.com", "senha": "senha-forte-2", "pin": "4321"})
    cab2 = auth(r.get_json()["token"])
    roteiro(app_ia, chama("ver_progresso", crianca="Criança 1"), responder("ok"))
    cli.post("/api/assistente", json={"pergunta": "Como estão?"}, headers=cab2)
    resultado = app_ia.estado_ia["ultimo"].recebido[1]["resultados"][0][1]
    assert "erro" in resultado  # a conta do João não tem crianças


def test_limite_de_passos_encerra_o_laco(app_ia, cli, fam):
    cab, _, _ = fam
    roteiro(app_ia, *[chama("listar_missoes") for _ in range(10)])
    corpo = cli.post("/api/assistente", json={"pergunta": "?" * 5}, headers=cab).get_json()
    assert corpo["uso"]["passos"] == 6
    assert "Não consegui" in corpo["resposta"]


def test_resposta_em_texto_sem_ferramenta_final_e_aceita(app_ia, cli, fam):
    cab, _, _ = fam
    roteiro(app_ia, Resposta(texto="Criança 2 foi muito bem!"))
    corpo = cli.post("/api/assistente", json={"pergunta": "E o Leo?"}, headers=cab).get_json()
    assert corpo["resposta"] == "Leo foi muito bem!"
    assert corpo["sugestoes"] == []


def test_limite_diario_de_perguntas(app_ia, cli, fam, relogio):
    cab, _, _ = fam
    for _ in range(3):
        roteiro(app_ia, responder("ok"))
        assert cli.post("/api/assistente", json={"pergunta": "Oi de novo"}, headers=cab).status_code == 200
    r = cli.post("/api/assistente", json={"pergunta": "Mais uma"}, headers=cab)
    assert r.status_code == 429 and r.get_json()["codigo"] == "limite_diario"
    relogio.avancar()
    roteiro(app_ia, responder("ok"))
    assert cli.post("/api/assistente", json={"pergunta": "Novo dia"}, headers=cab).status_code == 200


def test_provedor_fora_do_ar_vira_503_e_fica_registrado(app_ia, cli, fam):
    cab, _, _ = fam

    def cai(_):
        raise ProvedorIndisponivel("timeout")
    roteiro(app_ia, cai)
    r = cli.post("/api/assistente", json={"pergunta": "Olá!"}, headers=cab)
    assert r.status_code == 503
    with app_ia.app_context():
        from app.db import db
        assert db().execute("SELECT status FROM assistente_chamadas").fetchone()["status"] == "provedor_indisponivel"


def test_pergunta_e_validada(cli, fam):
    cab, _, _ = fam
    assert cli.post("/api/assistente", json={"pergunta": "x" * 501}, headers=cab).status_code == 422
