# Documento de projeto

## 1. Arquitetura em camadas

| Camada | Pacote | Responsabilidade |
|---|---|---|
| API / controllers | `app/api` | Recebe a requisição HTTP, valida o formato (Pydantic), chama um serviço e converte o resultado ou o erro em resposta JSON. Nenhuma regra de negócio. |
| Serviços | `app/servicos` | Coordena cada caso de uso (pedir, cancelar, reabastecer...) dentro de uma transação. |
| Domínio | `app/dominio` | Regras puras, sem HTTP nem banco: estados da máquina, cálculo de consumo, dinheiro, exceções. |
| Persistência | `app/persistencia` | Modelos ORM, repositórios e unidade de trabalho (SQLAlchemy + SQLite). |

`app/main.py` é o ponto de montagem: cria o banco, os serviços e as rotas. Os
serviços recebem por injeção a fábrica de transações e o relógio, por isso os
testes trocam o relógio real por um relógio controlado.

## 2. Diagrama de classes e componentes

```mermaid
classDiagram
    direction TB

    class RotasCliente {
        <<API>>
        GET /produtos, /status, /pedidos/id
        POST /credito, /troco, /pedidos, /pedidos/id/cancelar
    }
    class RotasOperador {
        <<API>>
        POST /operador/login
        exigir_operador() token Bearer
        estoque, reabastecer, preco, manutencao, limpeza, relatorio
    }
    class TratadoresDeErro {
        <<API>>
        traduz ErroDominio em HTTP 400 a 503
    }

    class ClienteServico {
        listar_produtos()
        consultar_status()
        inserir_credito(valor)
        devolver_troco()
        criar_pedido(produto_id, acucar)
        consultar_pedido(id)
        cancelar_pedido(id)
    }
    class OperadorServico {
        consultar_estoque()
        reabastecer(item, quantidade)
        alterar_preco(produto_id, preco)
        entrar_manutencao()
        sair_manutencao()
        registrar_limpeza()
        gerar_relatorio(inicio, fim)
    }
    class AutenticacaoServico {
        login(usuario, senha)
        validar(token)
    }
    class sincronizar_preparo {
        <<função>>
        conclui o pedido cujo horário de término passou
    }

    class EstadoMaquina {
        <<State>>
        validar_insercao_credito()
        iniciar_preparo() NomeEstado
        finalizar_preparo(limpeza_pendente) NomeEstado
        cancelar_preparo() NomeEstado
        entrar_manutencao() NomeEstado
        sair_manutencao(limpeza_pendente) NomeEstado
        validar_operacao_de_manutencao(op)
    }
    class Pronta
    class Preparando
    class AguardandoLimpeza
    class Manutencao
    class Estoque {
        <<módulo>>
        calcular_consumo()
        itens_faltantes()
        bebida_disponivel()
    }
    class Relogio {
        <<Protocol>>
        agora() datetime
    }

    class FabricaUnidadeDeTrabalho {
        lock + transação (commit/rollback)
    }
    class UnidadeDeTrabalho
    class ProdutoRepositorio
    class ReservatorioRepositorio
    class MaquinaRepositorio
    class PedidoRepositorio
    class TokenRepositorio
    class ModelosORM {
        <<SQLite>>
        produtos, reservatorios, maquina, pedidos, tokens
    }

    RotasCliente --> ClienteServico
    RotasOperador --> OperadorServico
    RotasOperador --> AutenticacaoServico

    ClienteServico --> EstadoMaquina
    OperadorServico --> EstadoMaquina
    ClienteServico --> Estoque
    ClienteServico --> sincronizar_preparo
    OperadorServico --> sincronizar_preparo
    sincronizar_preparo --> EstadoMaquina
    ClienteServico --> Relogio
    OperadorServico --> Relogio
    AutenticacaoServico --> Relogio

    EstadoMaquina <|-- Pronta
    EstadoMaquina <|-- Preparando
    EstadoMaquina <|-- AguardandoLimpeza
    EstadoMaquina <|-- Manutencao

    ClienteServico --> FabricaUnidadeDeTrabalho
    OperadorServico --> FabricaUnidadeDeTrabalho
    AutenticacaoServico --> FabricaUnidadeDeTrabalho
    FabricaUnidadeDeTrabalho ..> UnidadeDeTrabalho : cria
    UnidadeDeTrabalho *-- ProdutoRepositorio
    UnidadeDeTrabalho *-- ReservatorioRepositorio
    UnidadeDeTrabalho *-- MaquinaRepositorio
    UnidadeDeTrabalho *-- PedidoRepositorio
    UnidadeDeTrabalho *-- TokenRepositorio
    PedidoRepositorio --> ModelosORM
    ProdutoRepositorio --> ModelosORM
```

Transições implementadas pelas classes de estado:

```mermaid
stateDiagram-v2
    [*] --> PRONTA
    PRONTA --> PREPARANDO : pedido aceito
    PREPARANDO --> PRONTA : fim do preparo (< 30) / cancelamento
    PREPARANDO --> AGUARDANDO_LIMPEZA : fim do 30º preparo
    PRONTA --> MANUTENCAO : operador entra
    AGUARDANDO_LIMPEZA --> MANUTENCAO : operador entra
    MANUTENCAO --> PRONTA : sai com limpeza feita
    MANUTENCAO --> AGUARDANDO_LIMPEZA : sai sem limpar
```

## 3. Decisões sobre padrões de projeto

### 3.1 State (aplicado): `app/dominio/estados.py`

**Problema.** Quase toda operação depende do estado da máquina, e a resposta
muda conforme o estado. Inserir crédito é aceito em PRONTA, recusado com 409
em PREPARANDO e com 503 em MANUTENCAO ou AGUARDANDO_LIMPEZA. Entrar em
manutenção vale a partir de PRONTA ou AGUARDANDO_LIMPEZA. Sair da manutenção
leva a PRONTA ou AGUARDANDO_LIMPEZA, conforme a limpeza pendente. São 4
estados e 7 operações. Escritas como `if` dentro dos serviços, essas regras
ficariam repetidas em vários métodos e seria fácil esquecer um caso.

**Como o padrão resolve.** Cada estado é uma classe (`Pronta`, `Preparando`,
`AguardandoLimpeza`, `Manutencao`) que herda de `EstadoMaquina`. A classe base
recusa tudo; cada subclasse sobrescreve só o que o estado permite e devolve o
próximo estado. O serviço apenas faz
`maquina.estado = estado_de(maquina.estado).entrar_manutencao()`. O erro
específico (código `MAQUINA_OCUPADA` → 409, `EM_MANUTENCAO` → 503) também é
decidido pelo estado.

**Benefícios.**
- A tabela de transições inteira está em um arquivo de 142 linhas.
- Testável sem banco: `tests/unitarios/test_estados.py` cobre cada
  combinação estado × operação.
- Os métodos de serviço ficaram curtos (complexidade ciclomática máxima 7).

**Custos.**
- Cinco classes onde um `if` resolveria casos isolados.
- O estado é gravado no banco como texto e reconstruído por `estado_de()`, uma
  conversão a mais. Os objetos de estado não guardam dados, então uma única
  instância de cada é compartilhada.

**Alternativa descartada.** Um dicionário `{(estado, operação): próximo_estado}`
é mais curto, mas não comporta as regras com parâmetro (limpeza pendente) nem a
escolha entre 409 e 503 sem voltar a usar `if`.

### 3.2 Repository + Unit of Work (aplicados): `app/persistencia/`

**Problema.** Um pedido mexe em quatro coisas: crédito, seis reservatórios,
novo registro de pedido e estado da máquina. Se uma falhar, nenhuma pode ficar
gravada. Além disso, o enunciado pede que as regras não fiquem misturadas com
detalhes de acesso ao banco.

**Como os padrões resolvem.** Cada repositório (`PedidoRepositorio`,
`ReservatorioRepositorio`...) concentra as consultas de uma tabela, e o SQL do
relatório (`GROUP BY`) fica em `PedidoRepositorio.vendas_concluidas`. A
`FabricaUnidadeDeTrabalho` abre uma sessão por operação, faz commit no sucesso
e rollback em qualquer exceção. Ela também segura um lock, porque a máquina é
um equipamento único e duas requisições simultâneas não podem gastar o mesmo
crédito.

**Benefícios.** Atomicidade sem código de transação nos serviços. Um erro de
negócio levantado no meio do caso de uso (por exemplo, estoque insuficiente)
desfaz tudo automaticamente. Os testes de serviço usam SQLite em memória sem
mudar o código.

**Custos.** Uma camada a mais. Por pragmatismo, os repositórios devolvem os
próprios modelos ORM em vez de objetos de domínio separados. Isso evita
classes de mapeamento duplicadas, mas faz os serviços conhecerem os modelos
SQLAlchemy. O lock global serializa todas as requisições, o que é adequado a
uma máquina física e inadequado para um sistema com muitos clientes.

### 3.3 Strategy (considerado, não aplicado)

Seria útil para políticas de preço (promoções, horário). O enunciado tem uma
única política, preço fixo por bebida alterado pelo operador. Uma interface
com uma única implementação só acrescentaria indireção, por isso o preço é um
campo do produto.

### 3.4 Factory (considerado, não aplicado)

As bebidas não têm comportamento diferente entre si, só dados diferentes
(receita, preço, tempo). Por isso são linhas da tabela `produtos` e não uma
hierarquia de classes. A receita é lida do banco e passada a
`calcular_consumo()`, sem nenhuma fábrica.

### 3.5 Outras decisões de projeto

- **Relógio injetado** (`Relogio`, um `Protocol`). O preparo termina por
  horário (RN04). Com o relógio injetado, os testes avançam o tempo sem `sleep`
  e a suíte de 238 testes roda em cerca de 8 s.
- **Status calculado na consulta** (sugestão do enunciado). O pedido guarda
  `previsao_termino`; toda operação chama `sincronizar_preparo()` antes de agir.
  Não há thread nem timer, e o comportamento continua correto após reiniciar a
  API no meio de um preparo.
- **Dinheiro em centavos inteiros**, para evitar erros de ponto flutuante
  (0,1 + 0,2 ≠ 0,3).
