PYTHON  := python3
VENV    := .venv
PIP     := $(VENV)/bin/pip
PY      := $(VENV)/bin/python

.PHONY: venv install build run build-cat run-cat build-ecom run-ecom bench-ecom clean

venv:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip --quiet

install: venv
	$(PIP) install -r requirements.txt --quiet

build: install
	$(PY) insurance/loss-ratio/03-context-graph/build_graph.py

run: build
	$(PY) insurance/loss-ratio/04-agent-query/agent.py

build-cat: install
	$(PY) insurance/cat-exposure/03-context-graph/build_graph.py

run-cat: build-cat
	$(PY) insurance/cat-exposure/04-agent-query/agent.py

build-ecom: install
	$(PY) ecommerce/order-management/03-context-graph/build_graph.py

run-ecom: build-ecom
	$(PY) ecommerce/order-management/04-agent-query/agent.py

bench-ecom: build-ecom
	$(PY) ecommerce/order-management/05-benchmark/run_benchmark.py

clean:
	rm -rf $(VENV)
	rm -f insurance/loss-ratio/03-context-graph/insurance-context.ttl
	rm -f insurance/cat-exposure/03-context-graph/cat-context.ttl
	rm -f ecommerce/order-management/03-context-graph/store-context.ttl
