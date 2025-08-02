#!/bin/bash

set -e

echo "===== Type Checking Script (MyPy) ====="

# Перенаправляем stdout и stderr в файл для артефакта
mypy . > mypy_report.txt 2>&1
MYPY_EXIT_CODE=$?

if [ $MYPY_EXIT_CODE -eq 0 ]; then
    echo "===== MyPy PASSED ====="
    echo "MYPY_OUTCOME=SUCCESS" >> $GITHUB_ENV
else
    echo "===== MyPy FAILED ====="
    echo "MYPY_OUTCOME=FAILURE" >> $GITHUB_ENV
    # Не завершаем скрипт с ошибкой, чтобы job продолжил работу
    # и сохранил отчет. Ошибка будет обработана на уровне workflow.
fi