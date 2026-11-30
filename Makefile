.PHONY: test reproduce

test:
	python3 -m unittest discover -s tests -v

reproduce:
	bash scripts/reproduce.sh
