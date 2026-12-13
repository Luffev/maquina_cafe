# Declaração de contribuição individual

> Preencham uma seção por integrante. O texto deve bater com o histórico do Git
> (`git shortlog -sne` e `git log --author="Nome" --stat`).

## Integrante 1: NOME (nº USP)

- Módulos:
- Testes:
- Revisões de código:
- Documentação / vídeo:

## Integrante 2: NOME (nº USP)

- Módulos:
- Testes:
- Revisões de código:
- Documentação / vídeo:

## Integrante 3: NOME (nº USP)

- Módulos:
- Testes:
- Revisões de código:
- Documentação / vídeo:

<!-- Repita para os integrantes 4 e 5, se houver. -->

## Sugestão de divisão por módulo

Uma divisão que corresponde à estrutura do código, caso o grupo queira usar:

| Frente | Arquivos de código | Arquivos de teste |
|---|---|---|
| Domínio e padrão State | `app/dominio/*` | `tests/unitarios/*` |
| Cliente: crédito, pedidos, preparo | `app/servicos/cliente_servico.py`, `preparo.py`, `app/api/rotas_cliente.py` | `tests/servicos/test_cliente_servico.py`, `tests/integracao/test_api_cliente.py` |
| Operador: estoque, manutenção, relatório | `app/servicos/operador_servico.py`, `app/api/rotas_operador.py` | `tests/servicos/test_operador_servico.py`, `tests/integracao/test_api_operador.py` |
| Persistência e autenticação | `app/persistencia/*`, `app/servicos/autenticacao_servico.py`, `app/config.py` | `test_persistencia.py`, `test_autenticacao_servico.py` |
| Qualidade e documentação | `scripts/`, `docs/`, `README.md`, coleção Postman | `test_fluxo_enunciado.py` |
