"""Repositórios: isolam as consultas SQL das regras de negócio (padrão Repository)."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.dominio.estoque import Item
from app.dominio.pedido import StatusPedido
from app.persistencia.banco import ID_MAQUINA
from app.persistencia.modelos import (
    MaquinaModelo,
    PedidoModelo,
    ProdutoModelo,
    ReservatorioModelo,
    TokenModelo,
)


class ProdutoRepositorio:
    """Leitura e alteração das bebidas do cardápio."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def listar(self) -> list[ProdutoModelo]:
        """Todas as bebidas, em ordem de id."""
        return list(self._sessao.scalars(select(ProdutoModelo).order_by(ProdutoModelo.id)))

    def obter(self, produto_id: int) -> ProdutoModelo | None:
        """Bebida pelo id, ou ``None`` se não existir."""
        return self._sessao.get(ProdutoModelo, produto_id)


class ReservatorioRepositorio:
    """Leitura e atualização dos níveis de estoque."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def listar(self) -> list[ReservatorioModelo]:
        """Reservatórios na ordem de cadastro do enum ``Item``."""
        ordem = {item.value: indice for indice, item in enumerate(Item)}
        reservatorios = self._sessao.scalars(select(ReservatorioModelo))
        return sorted(reservatorios, key=lambda r: ordem[r.item])

    def obter(self, item: Item) -> ReservatorioModelo:
        """Reservatório de um item (sempre existe após a carga inicial)."""
        reservatorio = self._sessao.get(ReservatorioModelo, item.value)
        if reservatorio is None:  # pragma: no cover - só ocorre com banco corrompido
            raise LookupError(f"Reservatório {item} ausente no banco.")
        return reservatorio

    def niveis(self) -> dict[Item, int]:
        """Nível atual de cada item."""
        return {Item(r.item): r.atual for r in self.listar()}

    def debitar(self, consumo: Mapping[Item, int]) -> None:
        """Desconta o consumo de um pedido. Pressupõe estoque já verificado."""
        for item, quantidade in consumo.items():
            self.obter(item).atual -= quantidade


class MaquinaRepositorio:
    """Acesso à linha única com o estado da máquina."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self) -> MaquinaModelo:
        """Estado atual da máquina."""
        maquina = self._sessao.get(MaquinaModelo, ID_MAQUINA)
        if maquina is None:  # pragma: no cover - só ocorre com banco corrompido
            raise LookupError("Registro da máquina ausente no banco.")
        return maquina


@dataclass(frozen=True)
class VendaAgregada:
    """Linha do relatório: vendas de uma bebida no período."""

    produto_id: int
    quantidade: int
    faturamento_centavos: int


class PedidoRepositorio:
    """Gravação e consulta de pedidos."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def adicionar(self, pedido: PedidoModelo) -> PedidoModelo:
        """Insere o pedido e preenche seu id."""
        self._sessao.add(pedido)
        self._sessao.flush()
        return pedido

    def obter(self, pedido_id: int) -> PedidoModelo | None:
        """Pedido pelo id, ou ``None``."""
        return self._sessao.get(PedidoModelo, pedido_id)

    def vendas_concluidas(self, inicio: datetime, fim: datetime) -> list[VendaAgregada]:
        """Vendas concluídas com ``inicio <= criado_em < fim``, agrupadas por bebida."""
        consulta = (
            select(
                PedidoModelo.produto_id,
                func.count(PedidoModelo.id),
                func.sum(PedidoModelo.preco_centavos),
            )
            .where(
                PedidoModelo.status == StatusPedido.CONCLUIDO.value,
                PedidoModelo.criado_em >= inicio,
                PedidoModelo.criado_em < fim,
            )
            .group_by(PedidoModelo.produto_id)
        )
        return [
            VendaAgregada(produto_id, quantidade, int(total))
            for produto_id, quantidade, total in self._sessao.execute(consulta)
        ]


class TokenRepositorio:
    """Sessões de operador."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def adicionar(self, token_hash: str, expira_em: datetime) -> None:
        """Registra um novo token."""
        self._sessao.add(TokenModelo(token_hash=token_hash, expira_em=expira_em))

    def existe_valido(self, token_hash: str, agora: datetime) -> bool:
        """Indica se o token existe e ainda não expirou."""
        token = self._sessao.get(TokenModelo, token_hash)
        return token is not None and token.expira_em > agora

    def remover_expirados(self, agora: datetime) -> None:
        """Apaga tokens vencidos."""
        self._sessao.execute(delete(TokenModelo).where(TokenModelo.expira_em <= agora))
