"""Montagem da aplicação FastAPI (composition root).

Execução: ``uvicorn app.main:criar_app --factory``.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta

from fastapi import FastAPI

from app.api import rotas_cliente, rotas_operador
from app.api.erros import registrar_tratadores_de_erro
from app.config import Configuracao
from app.dominio.relogio import Relogio, RelogioSistema
from app.persistencia.banco import criar_engine, criar_fabrica_sessao, inicializar_banco
from app.persistencia.unidade_trabalho import FabricaUnidadeDeTrabalho
from app.servicos.autenticacao_servico import AutenticacaoServico
from app.servicos.cliente_servico import ClienteServico
from app.servicos.operador_servico import OperadorServico

DESCRICAO = """
Back-end de uma máquina de café automática.

**Fluxo do cliente:** `GET /produtos` → `POST /credito` → `POST /pedidos` →
`GET /pedidos/{id}` → `POST /troco`.

**Operador:** faça `POST /operador/login`, copie o token e clique em
*Authorize*. Para reabastecer ou limpar, entre antes em manutenção.

Todos os erros seguem o formato `{"erro": "CODIGO", "mensagem": "..."}`.
"""


def criar_app(config: Configuracao | None = None, relogio: Relogio | None = None) -> FastAPI:
    """Cria a aplicação, ligando banco, serviços e rotas.

    Args:
        config: configuração; se omitida, é lida das variáveis de ambiente.
        relogio: fonte de tempo; os testes injetam um relógio controlável.
    """
    config = config or Configuracao.do_ambiente()
    relogio = relogio or RelogioSistema()

    engine = criar_engine(config.database_url)
    inicializar_banco(engine)
    fabrica_uow = FabricaUnidadeDeTrabalho(criar_fabrica_sessao(engine))

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    app = FastAPI(
        title="API da Máquina de Café",
        description=DESCRICAO,
        version="1.0.0",
        lifespan=ciclo_de_vida,
    )
    app.state.cliente_servico = ClienteServico(fabrica_uow, relogio)
    app.state.operador_servico = OperadorServico(fabrica_uow, relogio)
    app.state.autenticacao_servico = AutenticacaoServico(
        fabrica_uow,
        relogio,
        usuario=config.operador_usuario,
        senha=config.operador_senha,
        validade=timedelta(minutes=config.token_validade_minutos),
    )

    registrar_tratadores_de_erro(app)
    app.include_router(rotas_cliente.router)
    app.include_router(rotas_operador.router_login)
    app.include_router(rotas_operador.router)
    return app
