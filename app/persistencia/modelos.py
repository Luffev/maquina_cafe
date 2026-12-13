"""Tabelas do banco de dados (mapeamento ORM)."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.dominio.estoque import Item


class Base(DeclarativeBase):
    """Base declarativa das tabelas."""


class ProdutoModelo(Base):
    """Bebida do cardápio com sua receita."""

    __tablename__ = "produtos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), unique=True)
    agua: Mapped[int]
    cafe: Mapped[int]
    leite: Mapped[int]
    chocolate: Mapped[int]
    tempo_preparo_s: Mapped[int]
    preco_centavos: Mapped[int]

    def receita(self) -> dict[Item, int]:
        """Ingredientes da bebida, sem açúcar e copo."""
        return {
            Item.AGUA: self.agua,
            Item.CAFE: self.cafe,
            Item.LEITE: self.leite,
            Item.CHOCOLATE: self.chocolate,
        }


class ReservatorioModelo(Base):
    """Nível atual de um item de estoque."""

    __tablename__ = "reservatorios"

    item: Mapped[str] = mapped_column(String(20), primary_key=True)
    atual: Mapped[int]
    capacidade: Mapped[int]
    limite_alerta: Mapped[int]


class MaquinaModelo(Base):
    """Estado global da máquina (tabela de linha única, id = 1)."""

    __tablename__ = "maquina"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    estado: Mapped[str] = mapped_column(String(30))
    credito_centavos: Mapped[int]
    preparos_desde_limpeza: Mapped[int]
    pedido_atual_id: Mapped[int | None] = mapped_column(ForeignKey("pedidos.id"), nullable=True)
    ultima_limpeza: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class PedidoModelo(Base):
    """Pedido de bebida, com preço e nome congelados no momento da compra."""

    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    produto_id: Mapped[int] = mapped_column(ForeignKey("produtos.id"))
    produto_nome: Mapped[str] = mapped_column(String(60))
    acucar: Mapped[int]
    preco_centavos: Mapped[int]
    status: Mapped[str] = mapped_column(String(20), index=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, index=True)
    previsao_termino: Mapped[datetime] = mapped_column(DateTime)
    finalizado_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class TokenModelo(Base):
    """Sessão de operador. Guarda apenas o hash SHA-256 do token."""

    __tablename__ = "tokens"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    expira_em: Mapped[datetime] = mapped_column(DateTime)
