FROM python:3.13-slim

RUN pip install --no-cache-dir uv==0.11.32
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev
RUN useradd --system sonder
USER sonder
ENV PATH="/app/.venv/bin:$PATH"
CMD ["uvicorn", "--factory", "sonder.api.app:create_app", "--host", "0.0.0.0"]
