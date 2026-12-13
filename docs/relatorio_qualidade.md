# Relatório de qualidade

Números gerados por `./scripts/gerar_relatorios.sh` (saídas completas em
`docs/qualidade/`). Ambiente: Python 3.11, pytest 9.2, pytest-cov 7.1,
ruff 0.17, radon 6.0.

## 1. Testes automatizados

| Conjunto | Pasta | Testes | O que exercita |
|---|---|---:|---|
| Unitários | `tests/unitarios` | 84 | Domínio puro: estados, consumo, dinheiro, configuração, mapeamento de erros |
| Serviços | `tests/servicos` | 89 | Casos de uso com SQLite em memória e relógio controlado |
| Integração | `tests/integracao` | 69 | Requisições HTTP completas, persistência entre reinícios, OpenAPI |
| **Total** | | **242** | 242 aprovados, 0 falhas, ~8 s |

Além disso, a coleção Postman (`docs/postman/`) foi executada com o Newman
contra o servidor real: 29 requisições, 60 asserções, 0 falhas.

### Cobertura (pytest-cov, linhas e ramos)

| Métrica | Valor |
|---|---:|
| Comandos | 931 (2 não executados) |
| Ramos | 66 (1 parcial) |
| **Cobertura total** | **99,70 %** (mínimo exigido: 75 %) |

As duas linhas não cobertas são caminhos defensivos:
`estados.py:65` (mensagem genérica da classe base, que todas as subclasses
sobrescrevem) e `banco.py:25` (ramo para bancos diferentes de SQLite). O
`pyproject.toml` faz a suíte falhar se a cobertura cair abaixo de 75 %.

### Critérios de teste funcional (caixa-preta)

Os casos foram derivados das regras de negócio, não do código:

| Critério | Onde foi aplicado | Exemplos de casos |
|---|---|---|
| Partição de equivalência | Valores de crédito, itens de estoque, credenciais | Cada valor aceito (0,50 … 20) × inválidos (0, 0,25, 3, 50, texto, negativo) |
| Análise de valor-limite | Açúcar, teto de crédito, capacidade, alerta, tempo de preparo, 30 preparos, validade do token | Açúcar −1/0/3/4; crédito exatamente R$ 50,00 e +0,50; leite 500+500 aceito e 500+501 recusado; água 399 (alerta) e 400 (sem alerta); pedido EM_PREPARO aos 4 s e CONCLUIDO aos 5 s; 29 preparos → PRONTA e 30 → AGUARDANDO_LIMPEZA; token válido 1 s antes de expirar |
| Tabela de transição de estados | Padrão State | Cada um dos 4 estados × 7 operações, incluindo as transições proibidas |
| Tabela de decisão | Criação de pedido | Combinações de estado, crédito e estoque: máquina ocupada tem precedência sobre crédito insuficiente; estoque insuficiente não cobra nem consome |
| Teste de cenário | Fluxo do enunciado | `test_fluxo_enunciado.py` reproduz os 9 passos da seção 5 e confere os mesmos números (crédito R$ 3,50; água 1960, café 492, leite 900...) |
| Códigos de erro | Tabela da seção 2 | Um teste por linha da tabela: 400, 401, 402, 404, 409, 422, 503 |

## 2. Análise estática

### Ruff (code smells, estilo, bugs prováveis)

Regras ativas: pycodestyle, pyflakes, isort, bugbear, mccabe, pep8-naming,
pyupgrade, simplify, pylint e regras próprias do ruff.

**Resultado: 0 violações** em `app/` e `tests/`; formatação verificada com
`ruff format --check`.

Regras desligadas de propósito, com justificativa no `pyproject.toml`:
`N815` (campos camelCase fazem parte do contrato JSON), `N818` (exceções com
nomes em português), `RUF001-003` (acentos), `B008` (padrão `Depends`/`Query`
do FastAPI).

**Problemas que a análise e a revisão apontaram e que foram corrigidos:**

| Problema | Correção |
|---|---|
| Cálculo de disponibilidade da bebida duplicado em dois serviços | Extraído para `estoque.bebida_disponivel()` |
| Tipo `FabricaUoW` definido no serviço do cliente, criando dependência entre serviços | Movido para `persistencia/unidade_trabalho.py` |
| Número mágico `401` no tratador de erros (PLR2004) | Trocado por `status.HTTP_401_UNAUTHORIZED` |
| Imports fora do topo do arquivo em teste (PLC0415) | Movidos para o topo |
| Testes acessando atributo privado `_relogio` do serviço | Passaram a usar a fixture `relogio` |
| Função auxiliar privada `_hash` importada por teste | Tornada pública (`hash_token`) e documentada |

### Radon: complexidade ciclomática (CC)

| Métrica | Valor |
|---|---:|
| Blocos analisados (funções, métodos, classes) | 194 |
| Complexidade média | **1,72 (nota A)** |
| Blocos nota A (CC 1-5) | 190 |
| Blocos nota B (CC 6-10) | 4 |
| Blocos nota C ou pior | 0 |
| Maior CC | 7 (`Configuracao`, `OperadorServico._montar_relatorio`) |

O limite configurado no ruff (`max-complexity = 8`) impede que uma função
passe de 8.

### Radon: índice de manutenibilidade (MI)

Todos os 29 arquivos de `app/` têm **nota A** (MI ≥ 20). Os menores valores
são de arquivos declarativos longos, sem lógica: `api/esquemas.py` (45,1),
`persistencia/repositorios.py` (47,3) e `persistencia/modelos.py` (49,0).
Os módulos de regra ficaram altos: `dominio/estados.py` 100,
`servicos/preparo.py` 79,9, `dominio/dinheiro.py` 85,8.

### Tamanho

| | SLOC |
|---|---:|
| Código de produção (`app/`) | 1 344 |
| Código de teste (`tests/`) | 1 066 |

## 3. Como reproduzir

```bash
./scripts/gerar_relatorios.sh   # ou: make relatorios
```
