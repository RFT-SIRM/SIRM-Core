.PHONY: install test compile demo check

install:
	python -m pip install --editable ".[test]"

test:
	python -m pytest -q

compile:
	python -m compileall -q src tests

demo:
	python -m sirm_core demo

check: compile test demo
