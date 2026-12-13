# Roteiro sugerido para o vídeo (12 a 14 min)

| Tempo | Conteúdo | O que mostrar |
|---|---|---|
| 0:00-1:00 | Apresentação | Grupo, tecnologia (Python, FastAPI, SQLite) e objetivo |
| 1:00-3:30 | Arquitetura | Diagrama em `docs/documento_projeto.md`; pastas `api`, `servicos`, `dominio`, `persistencia` |
| 3:30-5:30 | Padrão State | `app/dominio/estados.py`: classe base que recusa tudo, subclasses que liberam; uso em `cliente_servico.criar_pedido` |
| 5:30-6:30 | Preparo sem timer | `servicos/preparo.py`: `previsao_termino` e `sincronizar_preparo` |
| 6:30-8:00 | Testes | `make testar` ao vivo (238 testes, 99,7 %); abrir `test_fluxo_enunciado.py` e `test_estados.py` |
| 8:00-8:45 | Análise estática | `make lint` e trechos de `docs/qualidade/radon_cc.txt` |
| 8:45-13:00 | Demonstração | Swagger em `http://localhost:8000/docs`: fluxo do enunciado (crédito → cappuccino → 409 → concluído → 402 → troco), depois operador (401, login, Authorize, manutenção, reabastecer 422, limpeza, relatório). Opcional: rodar a coleção no Postman |
| 13:00-13:30 | Persistência | Parar a API, subir de novo e mostrar `/status` com o crédito preservado |
| 13:30-14:00 | Encerramento | Divisão do trabalho e limitações conhecidas |
