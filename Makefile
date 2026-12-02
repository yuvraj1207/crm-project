.PHONY: install mock seed run reconcile test demo

PYTHON := .venv/Scripts/python.exe
UVICORN := .venv/Scripts/uvicorn.exe
PYTEST := .venv/Scripts/pytest.exe

install:
	py -3.12 -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

mock:
	@echo "Mock server was replaced by real WooCommerce REST API keys in .env (see README.md)."

seed:
	$(PYTHON) -m scripts.seed

run:
	$(UVICORN) app.main:app --reload

reconcile:
	$(PYTHON) -m scripts.reconcile

test:
	$(PYTEST) -v

demo: seed reconcile test
