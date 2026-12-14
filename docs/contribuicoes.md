# Declaração de contribuição individual

## Observação sobre o histórico de desenvolvimento

O projeto foi desenvolvido de forma colaborativa antes de sua publicação no GitHub. Durante esse período, os integrantes trabalharam conjuntamente na implementação, discussão e revisão das funcionalidades, utilizando um ambiente de desenvolvimento compartilhado.

Por esse motivo, a distribuição das contribuições individuais apresentada neste documento não corresponde necessariamente à autoria registrada no histórico de commits do repositório. Os commits refletem o processo de versionamento realizado após o início do desenvolvimento no GitHub, enquanto esta declaração busca representar as responsabilidades e atividades efetivamente desempenhadas por cada integrante ao longo de todo o projeto.

Ressaltamos que a divisão apresentada considera o trabalho realizado durante todo o desenvolvimento, incluindo a implementação dos módulos, testes, integração, documentação e demais atividades relacionadas ao projeto.

## Lucas

- Módulos:
  - Implementação das regras de negócio do domínio (`app/dominio/*`).
  - Implementação dos estados da máquina utilizando o padrão State.
  - Desenvolvimento das funcionalidades do cliente, incluindo inserção de crédito, consulta de produtos, criação e cancelamento de pedidos (`app/servicos/cliente_servico.py`).
  - Implementação da lógica de sincronização e conclusão dos preparos (`app/servicos/preparo.py`).
  - Desenvolvimento das rotas HTTP relacionadas ao cliente (`app/api/rotas_cliente.py`).

- Testes:
  - Testes unitários das regras de domínio (`tests/unitarios/test_dinheiro.py`, `test_estados.py`, `test_estoque.py`).
  - Testes dos serviços do cliente (`tests/servicos/test_cliente_servico.py`).
  - Testes de integração das funcionalidades do cliente (`tests/integracao/test_api_cliente.py`).

- Revisões de código:
  - Revisão e integração dos componentes relacionados ao domínio e às funcionalidades do cliente.

- Documentação / vídeo:
  - Elaboração e apresentação do vídeo demonstrativo do projeto.

## Pablo

- Módulos:
  - Desenvolvimento dos serviços relacionados às operações do operador (`app/servicos/operador_servico.py`).
  - Implementação do sistema de autenticação e validação de acesso (`app/servicos/autenticacao_servico.py`).
  - Desenvolvimento das rotas de gerenciamento do operador (`app/api/rotas_operador.py`).
  - Implementação da camada de persistência, incluindo modelos, repositórios, banco de dados e unidade de trabalho (`app/persistencia/*`).

- Testes:
  - Testes dos serviços do operador (`tests/servicos/test_operador_servico.py`).
  - Testes de autenticação (`tests/servicos/test_autenticacao_servico.py`).
  - Testes de integração das operações do operador (`tests/integracao/test_api_operador.py`).
  - Testes de persistência (`tests/integracao/test_persistencia.py`).

- Revisões de código:
  - Revisão e integração dos componentes de persistência, autenticação e operações do operador.

- Documentação / vídeo:
  - Contribuição para a documentação técnica dos componentes desenvolvidos.

## Andressa

- Módulos:
  - Desenvolvimento e organização dos esquemas de validação e estruturação das requisições e respostas da API (`app/api/esquemas.py`).
  - Implementação do tratamento padronizado de erros e dependências da API (`app/api/erros.py`, `app/api/dependencias.py`).
  - Desenvolvimento da configuração e inicialização da aplicação (`app/config.py`, `app/main.py`).
  - Implementação dos objetos de transferência de dados (DTOs) utilizados pelos serviços (`app/servicos/dtos.py`).
  - Organização e elaboração da documentação técnica do projeto, incluindo README, documento de arquitetura e decisões de projeto (`README.md`, `docs/documento_projeto.md`).
  - Organização dos relatórios de qualidade e ferramentas de análise estática (`scripts/`, `docs/qualidade/`, `docs/relatorio_qualidade.md`).

- Testes:
  - Testes de configuração e tratamento de erros (`tests/unitarios/test_config_e_erros.py`).
  - Estruturação dos testes e configurações compartilhadas (`tests/conftest.py`).
  - Testes de integração do fluxo completo do enunciado (`tests/integracao/test_fluxo_enunciado.py`).

- Revisões de código:
  - Revisão da integração entre as camadas da aplicação e padronização das estruturas compartilhadas.

- Documentação / vídeo:
  - Elaboração e organização da documentação técnica e dos relatórios de qualidade.
