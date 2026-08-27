VENV=.venv
PY=$(VENV)/bin/python
PIP=$(VENV)/bin/pip
PORT?=8020

.PHONY: setup build eval api web clean

setup:                 ## create venv + install python deps
	python3 -m venv $(VENV)
	$(PIP) install -q --upgrade pip
	$(PIP) install -q -r requirements.txt

build:                 ## build all analytical artifacts from data/raw
	$(PY) pipeline/build.py

eval:                  ## metrics + seasonality gate -> data/artifacts/eval.json
	$(PY) pipeline/evaluate.py

api:                   ## run FastAPI (HIE_LLM=1 to enable Ollama summaries)
	HIE_LLM=$${HIE_LLM:-0} $(VENV)/bin/uvicorn --app-dir backend app.main:app --port $(PORT)

web:                   ## run the React dev server
	cd frontend && npm install && npm run dev

clean:
	rm -f data/artifacts/*.parquet data/artifacts/*.json
