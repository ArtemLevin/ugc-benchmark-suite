#!/bin/bash
# Устанавливает Python, pip, зависимости проекта и инструменты CI.

set -e

echo "===== CI Setup Script ====="

echo "1/4: Upgrading pip..."
python -m pip install --upgrade pip

echo "2/4: Installing CI/CD tools (black, isort, ruff, mypy, pytest)..."
pip install black isort ruff mypy pytest pytest-asyncio

echo "3/4: Installing project dependencies..."
# Предпочтение отдается pyproject.toml, затем requirements.txt
if [ -f "pyproject.toml" ]; then
    echo "   Found pyproject.toml. Installing in development mode..."
    pip install -e .
elif [ -f "requirements.txt" ]; then
    echo "   Found requirements.txt. Installing dependencies..."
    pip install -r requirements.txt
else
    echo "   Warning: No standard dependency file (pyproject.toml or requirements.txt) found."
fi

if [ -f "requirements-dev.txt" ]; then
    echo "4/4: Installing development dependencies from requirements-dev.txt..."
    pip install -r requirements-dev.txt
else
    echo "4/4: No requirements-dev.txt found. Skipping."
fi

echo "===== CI Setup Complete ====="