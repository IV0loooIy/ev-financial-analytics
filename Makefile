RUNTIME := $(HOME)/.cache/codex-runtimes/codex-primary-runtime/dependencies
ifneq ($(wildcard $(RUNTIME)/node/bin/node),)
export PATH := $(RUNTIME)/node/bin:$(RUNTIME)/bin/fallback:$(PATH)
PYTHON ?= $(RUNTIME)/python/bin/python3
endif
PYTHON ?= python3
PNPM ?= pnpm
PY = .venv/bin/python
.PHONY: setup fetch import data dev test browser build excel
setup:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -r requirements.lock
	$(PNPM) install --frozen-lockfile
fetch:
	$(PY) -m pipeline.fetch
import:
	$(PY) -m pipeline.fetch --import-dir "$(DIR)"
data:
	$(PY) -m pipeline.build
dev:
	node_modules/.bin/vite --host 127.0.0.1
test:
	$(PY) -m unittest discover -s tests -v
	node --experimental-strip-types --test tests/frontend.test.ts
browser:
	node tests/browser.mjs
build:
	node_modules/.bin/tsc --noEmit
	node_modules/.bin/vite build
excel:
	node --experimental-strip-types scripts/excel.ts
