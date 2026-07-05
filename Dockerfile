# ----------------------------------------------------
# Build Stage: Build virtual environment
# ----------------------------------------------------
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

WORKDIR /app

# Enable bytecode compilation for faster execution
ENV UV_COMPILE_BYTECODE=1

# Copy dependency definition files
COPY pyproject.toml uv.lock* ./

# Sync dependencies including dev dependencies for testing in container
RUN --mount=type=cache,target=/root/.cache/uv \
    if [ -f uv.lock ]; then \
        uv sync --frozen --no-install-project; \
    else \
        uv sync --no-install-project; \
    fi

# ----------------------------------------------------
# Runtime Stage: Executable container
# ----------------------------------------------------
FROM python:3.12-slim-bookworm AS runner

WORKDIR /app

# Copy the built virtual environment
COPY --from=builder /app/.venv /app/.venv

# Prepend virtual environment binaries to PATH
ENV PATH="/app/.venv/bin:$PATH"

# Copy application source code
COPY . .

EXPOSE 8000

# Start FastAPI server
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
