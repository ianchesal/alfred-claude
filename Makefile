PYTHON := /usr/bin/python3
BUNDLE := dist/alfred-claude.alfredworkflow

.PHONY: test build open-in-alfred clean

test:
	$(PYTHON) -m unittest discover -s tests -v

build: test
	mkdir -p dist
	rm -f $(BUNDLE)
	cd src && zip -qr ../$(BUNDLE) . -x '*.DS_Store' -x '*__pycache__/*'
	@echo "built $(BUNDLE)"

# Not called `install`: Alfred shows an import sheet the user must click, plus a
# replace prompt if the workflow is already present. This is a convenience.
open-in-alfred: build
	open $(BUNDLE)

clean:
	rm -rf dist
