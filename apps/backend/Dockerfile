# Stage 1: Build the virtual environment using uv
FROM python:3.13-slim AS builder

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.5.15 /uv /uvx /bin/

WORKDIR /app

# Copy configuration files
COPY pyproject.toml uv.lock* uv.toml .python-version ./

# Build dependencies in a virtual env
RUN uv sync --no-dev --no-install-project

# Stage 2: Runtime image
FROM python:3.13-slim AS runner

WORKDIR /app

# Create a non-privileged user
RUN groupadd -g 10001 appuser && \
    useradd -u 10001 -g appuser -d /app -s /sbin/nologin appuser

# Copy virtualenv and app code
COPY --from=builder /app/.venv /app/.venv
COPY app /app/app

# Set environment path to use virtualenv
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Change ownership of app directory
RUN chown -R appuser:appuser /app

# Switch to non-privileged user
USER appuser

# Expose port
EXPOSE 8000

# Health check using native Python healthcheck script
HEALTHCHECK --interval=10s --timeout=5s --start-period=5s --retries=3 \
  CMD python app/healthcheck.py

# Entry point
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
