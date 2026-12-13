"""Unidade de trabalho: uma transação por operação de negócio."""

import threading
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager

from sqlalchemy.orm import Session, sessionmaker

from app.persistencia.repositorios import (
    MaquinaRepositorio,
    PedidoRepositorio,
    ProdutoRepositorio,
    ReservatorioRepositorio,
    TokenRepositorio,
)


class UnidadeDeTrabalho:
    """Agrupa os repositórios que compartilham uma mesma sessão/transação."""

    def __init__(self, sessao: Session) -> None:
        self.produtos = ProdutoRepositorio(sessao)
        self.reservatorios = ReservatorioRepositorio(sessao)
        self.maquina = MaquinaRepositorio(sessao)
        self.pedidos = PedidoRepositorio(sessao)
        self.tokens = TokenRepositorio(sessao)


FabricaUoW = Callable[[], AbstractContextManager[UnidadeDeTrabalho]]
"""Tipo aceito pelos serviços: qualquer chamável que abra uma unidade de trabalho."""


class FabricaUnidadeDeTrabalho:
    """Abre unidades de trabalho serializadas.

    A máquina é um único equipamento físico: duas requisições simultâneas não
    podem, por exemplo, debitar o mesmo crédito. Por isso cada operação roda
    sob um lock e dentro de uma transação, com commit no sucesso e rollback em
    qualquer exceção.
    """

    def __init__(self, fabrica_sessao: sessionmaker[Session]) -> None:
        self._fabrica_sessao = fabrica_sessao
        self._lock = threading.RLock()

    @contextmanager
    def __call__(self) -> Iterator[UnidadeDeTrabalho]:
        with self._lock, self._fabrica_sessao() as sessao:
            try:
                yield UnidadeDeTrabalho(sessao)
                sessao.commit()
            except BaseException:
                sessao.rollback()
                raise
