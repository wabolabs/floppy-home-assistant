PYTHON ?= python3
PATH := $(dir $(PYTHON)):$(PATH)

.PHONY: validate lint test coverage security

validate:
	$(PYTHON) -m compileall -q custom_components/floppy
	$(PYTHON) -c "import json; from pathlib import Path; skip={'.git','node_modules','.pytest_cache','.ruff_cache','test-results','playwright-report'}; [json.loads(p.read_text()) for p in Path('.').rglob('*.json') if not skip & set(p.parts)]"

lint:
	ruff check custom_components tests scripts
	ruff format --check custom_components tests scripts

test: validate lint
	$(PYTHON) -m pytest -q --cov=custom_components.floppy --cov-report=term-missing --cov-fail-under=99

coverage:
	$(PYTHON) -m pytest -q --cov=custom_components.floppy --cov-report=html --cov-report=xml

security:
	bandit -q -r custom_components/floppy scripts -ll
	git ls-files | grep -vE '\.(png|jpg|jpeg|gif|ico)$$' | xargs detect-secrets-hook --baseline .secrets.baseline
	zizmor --offline .github/workflows
