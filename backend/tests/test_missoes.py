from conftest import auth


def test_catalogo_publico(cliente):
    missoes = cliente.get("/api/missoes").get_json()["missoes"]
    premios = cliente.get("/api/premios").get_json()["premios"]
    assert len(missoes) == 9 and missoes[0]["id"] == "leitura-magica"
    assert [p["id"] for p in premios][:2] == ["kit-escolar", "livro"]


def test_crianca_so_e_vista_pelo_proprio_responsavel(cliente, familia):
    _, crianca_id = familia
    outro = cliente.post("/api/auth/cadastro", json={"nome": "João", "email": "joao@exemplo.com", "senha": "senha-forte-2", "pin": "9999"})
    r = cliente.get(f"/api/criancas/{crianca_id}", headers=auth(outro.get_json()["token"]))
    assert r.status_code == 404


def test_nome_de_crianca_repetido_e_avatar_invalido(cliente, familia):
    cab, _ = familia
    assert cliente.post("/api/criancas", json={"nome": "ana", "avatar": "🐼"}, headers=cab).status_code == 409
    assert cliente.post("/api/criancas", json={"nome": "Bia", "avatar": "🚀"}, headers=cab).status_code == 422


def test_missao_fica_pendente_ate_o_adulto_confirmar(cliente, familia):
    cab, crianca_id = familia
    r = cliente.post(f"/api/criancas/{crianca_id}/conclusoes", json={"missaoId": "movimento-total"}, headers=cab)
    assert r.status_code == 201 and r.get_json()["status"] == "pendente"
    detalhe = cliente.get(f"/api/criancas/{crianca_id}", headers=cab).get_json()
    assert detalhe["pontos"] == 0 and detalhe["statusHoje"] == {"movimento-total": "pendente"}

    pendentes = cliente.get("/api/conclusoes/pendentes", headers=cab).get_json()["pendentes"]
    assert len(pendentes) == 1 and pendentes[0]["titulo"] == "Movimento total"

    r = cliente.post(f"/api/conclusoes/{pendentes[0]['id']}/decisao", json={"aprovar": True, "pin": "1234"}, headers=cab)
    assert r.get_json()["status"] == "aprovado"
    detalhe = cliente.get(f"/api/criancas/{crianca_id}", headers=cab).get_json()
    assert detalhe["pontos"] == 80 and detalhe["pontosGanhos"] == 80
    assert detalhe["sequencia"] == 1 and detalhe["nivel"]["nome"] == "Iniciante" and detalhe["nivel"]["faltam"] == 70


def test_pin_errado_nao_libera_pontos(cliente, familia):
    cab, crianca_id = familia
    conclusao = cliente.post(f"/api/criancas/{crianca_id}/conclusoes", json={"missaoId": "leitura-magica"}, headers=cab).get_json()
    r = cliente.post(f"/api/conclusoes/{conclusao['id']}/decisao", json={"aprovar": True, "pin": "0000"}, headers=cab)
    assert r.status_code == 403 and r.get_json()["erro"] == "PIN incorreto."
    assert cliente.get(f"/api/criancas/{crianca_id}", headers=cab).get_json()["pontos"] == 0


def test_recusa_nao_da_pontos_e_nao_pode_decidir_duas_vezes(cliente, familia):
    cab, crianca_id = familia
    conclusao = cliente.post(f"/api/criancas/{crianca_id}/conclusoes", json={"missaoId": "leitura-magica"}, headers=cab).get_json()
    url = f"/api/conclusoes/{conclusao['id']}/decisao"
    assert cliente.post(url, json={"aprovar": False, "pin": "1234"}, headers=cab).get_json()["status"] == "recusado"
    assert cliente.post(url, json={"aprovar": True, "pin": "1234"}, headers=cab).status_code == 409
    assert cliente.get(f"/api/criancas/{crianca_id}", headers=cab).get_json()["pontos"] == 0


def test_cada_missao_vale_uma_vez_por_dia(cliente, familia, relogio):
    cab, crianca_id = familia
    url = f"/api/criancas/{crianca_id}/conclusoes"
    assert cliente.post(url, json={"missaoId": "leitura-magica"}, headers=cab).status_code == 201
    r = cliente.post(url, json={"missaoId": "leitura-magica"}, headers=cab)
    assert r.status_code == 409 and r.get_json()["erro"] == "Essa missão já foi feita hoje."
    relogio.avancar()
    assert cliente.post(url, json={"missaoId": "leitura-magica"}, headers=cab).status_code == 201


def test_sequencia_de_dias(cliente, familia, relogio):
    cab, crianca_id = familia
    for _ in range(3):
        c = cliente.post(f"/api/criancas/{crianca_id}/conclusoes", json={"missaoId": "mesa-posta"}, headers=cab).get_json()
        cliente.post(f"/api/conclusoes/{c['id']}/decisao", json={"aprovar": True, "pin": "1234"}, headers=cab)
        relogio.avancar()
    # Hoje ainda sem missão: conta a partir de ontem.
    assert cliente.get(f"/api/criancas/{crianca_id}", headers=cab).get_json()["sequencia"] == 3
    relogio.avancar()
    assert cliente.get(f"/api/criancas/{crianca_id}", headers=cab).get_json()["sequencia"] == 0


def test_missao_inexistente(cliente, familia):
    cab, crianca_id = familia
    r = cliente.post(f"/api/criancas/{crianca_id}/conclusoes", json={"missaoId": "voar"}, headers=cab)
    assert r.status_code == 404
