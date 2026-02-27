# 🏎️ McQueen: Research Intelligence Hub

An AI-powered dashboard that automatically tracks, summarizes, and categorizes AI/ML resources (papers, tools, models, datasets, frameworks, articles) to power a content creation pipeline for X (Twitter), LinkedIn, and Medium.

## Architecture

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy, Celery |
| **Frontend** | React 18, Vite, Tailwind CSS 3, Zustand |
| **AI/LLM** | NVIDIA NIM API, LangChain |
| **Infra** | Docker Compose, PostgreSQL 16, Redis 7, Nginx |

## Quick Start

```bash
# 1. Clone & configure
cp .env.example .env
# Edit .env with your NVIDIA API key

# 2. Launch everything
docker compose up --build

# 3. Access
# Dashboard:  http://localhost (via nginx)
# API Docs:   http://localhost:8000/docs
# Frontend:   http://localhost:5173 (direct)
```

## Services

| Service | Port | Description |
|---------|------|-------------|
| `nginx` | 80 | Reverse proxy |
| `backend` | 8000 | FastAPI API server |
| `frontend` | 5173 | Vite dev server |
| `db` | 5432 | PostgreSQL 16 |
| `redis` | 6379 | Redis 7 |
| `celery_worker` | — | Async task worker |
| `celery_beat` | — | Scheduled task runner |

## AI Agents

- **Scout** — Monitors sources (arXiv, GitHub, HuggingFace, ProductHunt, RSS) for new resources
- **Analyst** — Summarizes and extracts key insights from discovered resources
- **Classifier** — Auto-tags and categorizes resources by topic and type
- **Strategist** — Generates content ideas for X, LinkedIn, and Medium

## Database Migrations

```bash
# Create a new migration
docker compose exec backend alembic revision --autogenerate -m "description"

# Run migrations
docker compose exec backend alembic upgrade head
```

## Development

```bash
# Seed sample data
docker compose exec backend python -m scripts.seed_data

# Run scout agent manually
docker compose exec backend python -m scripts.run_scout

# Run tests
docker compose exec backend pytest
```

## License

MIT
