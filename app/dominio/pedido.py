"""Status de pedido."""

from enum import StrEnum


class StatusPedido(StrEnum):
    """Ciclo de vida de um pedido (RN04 e RN05)."""

    EM_PREPARO = "EM_PREPARO"
    CONCLUIDO = "CONCLUIDO"
    CANCELADO = "CANCELADO"
