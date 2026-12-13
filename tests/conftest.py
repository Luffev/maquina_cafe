"""Fixtures compartilhadas pelos testes."""

from collections.abc import Iterator
from datetime import datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Configuracao
from app.dominio.estoque import Item
from app.main import criar_app
from app.persistencia.banco import criar_engine, criar_fabrica_sessao, inicializar_banco
from app.persistencia.unidade_trabalho import FabricaUnidadeDeTrabalho
from app.servicos.autenticacao_servico import AutenticacaoServico
from app.servicos.cliente_servico import ClienteServico
from app.servicos.operador_servico import OperadorServico

USUARIO = "operador"
SENHA = "senha-de-teste"
INICIO = datetime(2026, 3, 10, 14, 30, 0)


class RelogioFalso:
    """Relógio controlado pelo teste: o tempo só anda quando mandamos."""

    def __init__(self, inicio: datetime = INICIO) -> None:
        self.instante = inicio

    def agora(self) -> datetime:
        return self.instante

    def avancar(self, segundos: float = 0, dias: int = 0) -> None:
        self.instante += timedelta(seconds=segundos, days=dias)


@pytest.fixture
def relogio() -> RelogioFalso:
    return RelogioFalso()


# ------------------------------------------------------------- serviços


@pytest.fixture
def fabrica_uow() -> Iterator[FabricaUnidadeDeTrabalho]:
    engine = criar_engine("sqlite://")
    inicializar_banco(engine)
    yield FabricaUnidadeDeTrabalho(criar_fabrica_sessao(engine))
    engine.dispose()


@pytest.fixture
def cliente(fabrica_uow, relogio) -> ClienteServico:
    return ClienteServico(fabrica_uow, relogio)


@pytest.fixture
def operador(fabrica_uow, relogio) -> OperadorServico:
    return OperadorServico(fabrica_uow, relogio)


@pytest.fixture
def autenticacao(fabrica_uow, relogio) -> AutenticacaoServico:
    return AutenticacaoServico(fabrica_uow, relogio, USUARIO, SENHA, timedelta(minutes=30))


@pytest.fixture
def definir_estoque(fabrica_uow):
    """Ajusta diretamente o nível de um reservatório (preparação de cenário)."""

    def _definir(item: Item, quantidade: int) -> None:
        with fabrica_uow() as uow:
            uow.reservatorios.obter(item).atual = quantidade

    return _definir


@pytest.fixture
def definir_preparos(fabrica_uow):
    """Ajusta o contador de preparos desde a última limpeza."""

    def _definir(quantidade: int) -> None:
        with fabrica_uow() as uow:
            uow.maquina.obter().preparos_desde_limpeza = quantidade

    return _definir


# ------------------------------------------------------------------ API


@pytest.fixture
def config() -> Configuracao:
    return Configuracao(operador_usuario=USUARIO, operador_senha=SENHA, database_url="sqlite://")


@pytest.fixture
def app(config, relogio) -> FastAPI:
    return criar_app(config, relogio)


@pytest.fixture
def api(app) -> TestClient:
    return TestClient(app)


@pytest.fixture
def auth(api) -> dict[str, str]:
    """Cabeçalho Authorization com um token válido de operador."""
    resposta = api.post("/operador/login", json={"usuario": USUARIO, "senha": SENHA})
    assert resposta.status_code == 200
    return {"Authorization": f"Bearer {resposta.json()['token']}"}
