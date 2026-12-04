FROM python:3.13-slim-bookworm

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# OS-level dependencies
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Use the virtual environment created by uv
ENV PATH="/app/.venv/bin:$PATH"

# Copy dependency definitions first for Docker layer caching
COPY pyproject.toml uv.lock ./

# Install exactly the locked dependencies
RUN uv sync --locked --no-dev --no-install-project

# Create a non-root application user
RUN useradd -m appuser && chown appuser:appuser /app

# Copy application source
COPY --chown=appuser:appuser app/ ./app/
COPY --chown=appuser:appuser ui/ ./ui/

USER appuser

EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--timeout-graceful-shutdown", "5"]
