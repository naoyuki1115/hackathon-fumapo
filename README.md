# Fumapo Backend API

Backend API services for **Fumapo** (Employee dissatisfaction tracking and resolution platform), built with FastAPI, PostgreSQL (+ pgvector), and managed using `uv`.

## Technical Stack

- **Framework:** FastAPI
- **Database:** PostgreSQL 16 + pgvector
- **Package & Project Manager:** [uv](https://github.com/astral-sh/uv)
- **Containerization:** Docker & Docker Compose

---

## Getting Started

### Prerequisites

- [Docker](https://www.docker.com/) and Docker Compose installed.

### Run with Docker Compose

To spin up the PostgreSQL database and FastAPI backend API in a unified local container network:

```bash
# Build and run containers in background
docker compose up --build -d
```

Once started:
- FastAPI will be accessible at [http://localhost:8000](http://localhost:8000)
- PostgreSQL will be running on port `5432`

To check logs:
```bash
docker compose logs -f
```

To stop containers:
```bash
docker compose down
```

---

## Verifying the Setup

### Endpoint Testing

Verify that both the API and database connectivity are healthy by visiting the health check endpoint:

```bash
curl http://localhost:8000/health
```

Expected Output:
```json
{"status":"healthy","database":"connected"}
```

### Running Tests

Execute the test suite in the running backend API container:

```bash
docker compose exec api pytest
```

---

## Project Structure

```
├── Dockerfile
├── README.md
├── docker-compose.yml
├── pyproject.toml
├── src
│   └── main.py
└── tests
    └── test_main.py
```

---

## Development Guidelines

- **Code Documentation:** All inline comments, docstrings, and documentation within the codebase MUST be written in **English**.
- **Package Management:** Use `uv` for managing dependencies. If you add a package locally, make sure to commit the updated `pyproject.toml` and `uv.lock` (if generated).
