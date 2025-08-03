#!/bin/bash
set -e
echo "===== Type Checking Script (MyPy) ====="
mypy . > mypy_report.txt 2>&1
MYPY_EXIT_CODE=$?

if [ $MYPY_EXIT_CODE -eq 0 ]; then
    echo "===== MyPy PASSED ====="
else
    echo "===== MyPy FAILED ====="
    echo "MyPy exited with code $MYPY_EXIT_CODE. See mypy_report.txt for details."
    exit 1
fi
