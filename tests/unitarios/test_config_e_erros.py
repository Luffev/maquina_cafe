"""Leitura de configuração e mapeamento de erros de domínio para HTTP."""

from datetime import datetime

import pytest

from app.api.erros import status_http
from app.config import Configuracao, ConfiguracaoInvalida
from app.dominio import excecoes as e
from app.dominio.relogio import RelogioSistema


def test_le_configuracao_do_ambiente():
    config = Configuracao.do_ambiente(
        {
            "OPERADOR_USUARIO": " admin ",
            "OPERADOR_SENHA": "s3nh4",
            "DATABASE_URL": "sqlite:///x.db",
            "TOKEN_VALIDADE_MINUTOS": "15",
        }
    )
    assert config == Configuracao("admin", "s3nh4", "sqlite:///x.db", 15)


def test_usa_valores_padrao_opcionais():
    config = Configuracao.do_ambiente({"OPERADOR_USUARIO": "a", "OPERADOR_SENHA": "b"})
    assert config.database_url == "sqlite:///./maquina_cafe.db"
    assert config.token_validade_minutos == 480


@pytest.mark.parametrize(
    "ambiente",
    [
        {},
        {"OPERADOR_USUARIO": "a"},
        {"OPERADOR_SENHA": "b"},
        {"OPERADOR_USUARIO": "  ", "OPERADOR_SENHA": "b"},
        {"OPERADOR_USUARIO": "a", "OPERADOR_SENHA": "b", "TOKEN_VALIDADE_MINUTOS": "x"},
        {"OPERADOR_USUARIO": "a", "OPERADOR_SENHA": "b", "TOKEN_VALIDADE_MINUTOS": "0"},
    ],
)
def test_configuracao_invalida_falha_na_inicializacao(ambiente):
    with pytest.raises(ConfiguracaoInvalida):
        Configuracao.do_ambiente(ambiente)


@pytest.mark.parametrize(
    ("erro", "codigo_http"),
    [
        (e.RecursoNaoEncontrado, 404),
        (e.DadosInvalidos, 400),
        (e.CreditoInsuficiente, 402),
        (e.Conflito, 409),
        (e.MaquinaIndisponivel, 503),
        (e.NaoAutorizado, 401),
        (e.LimiteExcedido, 422),
        (e.ErroDominio, 500),
    ],
)
def test_cada_categoria_de_erro_tem_seu_codigo_http(erro, codigo_http):
    assert status_http(erro("x")) == codigo_http


def test_erro_usa_codigo_padrao_da_classe_quando_omitido():
    assert e.CreditoInsuficiente("x").codigo == "CREDITO_INSUFICIENTE"
    assert e.Conflito("x", codigo="MAQUINA_OCUPADA").codigo == "MAQUINA_OCUPADA"


def test_relogio_do_sistema_tem_precisao_de_segundos():
    agora = RelogioSistema().agora()
    assert agora.microsecond == 0
    assert abs((datetime.now() - agora).total_seconds()) < 2
