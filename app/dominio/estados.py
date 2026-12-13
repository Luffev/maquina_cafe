"""Estados da máquina, implementados com o padrão State.

Cada estado decide quais operações aceita e para qual estado a máquina vai.
Assim as regras RN02, RN04, RN05, RN07, RN08 e RN09 ficam em um só lugar,
em vez de espalhadas em ``if`` pelos serviços.

Os objetos de estado não guardam dados: o estado é persistido no banco pelo
seu nome (``NomeEstado``) e reconstruído com :func:`estado_de`.
"""

from enum import StrEnum

from app.dominio.excecoes import Conflito, MaquinaIndisponivel


class NomeEstado(StrEnum):
    """Nomes persistidos dos estados da máquina."""

    PRONTA = "PRONTA"
    PREPARANDO = "PREPARANDO"
    AGUARDANDO_LIMPEZA = "AGUARDANDO_LIMPEZA"
    MANUTENCAO = "MANUTENCAO"


class EstadoMaquina:
    """Comportamento padrão: toda operação é recusada.

    As subclasses sobrescrevem apenas o que o estado permite.
    """

    nome: NomeEstado

    def validar_insercao_credito(self) -> None:
        """RN01: verifica se a máquina aceita crédito agora."""
        raise self._indisponivel()

    def iniciar_preparo(self) -> NomeEstado:
        """RN02/RN04: aceita um pedido e devolve o próximo estado."""
        raise self._indisponivel()

    def finalizar_preparo(self, limpeza_pendente: bool) -> NomeEstado:
        """RN04/RN07: conclui o preparo em andamento."""
        raise self._operacao_invalida("finalizar preparo")

    def cancelar_preparo(self) -> NomeEstado:
        """RN05: cancela o preparo em andamento."""
        raise self._operacao_invalida("cancelar preparo")

    def entrar_manutencao(self) -> NomeEstado:
        """RN08: entra no modo de manutenção."""
        raise self._operacao_invalida("entrar em manutenção")

    def sair_manutencao(self, limpeza_pendente: bool) -> NomeEstado:
        """RN08: sai do modo de manutenção."""
        raise Conflito("A máquina não está em manutenção.", codigo="FORA_DE_MANUTENCAO")

    def validar_operacao_de_manutencao(self, operacao: str) -> None:
        """RN07/RN09: reabastecer e limpar só são permitidos em manutenção."""
        raise Conflito(
            f"Só é possível {operacao} com a máquina em manutenção.",
            codigo="FORA_DE_MANUTENCAO",
        )

    def _indisponivel(self) -> Exception:
        return Conflito(f"Operação não permitida no estado {self.nome}.", codigo="ESTADO_INVALIDO")

    def _operacao_invalida(self, operacao: str) -> Exception:
        return Conflito(
            f"Não é possível {operacao} no estado {self.nome}.", codigo="ESTADO_INVALIDO"
        )


class Pronta(EstadoMaquina):
    """Aceita crédito e pedidos."""

    nome = NomeEstado.PRONTA

    def validar_insercao_credito(self) -> None:
        return None

    def iniciar_preparo(self) -> NomeEstado:
        return NomeEstado.PREPARANDO

    def entrar_manutencao(self) -> NomeEstado:
        return NomeEstado.MANUTENCAO


class Preparando(EstadoMaquina):
    """Há uma bebida em preparo; novos pedidos e crédito são recusados."""

    nome = NomeEstado.PREPARANDO

    def _indisponivel(self) -> Exception:
        return Conflito("A máquina está preparando outra bebida.", codigo="MAQUINA_OCUPADA")

    def finalizar_preparo(self, limpeza_pendente: bool) -> NomeEstado:
        return NomeEstado.AGUARDANDO_LIMPEZA if limpeza_pendente else NomeEstado.PRONTA

    def cancelar_preparo(self) -> NomeEstado:
        return NomeEstado.PRONTA


class AguardandoLimpeza(EstadoMaquina):
    """Limite de preparos atingido; pedidos bloqueados até a limpeza."""

    nome = NomeEstado.AGUARDANDO_LIMPEZA

    def _indisponivel(self) -> Exception:
        return MaquinaIndisponivel(
            "A máquina aguarda limpeza obrigatória.", codigo="AGUARDANDO_LIMPEZA"
        )

    def entrar_manutencao(self) -> NomeEstado:
        return NomeEstado.MANUTENCAO


class Manutencao(EstadoMaquina):
    """Operador reabastecendo ou limpando; pedidos bloqueados."""

    nome = NomeEstado.MANUTENCAO

    def _indisponivel(self) -> Exception:
        return MaquinaIndisponivel("A máquina está em manutenção.", codigo="EM_MANUTENCAO")

    def entrar_manutencao(self) -> NomeEstado:
        raise Conflito("A máquina já está em manutenção.", codigo="JA_EM_MANUTENCAO")

    def sair_manutencao(self, limpeza_pendente: bool) -> NomeEstado:
        return NomeEstado.AGUARDANDO_LIMPEZA if limpeza_pendente else NomeEstado.PRONTA

    def validar_operacao_de_manutencao(self, operacao: str) -> None:
        return None


_ESTADOS: dict[NomeEstado, EstadoMaquina] = {
    estado.nome: estado for estado in (Pronta(), Preparando(), AguardandoLimpeza(), Manutencao())
}


def estado_de(nome: str) -> EstadoMaquina:
    """Devolve o objeto de estado correspondente ao nome persistido."""
    return _ESTADOS[NomeEstado(nome)]
