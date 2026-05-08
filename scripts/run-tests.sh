#!/bin/bash
set -e

echo "Running Garfield test suite..."

# Linting
echo "→ Checking code style..."
uv run ruff check src/ tests/

# Type checking
echo "→ Type checking..."
uv run mypy src/

# Unit tests
echo "→ Running unit tests..."
uv run pytest tests/ -v --cov=src --cov-report=term-missing

echo ""
echo "✓ All tests passed!"
