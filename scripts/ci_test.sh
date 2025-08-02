#!/bin/bash

set -e

echo "===== Testing Script (Pytest) ====="

# Принимаем версию Python как аргумент из workflow
PYTHON_VERSION=${1:-"3.x"}

if pytest -v --tb=short --junitxml=pytest-results-${PYTHON_VERSION}.xml; then
    echo "===== Pytest PASSED ====="
    echo "TESTS_OUTCOME=SUCCESS" >> $GITHUB_ENV
else
    echo "===== Pytest FAILED ====="
    echo "TESTS_OUTCOME=FAILURE" >> $GITHUB_ENV
    # Не завершаем скрипт с ошибкой, чтобы job сохранил отчет.
    # Ошибка будет обработана на уровне workflow.
fi