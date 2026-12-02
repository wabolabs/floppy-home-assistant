.PHONY: validate

validate:
	python3 -m compileall -q custom_components/floppy
	python3 -c "import json; from pathlib import Path; [json.loads(p.read_text()) for p in Path('.').rglob('*.json') if '.git' not in p.parts]"
	python3 -m unittest discover -s tests -p 'test_*.py'
