"""Objetos de saída dos serviços.

São cópias imutáveis dos dados, desligadas da sessão do banco, para que a
camada de API (ou um programa local) possa usá-los depois do commit.
"""

from dataclasses import dataclass
from datetime import date, datetime

from app.dominio.estoque import Item, SituacaoReservatorio
from app.persistencia.modelos import MaquinaModelo, PedidoModelo, ProdutoModelo


@dataclass(frozen=True)
class ProdutoDTO:
    """Bebida do cardápio."""

    id: int
    nome: str
    preco_centavos: int
    tempo_preparo_s: int
    disponivel: bool
    receita: dict[Item, int]

    @classmethod
    def de_modelo(cls, produto: ProdutoModelo, disponivel: bool) -> "ProdutoDTO":
        """Monta o DTO a partir do modelo persistido."""
        return cls(
            id=produto.id,
            nome=produto.nome,
            preco_centavos=produto.preco_centavos,
            tempo_preparo_s=produto.tempo_preparo_s,
            disponivel=disponivel,
            receita=produto.receita(),
        )


@dataclass(frozen=True)
class StatusDTO:
    """Estado da máquina e crédito atual."""

    estado: str
    credito_centavos: int
    pedido_atual_id: int | None
    preparos_desde_limpeza: int
    ultima_limpeza: datetime | None

    @classmethod
    def de_modelo(cls, maquina: MaquinaModelo) -> "StatusDTO":
        """Monta o DTO a partir do modelo persistido."""
        return cls(
            estado=maquina.estado,
            credito_centavos=maquina.credito_centavos,
            pedido_atual_id=maquina.pedido_atual_id,
            preparos_desde_limpeza=maquina.preparos_desde_limpeza,
            ultima_limpeza=maquina.ultima_limpeza,
        )


@dataclass(frozen=True)
class PedidoDTO:
    """Pedido e seu status."""

    id: int
    produto_id: int
    produto: str
    acucar: int
    preco_centavos: int
    status: str
    criado_em: datetime
    previsao_termino: datetime
    finalizado_em: datetime | None

    @classmethod
    def de_modelo(cls, pedido: PedidoModelo) -> "PedidoDTO":
        """Monta o DTO a partir do modelo persistido."""
        return cls(
            id=pedido.id,
            produto_id=pedido.produto_id,
            produto=pedido.produto_nome,
            acucar=pedido.acucar,
            preco_centavos=pedido.preco_centavos,
            status=pedido.status,
            criado_em=pedido.criado_em,
            previsao_termino=pedido.previsao_termino,
            finalizado_em=pedido.finalizado_em,
        )


@dataclass(frozen=True)
class ResultadoPedidoDTO:
    """Pedido acompanhado do crédito que sobrou após a operação."""

    pedido: PedidoDTO
    credito_centavos: int


@dataclass(frozen=True)
class EstoqueDTO:
    """Situação de todos os reservatórios."""

    reservatorios: list[SituacaoReservatorio]

    @property
    def alertas(self) -> list[Item]:
        """Itens com nível baixo."""
        return [r.item for r in self.reservatorios if r.nivel_baixo]


@dataclass(frozen=True)
class VendaBebidaDTO:
    """Vendas de uma bebida no período."""

    produto_id: int
    produto: str
    quantidade: int
    faturamento_centavos: int


@dataclass(frozen=True)
class RelatorioDTO:
    """Relatório de vendas do período (apenas pedidos concluídos)."""

    inicio: date | None
    fim: date | None
    quantidade_total: int
    faturamento_total_centavos: int
    por_bebida: list[VendaBebidaDTO]
