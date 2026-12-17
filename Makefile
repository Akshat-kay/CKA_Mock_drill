.PHONY: test list
PYTHON ?= python

test:
	$(PYTHON) -m unittest discover -s tests -v

list:
	$(PYTHON) -m kubedrill list
