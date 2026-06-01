# Makefile for Lexical Analyzer
# Authors: Fabrício de Sousa Guidine, Débora Izabel Duarte, Guilherme, Juarez
#
# Cross-platform helpers. On Windows, run these from Git Bash / WSL, or use the
# equivalent commands shown in the README. Targets shell out only to Python so
# behaviour is identical on Linux, macOS and Windows.

.PHONY: help run test lint format typecheck install clean

.DEFAULT_GOAL := help

PYTHON ?= python

SRC_DIR := src
TEST_DIR := test

help: ## Display this help message
	@echo "Available targets: run test lint format typecheck install clean"

run: ## Run the lexical analyzer program
	$(PYTHON) main.py

test: ## Run the test suite with coverage
	$(PYTHON) -m pytest

lint: ## Lint with ruff
	$(PYTHON) -m ruff check .

format: ## Format with ruff
	$(PYTHON) -m ruff format .

typecheck: ## Type-check with mypy
	$(PYTHON) -m mypy $(SRC_DIR)

install: ## Install the package with dev tooling
	$(PYTHON) -m pip install -e ".[dev]"

clean: ## Remove caches and build artifacts (portable, Python-driven)
	$(PYTHON) -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
	$(PYTHON) -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('*.egg-info')]"
	$(PYTHON) -c "import shutil; [shutil.rmtree(d, ignore_errors=True) for d in ('.pytest_cache', '.mypy_cache', '.ruff_cache', 'htmlcov', 'build', 'dist')]"
	$(PYTHON) -c "import pathlib; [p.unlink() for p in pathlib.Path('.').glob('coverage.xml')]"
