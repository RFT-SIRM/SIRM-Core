.PHONY: install test compile demo benchmark check

install:
	python -m pip install --editable ".[test]"

test:
	python -m pytest -q

compile:
	python -m compileall -q src tests

demo:
	python -m sirm_core demo

benchmark:
	python -m sirm_core benchmark --corpus benchmarks/corpus-v1.json --repeats 2 --output benchmark-report.json

check: compile test demo benchmark
