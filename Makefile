.PHONY: run test check

run:
	python3 desk.py

test:
	python3 -B -m unittest discover -s tests -v

check: test
	@echo "All Owner's Desk checks passed."
