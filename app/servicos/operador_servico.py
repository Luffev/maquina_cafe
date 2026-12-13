"""Operações do operador: estoque, preços, manutenção, limpeza e relatório."""

from datetime import date, datetime, time, timedelta

from app.dominio.dinheiro import para_centavos
from app.dominio.estados import estado_de
from app.dominio.estoque import UNIDADES, Item, SituacaoReservatorio, bebida_disponivel
from app.dominio.excecoes import DadosInvalidos, LimiteExcedido
from app.dominio.relogio import Relogio
from app.persistencia.modelos import ReservatorioModelo
from app.persistencia.unidade_trabalho import FabricaUoW, UnidadeDeTrabalho
from app.servicos.cliente_servico import obter_produto
from app.servicos.dtos import (
    EstoqueDTO,
    ProdutoDTO,
    RelatorioDTO,
    StatusDTO,
    VendaBebidaDTO,
)
from app.servicos.preparo import limpeza_pendente, sincronizar_preparo

# Limites usados quando o relatório é pedido sem período.
_INICIO_DOS_TEMPOS = datetime.min
_FIM_DOS_TEMPOS = datetime.max


def _situacao(reservatorio: ReservatorioModelo) -> SituacaoReservatorio:
    return SituacaoReservatorio(
        item=Item(reservatorio.item),
        atual=reservatorio.atual,
        capacidade=reservatorio.capacidade,
        limite_alerta=reservatorio.limite_alerta,
    )


def _converter_item(item: object) -> Item:
    try:
        return Item(item)
    except ValueError as erro:
        validos = ", ".join(Item)
        raise DadosInvalidos(
            f"Item '{item}' inválido. Itens válidos: {validos}.", codigo="ITEM_INVALIDO"
        ) from erro


def _validar_quantidade(quantidade: int) -> None:
    if isinstance(quantidade, bool) or not isinstance(quantidade, int) or quantidade <= 0:
        raise DadosInvalidos(
            "A quantidade deve ser um número inteiro maior que zero.",
            codigo="QUANTIDADE_INVALIDA",
        )


def _intervalo(inicio: date | None, fim: date | None) -> tuple[datetime, datetime]:
    """Converte datas inclusivas em ``[inicio 00:00, (fim + 1 dia) 00:00)``."""
    if inicio and fim and inicio > fim:
        raise DadosInvalidos(
            "A data inicial não pode ser posterior à final.", codigo="PERIODO_INVALIDO"
        )
    de = datetime.combine(inicio, time.min) if inicio else _INICIO_DOS_TEMPOS
    ate = datetime.combine(fim + timedelta(days=1), time.min) if fim else _FIM_DOS_TEMPOS
    return de, ate


class OperadorServico:
    """Casos de uso do operador. A autenticação é feita antes, na camada de API."""

    def __init__(self, fabrica_uow: FabricaUoW, relogio: Relogio) -> None:
        self._uow = fabrica_uow
        self._relogio = relogio

    def consultar_estoque(self) -> EstoqueDTO:
        """Níveis de cada reservatório e alertas de nível baixo."""
        with self._uow() as uow:
            return EstoqueDTO([_situacao(r) for r in uow.reservatorios.listar()])

    def reabastecer(self, item: object, quantidade: int) -> SituacaoReservatorio:
        """RN09: repõe um item, só em MANUTENCAO e sem passar da capacidade.

        Raises:
            DadosInvalidos: item ou quantidade inválidos.
            Conflito: máquina fora de manutenção.
            LimiteExcedido: o total passaria da capacidade do reservatório.
        """
        item_valido = _converter_item(item)
        _validar_quantidade(quantidade)
        with self._uow() as uow:
            sincronizar_preparo(uow, self._relogio.agora())
            estado_de(uow.maquina.obter().estado).validar_operacao_de_manutencao("reabastecer")
            reservatorio = uow.reservatorios.obter(item_valido)
            livre = reservatorio.capacidade - reservatorio.atual
            if quantidade > livre:
                unidade = UNIDADES[item_valido]
                raise LimiteExcedido(
                    f"Reabastecer {quantidade} {unidade} de {item_valido} ultrapassa a "
                    f"capacidade de {reservatorio.capacidade} {unidade}. "
                    f"Cabem no máximo {livre} {unidade}.",
                    codigo="CAPACIDADE_EXCEDIDA",
                )
            reservatorio.atual += quantidade
            return _situacao(reservatorio)

    def alterar_preco(self, produto_id: int, novo_preco: object) -> ProdutoDTO:
        """RN10: altera o preço de uma bebida (maior que zero).

        Pedidos já feitos mantêm o preço que foi cobrado.
        """
        centavos = para_centavos(novo_preco)
        if centavos <= 0:
            raise DadosInvalidos("O preço deve ser maior que zero.", codigo="PRECO_INVALIDO")
        with self._uow() as uow:
            produto = obter_produto(uow, produto_id)
            produto.preco_centavos = centavos
            disponivel = bebida_disponivel(produto.receita(), uow.reservatorios.niveis())
            return ProdutoDTO.de_modelo(produto, disponivel)

    def entrar_manutencao(self) -> StatusDTO:
        """RN08: só a partir de PRONTA ou AGUARDANDO_LIMPEZA."""
        with self._uow() as uow:
            sincronizar_preparo(uow, self._relogio.agora())
            maquina = uow.maquina.obter()
            maquina.estado = estado_de(maquina.estado).entrar_manutencao().value
            return StatusDTO.de_modelo(maquina)

    def sair_manutencao(self) -> StatusDTO:
        """RN08: volta a PRONTA, ou a AGUARDANDO_LIMPEZA se a limpeza estiver pendente."""
        with self._uow() as uow:
            maquina = uow.maquina.obter()
            pendente = limpeza_pendente(maquina.preparos_desde_limpeza)
            maquina.estado = estado_de(maquina.estado).sair_manutencao(pendente).value
            return StatusDTO.de_modelo(maquina)

    def registrar_limpeza(self) -> StatusDTO:
        """RN07: registra a limpeza (só em MANUTENCAO) e zera o contador."""
        with self._uow() as uow:
            maquina = uow.maquina.obter()
            estado_de(maquina.estado).validar_operacao_de_manutencao("registrar a limpeza")
            maquina.preparos_desde_limpeza = 0
            maquina.ultima_limpeza = self._relogio.agora()
            return StatusDTO.de_modelo(maquina)

    def gerar_relatorio(self, inicio: date | None = None, fim: date | None = None) -> RelatorioDTO:
        """RN12: quantidade vendida e faturamento total e por bebida no período.

        O período é inclusivo e considera a data de criação do pedido. Entram
        apenas pedidos CONCLUIDOS: cancelados ficam de fora, e um pedido ainda
        em preparo só entra quando terminar.
        """
        de, ate = _intervalo(inicio, fim)
        with self._uow() as uow:
            sincronizar_preparo(uow, self._relogio.agora())
            return self._montar_relatorio(uow, inicio, fim, de, ate)

    @staticmethod
    def _montar_relatorio(
        uow: UnidadeDeTrabalho, inicio: date | None, fim: date | None, de: datetime, ate: datetime
    ) -> RelatorioDTO:
        vendas = {v.produto_id: v for v in uow.pedidos.vendas_concluidas(de, ate)}
        por_bebida = []
        for produto in uow.produtos.listar():
            venda = vendas.get(produto.id)
            por_bebida.append(
                VendaBebidaDTO(
                    produto_id=produto.id,
                    produto=produto.nome,
                    quantidade=venda.quantidade if venda else 0,
                    faturamento_centavos=venda.faturamento_centavos if venda else 0,
                )
            )
        return RelatorioDTO(
            inicio=inicio,
            fim=fim,
            quantidade_total=sum(v.quantidade for v in por_bebida),
            faturamento_total_centavos=sum(v.faturamento_centavos for v in por_bebida),
            por_bebida=por_bebida,
        )
