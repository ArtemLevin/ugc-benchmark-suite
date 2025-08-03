#!/bin/bash
set -e
echo "===== Testing Script (Pytest) ====="
PYTHON_VERSION=${1:-"3.x"}

if pytest -v --tb=short --junitxml=pytest-results-${PYTHON_VERSION}.xml; then
    echo "===== Pytest PASSED ====="
else
    echo "===== Pytest FAILED ====="
    exit 1
fi
