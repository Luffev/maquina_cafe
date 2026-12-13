PY ?= .venv/bin/python

.PHONY: instalar rodar testar lint relatorios

instalar:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements-dev.txt

rodar:
	$(PY) -m uvicorn app.main:criar_app --factory --reload

testar:
	$(PY) -m pytest --cov

lint:
	$(PY) -m ruff check app tests
	$(PY) -m ruff format --check app tests

relatorios:
	./scripts/gerar_relatorios.sh
