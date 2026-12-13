"""Esquemas JSON de requisição e resposta (aparecem no Swagger)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from app.dominio.dinheiro import para_reais
from app.dominio.estoque import Item, SituacaoReservatorio
from app.servicos.dtos import (
    EstoqueDTO,
    PedidoDTO,
    ProdutoDTO,
    RelatorioDTO,
    StatusDTO,
)

# ----------------------------------------------------------------- erros


class ErroResposta(BaseModel):
    """Formato padrão de todas as respostas de erro."""

    erro: str = Field(examples=["MAQUINA_OCUPADA"])
    mensagem: str = Field(examples=["A máquina está preparando outra bebida."])
    detalhes: list[dict] | None = None


# --------------------------------------------------------------- cliente


class ProdutoResposta(BaseModel):
    """Bebida do cardápio."""

    id: int
    nome: str
    preco: float
    tempoPreparo: int = Field(description="Tempo de preparo em segundos.")
    disponivel: bool = Field(description="Há estoque para preparar a bebida agora.")
    ingredientes: dict[str, int] = Field(
        description="Receita: ml de água/leite, g de café/chocolate."
    )

    @classmethod
    def de_dto(cls, p: ProdutoDTO) -> "ProdutoResposta":
        """Converte o DTO de serviço."""
        return cls(
            id=p.id,
            nome=p.nome,
            preco=para_reais(p.preco_centavos),
            tempoPreparo=p.tempo_preparo_s,
            disponivel=p.disponivel,
            ingredientes={item.value: qtd for item, qtd in p.receita.items()},
        )


class StatusResposta(BaseModel):
    """Estado da máquina."""

    estado: Literal["PRONTA", "PREPARANDO", "AGUARDANDO_LIMPEZA", "MANUTENCAO"]
    credito: float
    pedidoAtualId: int | None
    preparosDesdeLimpeza: int
    ultimaLimpeza: datetime | None

    @classmethod
    def de_dto(cls, s: StatusDTO) -> "StatusResposta":
        """Converte o DTO de serviço."""
        return cls(
            estado=s.estado,
            credito=para_reais(s.credito_centavos),
            pedidoAtualId=s.pedido_atual_id,
            preparosDesdeLimpeza=s.preparos_desde_limpeza,
            ultimaLimpeza=s.ultima_limpeza,
        )


class CreditoRequisicao(BaseModel):
    """Valor inserido pelo cliente."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"valor": 10.00}]})

    valor: Decimal = Field(description="Aceitos: 0.50, 1.00, 2.00, 5.00, 10.00, 20.00.")


class CreditoResposta(BaseModel):
    """Crédito acumulado."""

    credito: float


class TrocoResposta(BaseModel):
    """Resultado do pedido de troco."""

    valorDevolvido: float
    credito: float


class PedidoRequisicao(BaseModel):
    """Bebida escolhida e porções de açúcar."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"produtoId": 4, "acucar": 2}]})

    produtoId: StrictInt
    acucar: StrictInt = Field(default=0, ge=0, le=3, description="Porções de 5 g (0 a 3).")


class PedidoResposta(BaseModel):
    """Pedido e seu status."""

    id: int
    produtoId: int
    produto: str
    acucar: int
    status: Literal["EM_PREPARO", "CONCLUIDO", "CANCELADO"]
    preco: float
    criadoEm: datetime
    previsaoTermino: datetime
    finalizadoEm: datetime | None

    @classmethod
    def de_dto(cls, p: PedidoDTO) -> "PedidoResposta":
        """Converte o DTO de serviço."""
        return cls(
            id=p.id,
            produtoId=p.produto_id,
            produto=p.produto,
            acucar=p.acucar,
            status=p.status,
            preco=para_reais(p.preco_centavos),
            criadoEm=p.criado_em,
            previsaoTermino=p.previsao_termino,
            finalizadoEm=p.finalizado_em,
        )


class PedidoCriadoResposta(PedidoResposta):
    """Pedido recém-criado e o crédito que sobrou."""

    creditoRestante: float


class PedidoCanceladoResposta(PedidoResposta):
    """Pedido cancelado e o crédito após a devolução."""

    credito: float


# -------------------------------------------------------------- operador


class LoginRequisicao(BaseModel):
    """Credenciais do operador."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"usuario": "operador", "senha": "sua-senha"}]}
    )

    usuario: str = Field(min_length=1, max_length=100)
    senha: str = Field(min_length=1, max_length=200)


class LoginResposta(BaseModel):
    """Token a ser enviado em ``Authorization: Bearer <token>``."""

    token: str
    tipo: Literal["Bearer"] = "Bearer"
    expiraEm: datetime


class ReservatorioResposta(BaseModel):
    """Nível de um reservatório."""

    item: Item
    atual: int
    capacidade: int
    limiteAlerta: int
    nivelBaixo: bool

    @classmethod
    def de_dominio(cls, r: SituacaoReservatorio) -> "ReservatorioResposta":
        """Converte a situação do domínio."""
        return cls(
            item=r.item,
            atual=r.atual,
            capacidade=r.capacidade,
            limiteAlerta=r.limite_alerta,
            nivelBaixo=r.nivel_baixo,
        )


class EstoqueResposta(BaseModel):
    """Todos os reservatórios e a lista de itens em alerta."""

    reservatorios: list[ReservatorioResposta]
    alertas: list[Item]

    @classmethod
    def de_dto(cls, e: EstoqueDTO) -> "EstoqueResposta":
        """Converte o DTO de serviço."""
        return cls(
            reservatorios=[ReservatorioResposta.de_dominio(r) for r in e.reservatorios],
            alertas=e.alertas,
        )


class ReabastecerRequisicao(BaseModel):
    """Item e quantidade a repor."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"item": "leite", "quantidade": 100}]}
    )

    item: Item
    quantidade: StrictInt = Field(gt=0, description="ml, g ou unidades, conforme o item.")


class PrecoRequisicao(BaseModel):
    """Novo preço da bebida."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"preco": 5.00}]})

    preco: Decimal = Field(gt=0)


class ManutencaoRequisicao(BaseModel):
    """Entrar ou sair do modo de manutenção."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"acao": "entrar"}]})

    acao: Literal["entrar", "sair"]


class VendaBebidaResposta(BaseModel):
    """Vendas de uma bebida."""

    produtoId: int
    produto: str
    quantidade: int
    faturamento: float


class RelatorioResposta(BaseModel):
    """Vendas e faturamento do período."""

    inicio: date | None
    fim: date | None
    quantidadeTotal: int
    faturamentoTotal: float
    porBebida: list[VendaBebidaResposta]

    @classmethod
    def de_dto(cls, r: RelatorioDTO) -> "RelatorioResposta":
        """Converte o DTO de serviço."""
        return cls(
            inicio=r.inicio,
            fim=r.fim,
            quantidadeTotal=r.quantidade_total,
            faturamentoTotal=para_reais(r.faturamento_total_centavos),
            porBebida=[
                VendaBebidaResposta(
                    produtoId=v.produto_id,
                    produto=v.produto,
                    quantidade=v.quantidade,
                    faturamento=para_reais(v.faturamento_centavos),
                )
                for v in r.por_bebida
            ],
        )
