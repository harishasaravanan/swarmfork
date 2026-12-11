PYTHON := .venv/bin/python
PYTEST := .venv/bin/pytest
RUFF := .venv/bin/ruff
MOVE ?= Charge Rs 99/month for UPI transfers over Rs 5000
PRESET ?= tech

.PHONY: doctor test lint run serve demo-static demo-replay backtest sensitivity results

doctor:
	$(PYTHON) -m swarmfork doctor

test:
	$(PYTEST) -q

lint:
	$(RUFF) check .

run:
	$(PYTHON) -m swarmfork run --move "$(MOVE)" --preset $(PRESET)

serve:
	@echo "Serving SwarmFork API + Dashboard at http://localhost:8000"
	$(PYTHON) -m uvicorn swarmfork.orchestrator.api:app --host 127.0.0.1 --port 8000

demo-static:
	@echo "Serving SwarmFork static dashboard at http://localhost:8000/dashboard/"
	$(PYTHON) -m http.server 8000

demo-replay:
	$(PYTHON) -m swarmfork run --move "$(MOVE)" --preset $(PRESET) --mode replay --out runs/tmp/demo_replay_bundle.json --autowin

backtest:
	$(PYTHON) -m swarmfork backtest

sensitivity:
	$(PYTHON) -m swarmfork sensitivity

results:
	$(PYTHON) -m swarmfork results
