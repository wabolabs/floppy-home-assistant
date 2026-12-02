.PHONY: validate test

validate:
	python3 -m compileall -q custom_components/floppy
	python3 -c "import json; from pathlib import Path; [json.loads(p.read_text()) for p in Path('.').rglob('*.json') if '.git' not in p.parts]"

test: validate
	python3 -m pytest -q
