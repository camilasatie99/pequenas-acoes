def _ganhar(cliente, cab, crianca_id, relogio, missoes):
    for missao in missoes:
        c = cliente.post(f"/api/criancas/{crianca_id}/conclusoes", json={"missaoId": missao}, headers=cab).get_json()
        cliente.post(f"/api/conclusoes/{c['id']}/decisao", json={"aprovar": True, "pin": "1234"}, headers=cab)


TODAS = ["movimento-total", "pequeno-artista", "leitura-magica", "ajudante-do-dia", "pular-corda", "mesa-posta"]  # 310 pontos


def _estoque(cliente, premio_id):
    return next(p["estoque"] for p in cliente.get("/api/premios").get_json()["premios"] if p["id"] == premio_id)


def test_resgate_desconta_pontos_baixa_estoque_e_gera_codigo(cliente, familia, relogio):
    cab, crianca_id = familia
    _ganhar(cliente, cab, crianca_id, relogio, TODAS)
    r = cliente.post(f"/api/criancas/{crianca_id}/resgates", json={"premioId": "kit-escolar"}, headers=cab)
    assert r.status_code == 201
    assert r.get_json() == {"codigo": "PA-AAAAAA", "premio": "Kit escolar", "pontosRestantes": 10}
    assert _estoque(cliente, "kit-escolar") == 9
    detalhe = cliente.get(f"/api/criancas/{crianca_id}", headers=cab).get_json()
    assert detalhe["resgates"][0]["codigo"] == "PA-AAAAAA"
    assert detalhe["pontosGanhos"] == 310  # o nível não cai depois do resgate


def test_sem_pontos_suficientes_nada_muda(cliente, familia):
    cab, crianca_id = familia
    r = cliente.post(f"/api/criancas/{crianca_id}/resgates", json={"premioId": "kit-escolar"}, headers=cab)
    assert r.status_code == 400 and r.get_json()["codigo"] == "pontos_insuficientes"
    assert _estoque(cliente, "kit-escolar") == 10  # a baixa do estoque foi desfeita


def test_premio_esgotado(cliente, familia, relogio, app):
    cab, crianca_id = familia
    _ganhar(cliente, cab, crianca_id, relogio, TODAS)
    from app.db import conectar
    conexao = conectar(app.config["BANCO"])
    conexao.execute("UPDATE premios SET estoque = 0 WHERE id = 'kit-escolar'")
    conexao.close()
    r = cliente.post(f"/api/criancas/{crianca_id}/resgates", json={"premioId": "kit-escolar"}, headers=cab)
    assert r.status_code == 409 and r.get_json()["erro"] == "Esse prêmio esgotou."


def test_doacao_aprovada_vira_estoque(cliente, admin):
    r = cliente.post("/api/doacoes", json={"nome": "Papelaria do Bairro", "email": "contato@papelaria.com", "item": "Kits escolares", "quantidade": 5})
    assert r.status_code == 201
    doacao_id = r.get_json()["id"]

    lista = cliente.get("/api/admin/doacoes", headers=admin).get_json()["doacoes"]
    assert [d["id"] for d in lista] == [doacao_id]

    r = cliente.post(f"/api/admin/doacoes/{doacao_id}/decisao", json={"aprovar": True, "premioId": "kit-escolar"}, headers=admin)
    assert r.get_json() == {"id": doacao_id, "status": "aprovada", "estoqueAtual": 15}
    assert cliente.get("/api/impacto").get_json()["itensDoados"] == 5
    assert cliente.post(f"/api/admin/doacoes/{doacao_id}/decisao", json={"aprovar": False}, headers=admin).status_code == 409


def test_area_admin_bloqueada_para_responsavel(cliente, familia):
    cab, _ = familia
    r = cliente.get("/api/admin/doacoes", headers=cab)
    assert r.status_code == 403


def test_equipe_confirma_entrega_pelo_codigo(cliente, familia, relogio, admin):
    cab, crianca_id = familia
    _ganhar(cliente, cab, crianca_id, relogio, TODAS)
    codigo = cliente.post(f"/api/criancas/{crianca_id}/resgates", json={"premioId": "kit-escolar"}, headers=cab).get_json()["codigo"]
    info = cliente.get(f"/api/admin/resgates/{codigo.lower()}", headers=admin).get_json()
    assert info["crianca"] == "Ana" and info["premio"] == "Kit escolar" and info["entregueEm"] is None
    assert cliente.post(f"/api/admin/resgates/{codigo}/entrega", headers=admin).status_code == 200
    assert cliente.post(f"/api/admin/resgates/{codigo}/entrega", headers=admin).status_code == 409


def test_impacto_conta_so_o_confirmado(cliente, familia, relogio):
    cab, crianca_id = familia
    _ganhar(cliente, cab, crianca_id, relogio, ["movimento-total"])
    cliente.post(f"/api/criancas/{crianca_id}/conclusoes", json={"missaoId": "leitura-magica"}, headers=cab)
    assert cliente.get("/api/impacto").get_json() == {"criancas": 1, "missoes": 1, "minutos": 30, "premios": 0, "itensDoados": 0}


def test_doacao_invalida(cliente):
    r = cliente.post("/api/doacoes", json={"nome": "X", "email": "x@x.com", "item": "Livros", "quantidade": 0})
    assert r.status_code == 422
