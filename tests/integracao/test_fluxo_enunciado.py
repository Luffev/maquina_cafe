"""Reproduz, via HTTP, o exemplo de fluxo das seções 2 e 5 do enunciado."""


def test_fluxo_completo_do_enunciado(api, auth, relogio):
    # 1. Cardápio
    resposta = api.get("/produtos")
    assert resposta.status_code == 200
    cardapio = resposta.json()
    assert cardapio[0] | {"ingredientes": None} == {
        "id": 1,
        "nome": "Café expresso",
        "preco": 4.0,
        "tempoPreparo": 5,
        "disponivel": True,
        "ingredientes": None,
    }
    assert (cardapio[3]["id"], cardapio[3]["nome"], cardapio[3]["preco"]) == (4, "Cappuccino", 6.5)

    # 2. Crédito
    resposta = api.post("/credito", json={"valor": 10.00})
    assert (resposta.status_code, resposta.json()) == (200, {"credito": 10.0})

    # 3. Pedido: cappuccino com 2 porções de açúcar
    resposta = api.post("/pedidos", json={"produtoId": 4, "acucar": 2})
    assert resposta.status_code == 201
    pedido = resposta.json()
    assert pedido["id"] == 1
    assert pedido["produto"] == "Cappuccino"
    assert pedido["acucar"] == 2
    assert pedido["status"] == "EM_PREPARO"
    assert pedido["preco"] == 6.5
    assert pedido["creditoRestante"] == 3.5
    assert pedido["previsaoTermino"] == "2026-03-10T14:30:12"

    # 4. Novo pedido durante o preparo
    resposta = api.post("/pedidos", json={"produtoId": 1, "acucar": 0})
    assert resposta.status_code == 409
    assert resposta.json() == {
        "erro": "MAQUINA_OCUPADA",
        "mensagem": "A máquina está preparando outra bebida.",
    }
    assert api.get("/status").json()["estado"] == "PREPARANDO"

    # 5. Após 12 segundos o pedido está concluído
    relogio.avancar(12)
    resposta = api.get("/pedidos/1")
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "CONCLUIDO"
    assert api.get("/status").json()["estado"] == "PRONTA"

    # 6. Crédito insuficiente para o chocolate quente
    resposta = api.post("/pedidos", json={"produtoId": 5, "acucar": 0})
    assert resposta.status_code == 402
    assert resposta.json() == {
        "erro": "CREDITO_INSUFICIENTE",
        "mensagem": "Crédito de R$ 3,50 não cobre o preço de R$ 7,00.",
    }

    # 7. Troco
    resposta = api.post("/troco")
    assert (resposta.status_code, resposta.json()) == (200, {"valorDevolvido": 3.5, "credito": 0.0})

    # 8. Estoque sem token
    resposta = api.get("/operador/estoque")
    assert resposta.status_code == 401
    assert resposta.json() == {"erro": "NAO_AUTORIZADO", "mensagem": "Token ausente ou inválido."}

    # 9. Estoque com token
    resposta = api.get("/operador/estoque", headers=auth)
    assert resposta.status_code == 200
    niveis = {
        r["item"]: (r["atual"], r["capacidade"], r["nivelBaixo"])
        for r in resposta.json()["reservatorios"]
    }
    assert niveis == {
        "agua": (1960, 2000, False),
        "cafe": (492, 500, False),
        "leite": (900, 1000, False),
        "chocolate": (395, 400, False),
        "acucar": (290, 300, False),
        "copos": (49, 50, False),
    }
