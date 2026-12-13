"""Rotas usadas pelo painel do cliente."""

from fastapi import APIRouter, status

from app.api.dependencias import ClienteDep
from app.api.esquemas import (
    CreditoRequisicao,
    CreditoResposta,
    ErroResposta,
    PedidoCanceladoResposta,
    PedidoCriadoResposta,
    PedidoRequisicao,
    PedidoResposta,
    ProdutoResposta,
    StatusResposta,
    TrocoResposta,
)
from app.dominio.dinheiro import para_reais

router = APIRouter(tags=["Cliente"])


def _erros(*codigos: int) -> dict:
    return {codigo: {"model": ErroResposta} for codigo in codigos}


@router.get("/produtos", response_model=list[ProdutoResposta], summary="Cardápio")
def listar_produtos(servico: ClienteDep) -> list[ProdutoResposta]:
    """Cardápio com preço, tempo de preparo e disponibilidade (RN10)."""
    return [ProdutoResposta.de_dto(p) for p in servico.listar_produtos()]


@router.get("/status", response_model=StatusResposta, summary="Estado da máquina")
def consultar_status(servico: ClienteDep) -> StatusResposta:
    """Estado da máquina, crédito atual e contador de preparos desde a limpeza."""
    return StatusResposta.de_dto(servico.consultar_status())


@router.post(
    "/credito",
    response_model=CreditoResposta,
    summary="Inserir crédito",
    responses=_erros(400, 409, 422, 503),
)
def inserir_credito(corpo: CreditoRequisicao, servico: ClienteDep) -> CreditoResposta:
    """RN01: aceita R$ 0,50, 1, 2, 5, 10 ou 20; o total não passa de R$ 50,00.

    Só é aceito com a máquina PRONTA (409 se preparando, 503 em manutenção ou
    aguardando limpeza).
    """
    return CreditoResposta(credito=para_reais(servico.inserir_credito(corpo.valor)))


@router.post("/troco", response_model=TrocoResposta, summary="Pedir troco")
def devolver_troco(servico: ClienteDep) -> TrocoResposta:
    """RN06: devolve todo o crédito restante, em qualquer estado."""
    return TrocoResposta(valorDevolvido=para_reais(servico.devolver_troco()), credito=0.0)


@router.post(
    "/pedidos",
    response_model=PedidoCriadoResposta,
    status_code=status.HTTP_201_CREATED,
    summary="Criar pedido",
    responses=_erros(400, 402, 404, 409, 503),
)
def criar_pedido(corpo: PedidoRequisicao, servico: ClienteDep) -> PedidoCriadoResposta:
    """RN02 a RN04: cobra, consome o estoque e inicia o preparo."""
    resultado = servico.criar_pedido(corpo.produtoId, corpo.acucar)
    return PedidoCriadoResposta(
        **PedidoResposta.de_dto(resultado.pedido).model_dump(),
        creditoRestante=para_reais(resultado.credito_centavos),
    )


@router.get(
    "/pedidos/{pedido_id}",
    response_model=PedidoResposta,
    summary="Consultar pedido",
    responses=_erros(404),
)
def consultar_pedido(pedido_id: int, servico: ClienteDep) -> PedidoResposta:
    """Status do pedido, recalculado a partir do horário previsto de término (RN04)."""
    return PedidoResposta.de_dto(servico.consultar_pedido(pedido_id))


@router.post(
    "/pedidos/{pedido_id}/cancelar",
    response_model=PedidoCanceladoResposta,
    summary="Cancelar pedido",
    responses=_erros(404, 409),
)
def cancelar_pedido(pedido_id: int, servico: ClienteDep) -> PedidoCanceladoResposta:
    """RN05: só EM_PREPARO; o valor volta ao crédito, os ingredientes não voltam."""
    resultado = servico.cancelar_pedido(pedido_id)
    return PedidoCanceladoResposta(
        **PedidoResposta.de_dto(resultado.pedido).model_dump(),
        credito=para_reais(resultado.credito_centavos),
    )
