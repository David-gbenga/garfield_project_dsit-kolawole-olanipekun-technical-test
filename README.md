# Garfield Technical Test

A conversational BI agent built with FastAPI and LangGraph. Your task: extend it to handle complex, multi-query questions.

**Time**: 1.5-2.5 hours | **Read**: [PROBLEM.md](./PROBLEM.md) for full specification

## Setup

### Prerequisites

- Python 3.13+ with [uv](https://github.com/astral-sh/uv) installed
- Docker (with Compose V2: `docker compose version`)

### Quick Start

```bash
git clone <repo-url>
cd garfield-technical-test

# Install dependencies and seed database
# As this is a mock repo, we need to seed fake data to be used. 
uv sync --extra dev
uv run python src/database/seed_data.py 

# Build Docker image
cd infrastructure/docker
docker compose build
```

Or use the automated script: `./scripts/local-setup.sh`

## Running the Application

### Docker (Recommended - matches production)

```bash
cd infrastructure/docker

# Start services
docker compose up

# In another terminal, test it:
curl http://localhost:8000/
```

The API runs at `http://localhost:8000`. Use Ctrl+C to stop.

### Direct Run (for quick iteration)

```bash
uv run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

## Development Workflow

### 1. Make Code Changes

Edit files in any of the directories.

### 2. Test Changes

**With Docker** (recommended):
```bash
# Rebuild and restart
cd infrastructure/docker
docker compose up --build

# Or rebuild then start in background
docker compose build
docker compose up -d
```

**Direct run** (faster iteration- but all final code should be run with docker and thoroughly tested):
```bash
uv run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Run Tests

```bash
# All tests
uv run pytest

# With coverage
uv run pytest --cov=src

# Specific test file
uv run pytest tests/test_simple_query.py -v

# Run linting
uv run ruff check src/ tests/
```

### 4. Check Logs

**Docker logs**:
```bash
cd infrastructure/docker
docker compose logs -f garfield
```

**Direct run**: Check your terminal where uvicorn is running

## Testing Your Solution

### Simple Question (Works Now)

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What was the total revenue in Q1 2024?"}'
```

**Expected response**:
```json
{
  "answer": "The total revenue was $3,215,865.39.",
  "sql_query": "SELECT SUM(revenue) as total_revenue FROM sales WHERE quarter = 'Q1-2024'",
  "execution_time_ms": 12
}
```

### Complex Question (Your Task - Doesn't Work Yet)

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Show me customers who spent more than the average in Q1 2024"}'
```

**Current behavior**: Returns incomplete/incorrect answer (single query attempt fails)

**Your goal**: Make this work by implementing multi-query orchestration

### More Test Questions

See `examples/complex_questions.txt` for more examples to test against.

## Exploring the Data

### View Database

```bash
# Using Python
uv run python -c "
import sqlite3
conn = sqlite3.connect('data/garfield.db')
c = conn.cursor()

# Show top customers
c.execute('SELECT customer_name, SUM(revenue) as total FROM sales GROUP BY customer_name ORDER BY total DESC LIMIT 5')
for row in c.fetchall():
    print(f'{row[0]}: \${row[1]:,.2f}')
"

# Or use any SQLite client
sqlite3 data/garfield.db
```

### Database Schema

**Tables**:
- `sales` - Transactions (customer_id, product_id, region, revenue, quantity, quarter, transaction_date)
- `customers` - Customer details (customer_id, customer_name, industry, employee_count)
- `customer_quarterly_spend` - Aggregated spend by quarter
- `products` - Product catalog (product_id, product_name, category, unit_price)
- `product_metrics` - Conversion rates (visits, conversions by product/quarter)

**Sample queries**:
```sql
-- Revenue by region
SELECT region, SUM(revenue) FROM sales GROUP BY region;

-- Top customers
SELECT customer_name, SUM(revenue) as total 
FROM sales 
GROUP BY customer_name 
ORDER BY total DESC 
LIMIT 5;

-- Average spend in Q1 2024
SELECT AVG(total_spend) 
FROM customer_quarterly_spend 
WHERE quarter = 'Q1-2024';
```

## Docker Commands Reference

### Basic Operations

```bash
cd infrastructure/docker

# Start services (foreground)
docker compose up

# Start in background
docker compose up -d

# Stop services
docker compose down

# Restart after code changes
docker compose restart garfield

# Rebuild image
docker compose build garfield

# Rebuild and start
docker compose up --build
```

### Debugging

```bash
# View logs (follow)
docker compose logs -f garfield

# View recent logs
docker compose logs --tail=100 garfield

# Check service status
docker compose ps

# Execute command in container
docker compose exec garfield uv run pytest

# Shell into container
docker compose exec garfield /bin/bash
```

### Troubleshooting

**Port already in use**:
```bash
# Find what's using port 8000
lsof -i :8000

# Kill it or change port in docker-compose.yml
```

**Database issues**:
```bash
# Regenerate database
rm data/garfield.db
uv run python src/database/seed_data.py
```

**Start fresh**:
```bash
docker compose down -v
./scripts/local-setup.sh
```

## Code Quality

### Format and Lint

```bash
# Format code
uv run ruff format src/ tests/

# Check linting
uv run ruff check src/ tests/

# Type checking
uv run mypy src/

# Run all checks
./scripts/run-tests.sh
```

## Your Task

**Read [PROBLEM.md](./PROBLEM.md) for full details.**

**Summary**: Extend the system to handle complex questions requiring multiple queries with dependencies.

**Example**:
- Question: "Show me customers who spent more than average"
- Needs: Query 1 (get average) → Query 2 (filter customers using that average)

**Deliverables**:
1. `DESIGN.md` - Your design document (decomposition strategy, graph structure, error handling)
2. Code implementation - New workflow in `src/workflows/`
3. `WALKTHROUGH.md` - Example demonstrating your solution

## Repository Structure

```
garfield-technical-test/
├── src/                          # Application code
│   ├── api/main.py              # FastAPI endpoints
│   ├── workflows/               # LangGraph workflows (EXTEND THIS)
│   │   ├── state.py            # State models
│   │   └── simple_query.py     # Current single-query workflow
│   ├── clients/                 # Data clients
│   │   └── sqlite_client.py    # Database client (executes real SQL)
│   ├── prompts/                 # LLM simulation
│   │   ├── llm_simulator.py    # SQL generation patterns
│   │   └── templates.py        # Prompt interface
│   ├── database/                # Database setup
│   │   ├── schema.sql          # Table definitions
│   │   └── seed_data.py        # Sample data generator
│   └── config/settings.py       # Configuration
├── tests/                        # Test suite (63 tests)
├── infrastructure/
│   ├── docker/                  # Docker setup
│   │   ├── Dockerfile
│   │   └── docker-compose.yml
│   └── terraform/               # Infrastructure as Code
├── data/                         # SQLite database (auto-created)
│   └── garfield.db
├── examples/                     # Example questions
│   ├── simple_questions.txt    # Questions that work now
│   └── complex_questions.txt   # Questions you need to fix
└── scripts/                      # Helper scripts
    ├── local-setup.sh
    └── run-tests.sh
```

## Key Files to Understand

| File | Purpose |
|------|---------|
| `src/workflows/simple_query.py` | Current workflow - extend this or create new one |
| `src/workflows/state.py` | State model - may need to extend for multi-query |
| `src/clients/sqlite_client.py` | Executes SQL - you'll call this multiple times |
| `src/prompts/llm_simulator.py` | SQL generation - already handles 25+ patterns |
| `ARCHITECTURE.md` | System design explanation |
| `PROBLEM.md` | Full test specification |

## Documentation

- **[PROBLEM.md](./PROBLEM.md)** - Test specification (START HERE)
- **[ARCHITECTURE.md](./ARCHITECTURE.md)** - How the system works
- **[SUBMISSION.md](./SUBMISSION.md)** - How to submit
- **[DOCKER_GUIDE.md](./DOCKER_GUIDE.md)** - Detailed Docker reference
- **[REALISM_UPGRADES.md](./REALISM_UPGRADES.md)** - Why this is realistic

## Submission

When done:

1. **Verify it works via Docker**:
   ```bash
   cd infrastructure/docker
   docker compose up --build
   # Test your complex queries
   ```

2. **Ensure tests pass**:
   ```bash
   uv run pytest
   ```

3. **Create documentation**:
   - `DESIGN.md` - Your design
   - `WALKTHROUGH.md` - Example walkthrough
   - Update code with clear comments

4. **Submit** (see [SUBMISSION.md](./SUBMISSION.md)):
   - Push to a branch and share the link
   - Or zip and email

## Tips

- **Start simple**: Get one complex question working before generalizing
- **Use the database**: Write SQL queries directly to test your logic
- **Check logs**: Use `docker compose logs -f` or terminal output
- **Test incrementally**: Don't write all the code then test - test as you go
- **LLM mocking is OK**: Focus on orchestration, not prompt engineering
- **Partial solutions welcome**: Submit what you have with clear documentation

## Questions?

If you hit issues with the starter code, reach out to your interview contact.

Good luck! 🚀
