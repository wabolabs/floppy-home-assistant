.PHONY: validate lint test

validate:
	python3 -m compileall -q custom_components/floppy
	python3 -c "import json; from pathlib import Path; skip={'.git','node_modules','.pytest_cache','.ruff_cache','test-results','playwright-report'}; [json.loads(p.read_text()) for p in Path('.').rglob('*.json') if not skip & set(p.parts)]"

lint:
	ruff check custom_components tests scripts
	ruff format --check custom_components tests scripts

test: validate lint
	python3 -m pytest -q
