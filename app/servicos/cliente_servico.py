"""Operações do cliente: cardápio, crédito, troco e pedidos (RN01 a RN06, RN10)."""

from datetime import timedelta

from app.dominio.dinheiro import formatar_reais, para_centavos
from app.dominio.estados import estado_de
from app.dominio.estoque import (
    bebida_disponivel,
    calcular_consumo,
    itens_faltantes,
    validar_porcoes_acucar,
)
from app.dominio.excecoes import (
    Conflito,
    CreditoInsuficiente,
    DadosInvalidos,
    LimiteExcedido,
    RecursoNaoEncontrado,
)
from app.dominio.pedido import StatusPedido
from app.dominio.regras import LIMITE_CREDITO, VALORES_CREDITO_ACEITOS
from app.dominio.relogio import Relogio
from app.persistencia.modelos import PedidoModelo, ProdutoModelo
from app.persistencia.unidade_trabalho import FabricaUoW, UnidadeDeTrabalho
from app.servicos.dtos import PedidoDTO, ProdutoDTO, ResultadoPedidoDTO, StatusDTO
from app.servicos.preparo import sincronizar_preparo


def obter_produto(uow: UnidadeDeTrabalho, produto_id: int) -> ProdutoModelo:
    """Busca a bebida ou lança 404."""
    produto = uow.produtos.obter(produto_id)
    if produto is None:
        raise RecursoNaoEncontrado(
            f"Bebida {produto_id} não existe.", codigo="PRODUTO_NAO_ENCONTRADO"
        )
    return produto


class ClienteServico:
    """Casos de uso do painel do cliente."""

    def __init__(self, fabrica_uow: FabricaUoW, relogio: Relogio) -> None:
        self._uow = fabrica_uow
        self._relogio = relogio

    def listar_produtos(self) -> list[ProdutoDTO]:
        """RN10: cardápio com preço, tempo de preparo e disponibilidade.

        Uma bebida está disponível se o estoque atual cobre sua receita e um
        copo (sem açúcar).
        """
        with self._uow() as uow:
            niveis = uow.reservatorios.niveis()
            return [
                ProdutoDTO.de_modelo(produto, bebida_disponivel(produto.receita(), niveis))
                for produto in uow.produtos.listar()
            ]

    def consultar_status(self) -> StatusDTO:
        """Estado da máquina e crédito atual."""
        with self._uow() as uow:
            sincronizar_preparo(uow, self._relogio.agora())
            return StatusDTO.de_modelo(uow.maquina.obter())

    def inserir_credito(self, valor: object) -> int:
        """RN01: soma um valor aceito ao crédito.

        Args:
            valor: valor em reais (0,50, 1, 2, 5, 10 ou 20).

        Returns:
            O crédito acumulado, em centavos.

        Raises:
            DadosInvalidos: valor não aceito.
            Conflito / MaquinaIndisponivel: máquina fora do estado PRONTA.
            LimiteExcedido: crédito passaria de R$ 50,00.
        """
        centavos = para_centavos(valor)
        if centavos not in VALORES_CREDITO_ACEITOS:
            aceitos = ", ".join(formatar_reais(v) for v in sorted(VALORES_CREDITO_ACEITOS))
            raise DadosInvalidos(
                f"Valor {formatar_reais(centavos)} não aceito. Aceitos: {aceitos}.",
                codigo="VALOR_NAO_ACEITO",
            )
        with self._uow() as uow:
            sincronizar_preparo(uow, self._relogio.agora())
            maquina = uow.maquina.obter()
            estado_de(maquina.estado).validar_insercao_credito()
            novo_credito = maquina.credito_centavos + centavos
            if novo_credito > LIMITE_CREDITO:
                raise LimiteExcedido(
                    f"O crédito não pode passar de {formatar_reais(LIMITE_CREDITO)}. "
                    f"Crédito atual: {formatar_reais(maquina.credito_centavos)}.",
                    codigo="LIMITE_CREDITO_EXCEDIDO",
                )
            maquina.credito_centavos = novo_credito
            return novo_credito

    def devolver_troco(self) -> int:
        """RN06: devolve todo o crédito restante e zera o crédito.

        Returns:
            O valor devolvido, em centavos.
        """
        with self._uow() as uow:
            maquina = uow.maquina.obter()
            devolvido = maquina.credito_centavos
            maquina.credito_centavos = 0
            return devolvido

    def criar_pedido(self, produto_id: int, acucar: int) -> ResultadoPedidoDTO:
        """RN02 a RN04: valida, cobra, consome o estoque e inicia o preparo.

        A ordem das verificações é: açúcar (400), bebida (404), estado da
        máquina (409/503), crédito (402) e estoque (409).
        """
        validar_porcoes_acucar(acucar)
        agora = self._relogio.agora()
        with self._uow() as uow:
            produto = obter_produto(uow, produto_id)
            sincronizar_preparo(uow, agora)
            maquina = uow.maquina.obter()
            proximo_estado = estado_de(maquina.estado).iniciar_preparo()
            if maquina.credito_centavos < produto.preco_centavos:
                raise CreditoInsuficiente(
                    f"Crédito de {formatar_reais(maquina.credito_centavos)} não cobre o "
                    f"preço de {formatar_reais(produto.preco_centavos)}."
                )
            consumo = calcular_consumo(produto.receita(), acucar)
            faltantes = itens_faltantes(consumo, uow.reservatorios.niveis())
            if faltantes:
                raise Conflito(
                    "Estoque insuficiente de: " + ", ".join(faltantes) + ".",
                    codigo="ESTOQUE_INSUFICIENTE",
                )
            uow.reservatorios.debitar(consumo)
            maquina.credito_centavos -= produto.preco_centavos
            pedido = uow.pedidos.adicionar(
                PedidoModelo(
                    produto_id=produto.id,
                    produto_nome=produto.nome,
                    acucar=acucar,
                    preco_centavos=produto.preco_centavos,
                    status=StatusPedido.EM_PREPARO.value,
                    criado_em=agora,
                    previsao_termino=agora + timedelta(seconds=produto.tempo_preparo_s),
                )
            )
            maquina.estado = proximo_estado.value
            maquina.pedido_atual_id = pedido.id
            return ResultadoPedidoDTO(PedidoDTO.de_modelo(pedido), maquina.credito_centavos)

    def consultar_pedido(self, pedido_id: int) -> PedidoDTO:
        """Consulta um pedido, já com o status recalculado (RN04)."""
        with self._uow() as uow:
            sincronizar_preparo(uow, self._relogio.agora())
            return PedidoDTO.de_modelo(self._obter_pedido(uow, pedido_id))

    def cancelar_pedido(self, pedido_id: int) -> ResultadoPedidoDTO:
        """RN05: cancela um pedido EM_PREPARO e devolve o valor ao crédito.

        Os ingredientes já consumidos não voltam ao estoque.
        """
        agora = self._relogio.agora()
        with self._uow() as uow:
            sincronizar_preparo(uow, agora)
            pedido = self._obter_pedido(uow, pedido_id)
            if pedido.status != StatusPedido.EM_PREPARO:
                raise Conflito(
                    f"O pedido {pedido_id} está {pedido.status} e não pode ser cancelado.",
                    codigo="PEDIDO_NAO_CANCELAVEL",
                )
            maquina = uow.maquina.obter()
            maquina.estado = estado_de(maquina.estado).cancelar_preparo().value
            maquina.pedido_atual_id = None
            maquina.credito_centavos += pedido.preco_centavos
            pedido.status = StatusPedido.CANCELADO.value
            pedido.finalizado_em = agora
            return ResultadoPedidoDTO(PedidoDTO.de_modelo(pedido), maquina.credito_centavos)

    @staticmethod
    def _obter_pedido(uow: UnidadeDeTrabalho, pedido_id: int) -> PedidoModelo:
        pedido = uow.pedidos.obter(pedido_id)
        if pedido is None:
            raise RecursoNaoEncontrado(
                f"Pedido {pedido_id} não existe.", codigo="PEDIDO_NAO_ENCONTRADO"
            )
        return pedido
