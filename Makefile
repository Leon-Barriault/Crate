.PHONY: help install-dev lint arch i18n test test-unit verify

PYTHON ?= python3

help:
	@echo "Crate - common targets"
	@echo "  make install-dev  - install the test and lint tools"
	@echo "  make lint         - lint and check the format of all Python code"
	@echo "  make arch         - enforce clean-architecture boundaries"
	@echo "  make i18n         - English/French parity of messages and guides"
	@echo "  make test         - run the tests"
	@echo "  make verify       - lint + arch + i18n + tests (what CI runs)"

install-dev:
	$(PYTHON) -m pip install -r requirements-dev.txt

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

# These guard the layering. They are cheap and catch the mistake that is easiest
# to make by accident: reaching for the disk or the network inside a rule.
arch:
	$(PYTHON) scripts/check_architecture.py

# Missing or extra keys, different placeholders, messages nothing uses, and
# French punctuation without a non-breaking space fail the gate.
i18n:
	$(PYTHON) scripts/check_i18n_parity.py

test-unit:
	$(PYTHON) -m pytest tests/unit/

test: test-unit

verify: lint arch i18n test
