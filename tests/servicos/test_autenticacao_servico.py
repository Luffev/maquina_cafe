"""RN11: autenticação do operador por token."""

import pytest

from app.dominio.excecoes import NaoAutorizado
from app.servicos.autenticacao_servico import hash_token
from tests.conftest import INICIO, SENHA, USUARIO


def test_login_valido_gera_token_aceito(autenticacao, relogio):
    sessao = autenticacao.login(USUARIO, SENHA)
    assert len(sessao.token) >= 32
    assert (sessao.expira_em - relogio.agora()).total_seconds() == 30 * 60
    autenticacao.validar(sessao.token)


def test_cada_login_gera_um_token_diferente(autenticacao):
    assert autenticacao.login(USUARIO, SENHA).token != autenticacao.login(USUARIO, SENHA).token


@pytest.mark.parametrize(("usuario", "senha"), [(USUARIO, "errada"), ("outro", SENHA), ("", "")])
def test_credenciais_erradas(autenticacao, usuario, senha):
    with pytest.raises(NaoAutorizado) as excecao:
        autenticacao.login(usuario, senha)
    assert excecao.value.codigo == "CREDENCIAIS_INVALIDAS"


@pytest.mark.parametrize("token", [None, "", "token-inventado"])
def test_token_ausente_ou_desconhecido(autenticacao, token):
    with pytest.raises(NaoAutorizado) as excecao:
        autenticacao.validar(token)
    assert excecao.value.codigo == "NAO_AUTORIZADO"


def test_token_vale_ate_um_segundo_antes_de_expirar(autenticacao, relogio):
    token = autenticacao.login(USUARIO, SENHA).token
    relogio.avancar(30 * 60 - 1)
    autenticacao.validar(token)
    relogio.avancar(1)
    with pytest.raises(NaoAutorizado):
        autenticacao.validar(token)


def test_tokens_expirados_sao_apagados_no_proximo_login(autenticacao, fabrica_uow, relogio):
    antigo = autenticacao.login(USUARIO, SENHA).token
    relogio.avancar(31 * 60)
    autenticacao.login(USUARIO, SENHA)
    with fabrica_uow() as uow:
        # Consultando no instante do login original: só daria True se a linha ainda existisse.
        assert not uow.tokens.existe_valido(hash_token(antigo), INICIO)
