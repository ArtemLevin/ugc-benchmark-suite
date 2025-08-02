#!/bin/bash

set -e

echo "===== Linting Script ====="

# Переменная для хранения общего статуса
LINT_FAILED=false

echo "1/3: Running black (code formatter check)..."
if black --check --diff .; then
    echo "   Black check: PASSED"
else
    echo "   Black check: FAILED"
    LINT_FAILED=true
fi

echo "2/3: Running isort (import sorter check)..."
if isort --check-only --diff .; then
    echo "   Isort check: PASSED"
else
    echo "   Isort check: FAILED"
    LINT_FAILED=true
fi

echo "3/3: Running ruff (linter)..."
# Используем формат github для аннотаций в интерфейсе GitHub
if ruff check . --output-format github; then
    echo "   Ruff check: PASSED"
else
    echo "   Ruff check: FAILED"
    LINT_FAILED=true
fi

if [ "$LINT_FAILED" = true ]; then
    echo "===== Linting FAILED ====="
    echo "LINTING_OUTCOME=FAILURE" >> $GITHUB_ENV
    exit 1
else
    echo "===== Linting PASSED ====="
    echo "LINTING_OUTCOME=SUCCESS" >> $GITHUB_ENV
fi