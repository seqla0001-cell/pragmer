# Pragmer

Analytics SaaS platform for marketplace sellers.

## Quick Start

### Prerequisites
- Python 3.11+
- Docker & Docker Compose
- Node.js 18+ (for frontend)

### Development Setup

1. **Start infrastructure services:**
```bash
docker-compose up -d db redis
```

2. **Setup Python environment:**
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -e ".[dev]"
```

3. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your settings
```

4. **Run database migrations:**
```bash
alembic upgrade head
```

5. **Start API server:**
```bash
uvicorn src.main:app --reload
```

6. **Start Celery worker (new terminal):**
```bash
celery -A src.jobs.celery_app worker --loglevel=info
```

### Full Stack with Docker
```bash
docker-compose up --build
```

## API Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure
```
backend/
├── src/
│   ├── api/           # FastAPI routers & schemas
│   ├── core/          # Config, security, exceptions
│   ├── domain/        # Business logic (entities, calculators)
│   ├── infrastructure/# DB models, repositories, connectors
│   └── jobs/          # Celery tasks
├── alembic/           # Database migrations
└── tests/             # Unit & integration tests
```

## Architecture
- **Clean Architecture** with 4 layers
- **Domain Layer** isolated from external dependencies
- **Abstract Connectors** for marketplace integrations
- **Async everywhere** (FastAPI, SQLAlchemy, httpx)

## License
Proprietary - Pragmer
