FROM python:3.13-slim

RUN pip install --no-cache-dir uv==0.11.32
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev
# The number is fixed because backup/restore.sh gives the files to it.
RUN useradd --system --uid 999 sonder
# Images in notes. A new volume mounted here takes this owner.
RUN mkdir -p /data/files && chown sonder /data/files
ENV SONDER_FILES_DIR=/data/files
USER sonder
ENV PATH="/app/.venv/bin:$PATH"
CMD ["uvicorn", "--factory", "sonder.api.app:create_app", "--host", "0.0.0.0"]
