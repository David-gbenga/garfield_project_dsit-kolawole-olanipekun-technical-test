#!/bin/bash
set -e

echo "Setting up Garfield local development environment..."

# Check prerequisites
command -v uv >/dev/null 2>&1 || { echo "❌ uv is not installed. Install from: https://github.com/astral-sh/uv"; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "❌ Docker is not installed. Install from: https://docker.com"; exit 1; }

echo ""
echo "Step 1: Installing Python dependencies..."
uv sync --extra dev

# Copy environment file
if [ ! -f .env ]; then
    echo ""
    echo "Step 2: Creating .env file from template..."
    cp .env.example .env
    echo "✓ Created .env file (edit if needed)"
else
    echo ""
    echo "Step 2: .env file already exists, skipping..."
fi

# Seed database
if [ ! -f data/garfield.db ]; then
    echo ""
    echo "Step 3: Seeding database..."
    uv run python src/database/seed_data.py
else
    echo ""
    echo "Step 3: Database already exists, skipping..."
fi

# Run tests
echo ""
echo "Step 4: Running tests..."
uv run pytest --tb=short

# Build Docker image
echo ""
echo "Step 5: Building Docker image..."
cd infrastructure/docker
docker-compose build

echo ""
echo "================================================"
echo "✅ Setup complete!"
echo "================================================"
echo ""
echo "Next steps:"
echo ""
echo "  1. Start services with Docker (RECOMMENDED):"
echo "     cd infrastructure/docker"
echo "     docker-compose up"
echo ""
echo "  2. Test the API:"
echo "     curl http://localhost:8000/"
echo ""
echo "  3. OR run directly for quick iteration:"
echo "     uv run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "Read PROBLEM.md to understand your task!"
echo ""
