# API REST da Máquina de Café

## Integrantes

| Nome | Nº USP | GitHub |
|---|---|---|
| Lucas Fernandes Antunes | 15471592 | @Luffev |
| Pablo Maciel | 14778630 | @Pabl0Maciel |
| Andressa Nardy | 15415887 | @Andressa-Nardy |

Back-end de uma máquina de café automática, desenvolvido para a disciplina
Engenharia de Sistemas de Informação (EACH-USP). Todas as regras da máquina
(cardápio, estoque, crédito, preparo, manutenção e relatório) ficam na API; o
painel físico seria apenas um cliente.

- **Stack:** Python 3.11+, FastAPI, SQLAlchemy 2, SQLite, Pydantic 2
- **Testes:** pytest + pytest-cov: 242 testes, cobertura de 99,7 %
- **Qualidade:** ruff (0 violações), radon (complexidade média 1,7, nota A)
- **Documentação da API:** Swagger em `/docs`, OpenAPI em `docs/openapi.json`, coleção Postman em `docs/postman/`

## Documentos de entrega

| Entrega | Onde |
|---|---|
| 1. README | este arquivo |
| 2. Documentação da API e fluxo completo | Swagger (`/docs`) e `docs/postman/maquina-cafe.postman_collection.json` |
| 3. Relatório de qualidade | [`docs/relatorio_qualidade.md`](docs/relatorio_qualidade.md) e saídas brutas em `docs/qualidade/` |
| 4. Documento de projeto (padrões e diagrama) | [`docs/documento_projeto.md`](docs/documento_projeto.md) |
| 5. Histórico de contribuições | `git log` / aba *Insights → Contributors* do GitHub |
| 6. Declaração individual | [`docs/contribuicoes.md`](docs/contribuicoes.md) |
| 7. Vídeo | roteiro em [`docs/roteiro_video.md`](docs/roteiro_video.md) |

## Como rodar

Pré-requisito: Python 3.11 ou mais recente.

```bash
# 1. Ambiente e dependências
python3 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

# 2. Credenciais do operador (obrigatórias; não há senha padrão no código)
export OPERADOR_USUARIO=operador        # Windows PowerShell: $env:OPERADOR_USUARIO="operador"
export OPERADOR_SENHA=troque-esta-senha #                     $env:OPERADOR_SENHA="troque-esta-senha"

# 3. Subir a API
uvicorn app.main:criar_app --factory --reload
```

Abra <http://localhost:8000/docs>. Na primeira execução é criado o arquivo
`maquina_cafe.db` com os reservatórios cheios; nas seguintes, o estado salvo é
mantido. Para começar do zero, apague o arquivo.

Variáveis de ambiente (veja `.env.example`):

| Variável | Obrigatória | Padrão |
|---|---|---|
| `OPERADOR_USUARIO` | sim | - |
| `OPERADOR_SENHA` | sim | - |
| `DATABASE_URL` | não | `sqlite:///./maquina_cafe.db` |
| `TOKEN_VALIDADE_MINUTOS` | não | `480` |

Sem as credenciais a aplicação não sobe e mostra
`Defina as variáveis de ambiente OPERADOR_USUARIO e OPERADOR_SENHA.`

### Exemplo com curl

```bash
curl -X POST localhost:8000/credito -H 'Content-Type: application/json' -d '{"valor": 10}'
curl -X POST localhost:8000/pedidos -H 'Content-Type: application/json' -d '{"produtoId": 4, "acucar": 2}'
curl localhost:8000/pedidos/1
curl -X POST localhost:8000/troco

TOKEN=$(curl -s -X POST localhost:8000/operador/login -H 'Content-Type: application/json' \
  -d '{"usuario":"operador","senha":"troque-esta-senha"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl localhost:8000/operador/estoque -H "Authorization: Bearer $TOKEN"
```

### Coleção Postman

Importe `docs/postman/maquina-cafe.postman_collection.json`, ajuste as
variáveis `usuario` e `senha` da coleção e rode com o *Collection Runner*,
partindo de um banco novo. São 29 requisições, cada uma com asserções, que
percorrem o fluxo do enunciado, o operador e os erros. Pela linha de comando:
`npx newman run docs/postman/maquina-cafe.postman_collection.json`.

## Como testar

```bash
pytest --cov                    # testes + cobertura (falha se < 75 %)
ruff check app tests            # análise estática
./scripts/gerar_relatorios.sh   # regenera docs/qualidade/ e docs/openapi.json
```

Também há atalhos no `Makefile`: `make instalar`, `make rodar`,
`make testar`, `make lint`, `make relatorios`.

Os testes usam um relógio controlado (`RelogioFalso` em `tests/conftest.py`),
então os tempos de preparo são simulados sem `sleep`.

## Estrutura

```
app/
├── main.py                 # monta a aplicação (banco, serviços, rotas)
├── config.py               # variáveis de ambiente
├── api/                    # controllers HTTP, esquemas JSON, tratamento de erros
├── servicos/               # casos de uso (cliente, operador, autenticação, preparo)
├── dominio/                # regras puras: estados (State), estoque, dinheiro, exceções
└── persistencia/           # modelos ORM, repositórios, unidade de trabalho
tests/
├── unitarios/              # domínio isolado
├── servicos/               # casos de uso com SQLite em memória
└── integracao/             # HTTP ponta a ponta e persistência entre reinícios
docs/                       # relatórios, documento de projeto, Postman, OpenAPI
```

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| GET | `/produtos` | Cardápio com preço, tempo de preparo, ingredientes e disponibilidade |
| GET | `/status` | Estado da máquina, crédito, pedido atual, preparos desde a limpeza |
| POST | `/credito` | `{"valor": 10.00}` |
| POST | `/troco` | Devolve todo o crédito |
| POST | `/pedidos` | `{"produtoId": 4, "acucar": 2}` (açúcar opcional, padrão 0) |
| GET | `/pedidos/{id}` | Pedido e status |
| POST | `/pedidos/{id}/cancelar` | Cancela pedido EM_PREPARO |
| POST | `/operador/login` | `{"usuario": "...", "senha": "..."}` → token |
| GET | `/operador/estoque` | Reservatórios e alertas de nível baixo |
| POST | `/operador/estoque/reabastecer` | `{"item": "leite", "quantidade": 100}` |
| PUT | `/operador/produtos/{id}/preco` | `{"preco": 5.00}` |
| POST | `/operador/manutencao` | `{"acao": "entrar"}` ou `{"acao": "sair"}` |
| POST | `/operador/limpeza` | Registra a limpeza |
| GET | `/operador/relatorio` | `?inicio=2026-03-01&fim=2026-03-31` (opcionais, inclusivos) |

Rotas `/operador/*` (exceto login) exigem `Authorization: Bearer <token>`.

### Erros

Todas as respostas de erro têm o formato
`{"erro": "CODIGO", "mensagem": "texto"}` (validações trazem também `detalhes`).

| HTTP | Códigos `erro` |
|---|---|
| 400 | `DADOS_INVALIDOS`, `VALOR_NAO_ACEITO`, `ACUCAR_INVALIDO`, `PRECO_INVALIDO`, `ITEM_INVALIDO`, `QUANTIDADE_INVALIDA`, `PERIODO_INVALIDO` |
| 401 | `NAO_AUTORIZADO`, `CREDENCIAIS_INVALIDAS` |
| 402 | `CREDITO_INSUFICIENTE` |
| 404 | `PRODUTO_NAO_ENCONTRADO`, `PEDIDO_NAO_ENCONTRADO`, `ROTA_NAO_ENCONTRADA` |
| 409 | `MAQUINA_OCUPADA`, `ESTOQUE_INSUFICIENTE`, `PEDIDO_NAO_CANCELAVEL`, `FORA_DE_MANUTENCAO`, `JA_EM_MANUTENCAO`, `ESTADO_INVALIDO` |
| 422 | `CAPACIDADE_EXCEDIDA`, `LIMITE_CREDITO_EXCEDIDO` |
| 503 | `EM_MANUTENCAO`, `AGUARDANDO_LIMPEZA` |

## Decisões técnicas

**Tecnologia.** FastAPI gera o Swagger a partir dos próprios tipos do código,
o que mantém a documentação sincronizada. SQLite dispensa servidor de banco e
cumpre o requisito de persistência em um único arquivo.

**Interpretações das regras** (pontos que o enunciado deixa em aberto):

| Situação | Decisão |
|---|---|
| Crédito durante o preparo | Recusado com 409 (`MAQUINA_OCUPADA`). O enunciado diz que PRONTA aceita crédito; com isso, a devolução de um cancelamento nunca faz o crédito passar de R$ 50,00. |
| Crédito em manutenção ou aguardando limpeza | 503, igual aos pedidos. |
| Crédito acima de R$ 50,00 | 422 `LIMITE_CREDITO_EXCEDIDO`: é um limite violado, como o de capacidade. O crédito não é alterado. |
| Troco | Permitido em qualquer estado (RN06 diz "a qualquer momento"). |
| Ordem das validações do pedido | Açúcar (400) → bebida (404) → estado da máquina (409/503) → crédito (402) → estoque (409). Assim, durante um preparo o cliente sempre recebe "máquina ocupada", como no exemplo do enunciado. |
| Disponibilidade no cardápio | Considera receita e copo, sem açúcar, e não depende do estado da máquina (RN10: "se há estoque"). |
| Reabastecer/limpar fora de manutenção | 409 `FORA_DE_MANUTENCAO`. |
| Relatório | Conta só pedidos CONCLUIDOS, pelo dia de criação, com datas inclusivas. Um pedido ainda em preparo entra quando terminar. Lista as cinco bebidas, inclusive as sem venda. |
| Alteração de preço | Vale para novos pedidos; o pedido guarda o preço cobrado. |
| Validação de formato | Erros do Pydantic viram 400 (o FastAPI usaria 422), para seguir a tabela do enunciado. |
| Horários | Horário local, sem fuso, com precisão de segundos, como no exemplo `2026-03-10T14:30:12`. |

**Implementação:**
- Dinheiro em centavos inteiros no banco e no domínio; convertido para reais só no JSON.
- Status do preparo calculado na consulta, a partir de `previsao_termino` (sem timer). Continua correto se a API for reiniciada no meio de um preparo.
- Cada operação roda em uma transação com lock (unidade de trabalho): pedidos simultâneos não gastam o mesmo crédito, e um erro desfaz tudo.
- Token de operador aleatório de 256 bits; o banco guarda apenas o hash SHA-256. Validade configurável; tokens sobrevivem a reinícios. A senha é comparada em tempo constante.
- Padrões de projeto: State (estados da máquina) e Repository + Unit of Work (persistência). Strategy e Factory foram avaliados e descartados; justificativa em `docs/documento_projeto.md`.

**Limitações conhecidas:** um único operador, sem troca de senha; o lock
global serializa as requisições, o que basta para uma máquina e não serviria
para um sistema com muitas máquinas; o banco é criado com `create_all`, sem
ferramenta de migração.
