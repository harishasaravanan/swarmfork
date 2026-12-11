PYTHON := .venv/bin/python
PYTEST := .venv/bin/pytest
RUFF := .venv/bin/ruff
MOVE ?= "Charge Rs 99/month for UPI transfers over Rs 5000"
PRESET ?= tech

.PHONY: doctor test lint run demo-static demo-replay backtest sensitivity results

doctor:
	$(PYTHON) -m swarmfork doctor

test:
	$(PYTEST) -q

lint:
	$(RUFF) check .

run:
	$(PYTHON) -m swarmfork run --move $(MOVE) --preset $(PRESET)

demo-static:
	@echo "Serving SwarmFork dashboard and bundles at http://localhost:8000"
	$(PYTHON) -m http.server 8000

demo-replay:
	$(PYTHON) -m swarmfork run --move $(MOVE) --preset $(PRESET) --mode replay

backtest:
	$(PYTHON) -m swarmfork backtest

sensitivity:
	$(PYTHON) -m swarmfork sensitivity

results:
	$(PYTHON) -m swarmfork results
