.PHONY: install test compile demo benchmark check build clean

install:
	python -m pip install --editable ".[test,release]"

test:
	python -m pytest -q

compile:
	python -m compileall -q src tests

demo:
	python -m sirm_core demo

benchmark:
	python -m sirm_core benchmark --corpus benchmarks/corpus-v1.json --repeats 2

build:
	python -m build
	python -m twine check dist/*

clean:
	rm -rf build dist *.egg-info

check: compile test demo benchmark build
