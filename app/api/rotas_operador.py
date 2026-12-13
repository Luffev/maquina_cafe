"""Rotas do operador. Todas, exceto o login, exigem token Bearer (RN11)."""

from datetime import date

from fastapi import APIRouter, Depends, Query

from app.api.dependencias import AutenticacaoDep, OperadorDep, exigir_operador
from app.api.esquemas import (
    ErroResposta,
    EstoqueResposta,
    LoginRequisicao,
    LoginResposta,
    ManutencaoRequisicao,
    PrecoRequisicao,
    ProdutoResposta,
    ReabastecerRequisicao,
    RelatorioResposta,
    ReservatorioResposta,
    StatusResposta,
)

PREFIXO = "/operador"

router_login = APIRouter(prefix=PREFIXO, tags=["Operador"])
router = APIRouter(
    prefix=PREFIXO,
    tags=["Operador"],
    dependencies=[Depends(exigir_operador)],
    responses={401: {"model": ErroResposta, "description": "Token ausente ou inválido"}},
)


def _erros(*codigos: int) -> dict:
    return {codigo: {"model": ErroResposta} for codigo in codigos}


@router_login.post(
    "/login", response_model=LoginResposta, summary="Login do operador", responses=_erros(400, 401)
)
def login(corpo: LoginRequisicao, autenticacao: AutenticacaoDep) -> LoginResposta:
    """Confere usuário e senha (variáveis de ambiente) e devolve um token."""
    sessao = autenticacao.login(corpo.usuario, corpo.senha)
    return LoginResposta(token=sessao.token, expiraEm=sessao.expira_em)


@router.get("/estoque", response_model=EstoqueResposta, summary="Níveis do estoque")
def consultar_estoque(servico: OperadorDep) -> EstoqueResposta:
    """Nível de cada reservatório e alertas de nível baixo."""
    return EstoqueResposta.de_dto(servico.consultar_estoque())


@router.post(
    "/estoque/reabastecer",
    response_model=ReservatorioResposta,
    summary="Reabastecer item",
    responses=_erros(400, 409, 422),
)
def reabastecer(corpo: ReabastecerRequisicao, servico: OperadorDep) -> ReservatorioResposta:
    """RN09: soma a quantidade ao reservatório; só em MANUTENCAO e até a capacidade."""
    return ReservatorioResposta.de_dominio(servico.reabastecer(corpo.item, corpo.quantidade))


@router.put(
    "/produtos/{produto_id}/preco",
    response_model=ProdutoResposta,
    summary="Alterar preço",
    responses=_erros(400, 404),
)
def alterar_preco(produto_id: int, corpo: PrecoRequisicao, servico: OperadorDep) -> ProdutoResposta:
    """RN10: altera o preço de uma bebida (maior que zero)."""
    return ProdutoResposta.de_dto(servico.alterar_preco(produto_id, corpo.preco))


@router.post(
    "/manutencao",
    response_model=StatusResposta,
    summary="Entrar/sair da manutenção",
    responses=_erros(400, 409),
)
def manutencao(corpo: ManutencaoRequisicao, servico: OperadorDep) -> StatusResposta:
    """RN08: ``entrar`` (de PRONTA ou AGUARDANDO_LIMPEZA) ou ``sair``."""
    if corpo.acao == "entrar":
        return StatusResposta.de_dto(servico.entrar_manutencao())
    return StatusResposta.de_dto(servico.sair_manutencao())


@router.post(
    "/limpeza", response_model=StatusResposta, summary="Registrar limpeza", responses=_erros(409)
)
def registrar_limpeza(servico: OperadorDep) -> StatusResposta:
    """RN07: zera o contador de preparos; só em MANUTENCAO."""
    return StatusResposta.de_dto(servico.registrar_limpeza())


@router.get(
    "/relatorio",
    response_model=RelatorioResposta,
    summary="Relatório de vendas",
    responses=_erros(400),
)
def relatorio(
    servico: OperadorDep,
    inicio: date | None = Query(None, description="Data inicial (AAAA-MM-DD), inclusiva."),
    fim: date | None = Query(None, description="Data final (AAAA-MM-DD), inclusiva."),
) -> RelatorioResposta:
    """RN12: quantidade e faturamento, total e por bebida. Cancelados não entram."""
    return RelatorioResposta.de_dto(servico.gerar_relatorio(inicio, fim))
