FROM ghcr.io/astral-sh/uv:latest AS uv

FROM python:3.13-slim

COPY --from=uv /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/home/app/.venv/bin:${PATH}"

ARG APP_DIR
ARG ASGI_MODULE

RUN useradd --create-home --home-dir /home/app app

USER app
WORKDIR /home/app

COPY --chown=app:app pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

WORKDIR /home/app/${APP_DIR}
COPY --chown=app:app ${APP_DIR}/ ./
RUN if [ "$APP_DIR" = "backend" ]; then mkdir -p static; fi
ENV ASGI_MODULE=${ASGI_MODULE}

CMD ["sh", "-c", "uvicorn ${ASGI_MODULE}:application --host 0.0.0.0 --port 8000 --workers 2"]
