FROM python:3.12-slim

# uv is copied in as a static binary — no separate install step needed.
COPY --from=ghcr.io/astral-sh/uv:0.5.11 /uv /uvx /bin/

WORKDIR /app

# Copying only the dependency manifests first means Docker's layer cache is
# reused for `uv sync` as long as dependencies haven't changed — editing
# app code alone won't force a full reinstall on every rebuild.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY . .
RUN uv sync --frozen

ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
