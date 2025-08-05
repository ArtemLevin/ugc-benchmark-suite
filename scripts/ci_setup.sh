#!/bin/bash
set -e
echo "===== CI Setup Script ====="

echo "1/5: Upgrading pip..."
python -m pip install --upgrade pip

echo "2/5: Installing CI/CD tools (black, isort, ruff, mypy, pytest)..."
pip install black isort ruff mypy pytest pytest-asyncio

echo "3/5: Installing project dependencies (ugc-service)..."
if [ -f "ugc-service/requirements.txt" ]; then
    echo " Found ugc-service/requirements.txt. Installing dependencies..."
    pip install -r ugc-service/requirements.txt
else
    echo " Warning: ugc-service/requirements.txt not found."
fi

echo "4/5: Installing project in development mode (ugc_benchmark_core)..."
if [ -f "pyproject.toml" ]; then
    echo " Found pyproject.toml. Installing ugc_benchmark_core in development mode..."
    pip install -e .
else
    echo " Warning: pyproject.toml not found in root."
fi

echo "5/5: Installing test dependencies (ugc-service)..."
if [ -f "ugc-service/requirements-test.txt" ]; then
    echo " Found ugc-service/requirements-test.txt. Installing test dependencies..."
    pip install -r ugc-service/requirements-test.txt
else
    echo " Warning: ugc-service/requirements-test.txt not found. Skipping."
fi

echo "===== CI Setup Complete ====="