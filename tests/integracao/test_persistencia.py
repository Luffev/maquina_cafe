"""Estoque, crédito, estado e pedidos sobrevivem a uma reinicialização da API."""

from fastapi.testclient import TestClient

from app.config import Configuracao
from app.main import criar_app
from tests.conftest import SENHA, USUARIO


def test_dados_sobrevivem_ao_reinicio(tmp_path, relogio):
    config = Configuracao(USUARIO, SENHA, f"sqlite:///{tmp_path / 'maquina.db'}")

    with TestClient(criar_app(config, relogio)) as primeira:
        primeira.post("/credito", json={"valor": 20})
        pedido = primeira.post("/pedidos", json={"produtoId": 4, "acucar": 2}).json()
        token = primeira.post("/operador/login", json={"usuario": USUARIO, "senha": SENHA}).json()[
            "token"
        ]

    with TestClient(criar_app(config, relogio)) as segunda:
        status = segunda.get("/status").json()
        assert (status["estado"], status["credito"], status["pedidoAtualId"]) == (
            "PREPARANDO",
            13.5,
            pedido["id"],
        )

        cabecalho = {"Authorization": f"Bearer {token}"}
        estoque = segunda.get("/operador/estoque", headers=cabecalho).json()["reservatorios"]
        assert estoque[2] == {
            "item": "leite",
            "atual": 900,
            "capacidade": 1000,
            "limiteAlerta": 200,
            "nivelBaixo": False,
        }

        relogio.avancar(12)
        assert segunda.get(f"/pedidos/{pedido['id']}").json()["status"] == "CONCLUIDO"

    with TestClient(criar_app(config, relogio)) as terceira:
        status = terceira.get("/status").json()
        assert (status["estado"], status["preparosDesdeLimpeza"]) == ("PRONTA", 1)
        assert terceira.get("/produtos").json()[3]["preco"] == 6.5


def test_carga_inicial_nao_sobrescreve_dados_existentes(tmp_path, relogio):
    config = Configuracao(USUARIO, SENHA, f"sqlite:///{tmp_path / 'maquina.db'}")
    with TestClient(criar_app(config, relogio)) as api:
        token = api.post("/operador/login", json={"usuario": USUARIO, "senha": SENHA}).json()[
            "token"
        ]
        api.put(
            "/operador/produtos/1/preco",
            json={"preco": 9.9},
            headers={"Authorization": f"Bearer {token}"},
        )

    with TestClient(criar_app(config, relogio)) as api:
        assert api.get("/produtos").json()[0]["preco"] == 9.9
