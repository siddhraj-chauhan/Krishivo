# Krishivo

AI-powered Agricultural Operating System for India.

---

## Developer Workflows

This project supports two development setups: **Docker-First Development** (recommended/primary) and **Local Virtual-Environment Development** (optional).

### 1. Docker-First Development (Primary)

No local installation of Python, databases, or system-level dependencies is required. Everything runs inside isolated Docker containers.

#### Prerequisites
* Git
* Docker Desktop
* (Optional) VS Code + Dev Containers Extension

#### Setup & Development
1. **Clone the repository:**
   ```bash
   git clone <repo-url>
   cd Krishivo
   ```

2. **Start the containers (infrastructure & backend app):**
   ```bash
   # Starts Postgres, Redis, Qdrant, MinIO, Mailpit, and Backend
   docker compose up -d
   ```
   Or using the root task runner:
   ```bash
   task docker-up
   ```

3. **Hot-reloading:**
   The backend service is configured to mount local files. Code changes will trigger automatic server reload inside the container.

4. **Stop containers:**
   ```bash
   task docker-down
   ```

---

### 2. Local Virtual-Environment Development (Optional)

If you prefer executing Python tooling locally (e.g., using IDE debuggers directly on the host).

#### Prerequisites
* Python 3.13
* [uv](https://github.com/astral-sh/uv) (fast Python package installer)

#### Setup & Development
1. **Set up the virtual environment:**
   ```bash
   # Automatically creates .venv and syncs dependencies
   uv sync --directory apps/backend
   ```

2. **Start backing services:**
   You can still run databases via docker compose while running the app locally:
   ```bash
   docker compose up -d postgres redis qdrant minio mailpit
   ```

3. **Run the backend locally:**
   ```bash
   task dev
   ```

---

## Dependency Management & Tooling

We use `pyproject.toml` and `uv.lock` as the canonical source of truth for dependencies.

### Dependency Groups
Install specific sets of dependencies using groups:
* `default`: Base FastAPI + DB + Telemetry drivers.
* `dev`: Quality checks (`ruff`, `mypy`, `bandit`, `pip-audit`).
* `test`: Testing suite (`pytest`, `pytest-asyncio`, `pytest-cov`, `httpx`).
* `ai`: AI interfaces (`litellm`, `langchain-core`).
* `docs`: Technical documentation (`mkdocs`, `mkdocs-material`).

To sync a specific group:
```bash
uv sync --group dev --group test --directory apps/backend
```

### External requirements.txt Generation
`requirements.txt` is generated automatically from the lockfile for external tooling compatibility. Do **not** edit it manually.
To regenerate:
```bash
uv pip compile apps/backend/pyproject.toml -o apps/backend/requirements.txt
```

---

## VS Code Dev Container

If you use VS Code, open the workspace root in a Dev Container to get a fully configured workspace with `uv` preloaded and core extensions installed automatically.
