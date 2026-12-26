.PHONY: help install-dev install-app-checks lint arch i18n test test-unit \
        test-integration verify check-app run

PYTHON ?= python3

help:
	@echo "Crate - common targets"
	@echo "  make install-dev        - install the test and lint tools"
	@echo "  make install-app-checks - adds Playwright + Chromium for the page checks"
	@echo "  make lint               - lint and check the format of all Python code"
	@echo "  make arch               - enforce clean-architecture boundaries"
	@echo "  make i18n               - English/French parity of messages and guides"
	@echo "  make test-unit          - fast unit tests"
	@echo "  make test-integration   - the whole app against a simulated Plex server"
	@echo "  make test               - both suites"
	@echo "  make verify             - lint + arch + i18n + tests (what CI runs)"
	@echo "  make check-app          - drive the real pages in headless Chromium"
	@echo "  make run                - start Crate"

install-dev:
	$(PYTHON) -m pip install -r requirements-dev.txt

install-app-checks:
	$(PYTHON) -m pip install -r requirements-app-checks.txt
	$(PYTHON) -m playwright install --with-deps chromium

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

test-integration:
	$(PYTHON) -m pytest tests/integration/

test: test-unit test-integration

verify: lint arch i18n test

check-app:
	$(PYTHON) scripts/check_app.py

run:
	$(PYTHON) -m crate
