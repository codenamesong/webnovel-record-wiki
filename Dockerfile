FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv
WORKDIR /app
ENV UV_NO_CACHE=1 PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY main.py wiki_search.py ./
COPY wiki/ ./wiki/
COPY raw/sources.md ./raw/sources.md

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
