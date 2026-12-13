"""Conclusão do preparo calculada sob demanda (RN04).

Em vez de um timer, o pedido guarda o horário previsto de término. Toda
operação chama :func:`sincronizar_preparo` antes de agir: se o horário já
passou, o pedido vira CONCLUIDO e a máquina sai de PREPARANDO.
"""

from datetime import datetime

from app.dominio.estados import NomeEstado, estado_de
from app.dominio.pedido import StatusPedido
from app.dominio.regras import PREPAROS_ATE_LIMPEZA
from app.persistencia.unidade_trabalho import UnidadeDeTrabalho


def limpeza_pendente(preparos_desde_limpeza: int) -> bool:
    """RN07: a limpeza é exigida a partir de 30 preparos concluídos."""
    return preparos_desde_limpeza >= PREPAROS_ATE_LIMPEZA


def sincronizar_preparo(uow: UnidadeDeTrabalho, agora: datetime) -> None:
    """Conclui o pedido em preparo se o tempo da receita já terminou."""
    maquina = uow.maquina.obter()
    if maquina.estado != NomeEstado.PREPARANDO or maquina.pedido_atual_id is None:
        return
    pedido = uow.pedidos.obter(maquina.pedido_atual_id)
    if pedido is None or pedido.previsao_termino > agora:
        return
    pedido.status = StatusPedido.CONCLUIDO.value
    pedido.finalizado_em = pedido.previsao_termino
    maquina.preparos_desde_limpeza += 1
    proximo = estado_de(maquina.estado).finalizar_preparo(
        limpeza_pendente(maquina.preparos_desde_limpeza)
    )
    maquina.estado = proximo.value
    maquina.pedido_atual_id = None
