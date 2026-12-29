# CSFLite container (design §12, INV-26). Two stages: Poetry stays in the build stage.

# --- build: resolve the locked runtime dependencies into /opt/venv ---------------------------------
FROM python:3.12.15-slim AS build

ENV POETRY_VERSION=2.4.3 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    VIRTUAL_ENV=/opt/venv \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN pip install "poetry==${POETRY_VERSION}" \
    && python -m venv /opt/venv

ENV PATH="/opt/venv/bin:${PATH}"

WORKDIR /build
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root --no-ansi

# --- runtime: the app and its virtualenv, no Poetry, non-root ------------------------------------
FROM python:3.12.15-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:${PATH}" \
    DJANGO_SETTINGS_MODULE=csflite.settings \
    PORT=8000

RUN groupadd --system --gid 10001 csflite \
    && useradd --system --uid 10001 --gid csflite --no-create-home --shell /usr/sbin/nologin csflite \
    && mkdir /data \
    && chown csflite:csflite /data

COPY --from=build /opt/venv /opt/venv

WORKDIR /app
COPY manage.py ./
COPY csflite/ csflite/
COPY tools/ tools/
COPY data/ data/

# Gather the static files into /app/staticfiles for WhiteNoise (design §12). Startup needs a secret key,
# so this one command gets a random one that is used once and never stored (INV-18).
RUN CSFLITE_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')" \
    python manage.py collectstatic --noinput

USER csflite

EXPOSE 8000

# Calls /healthz with a Host taken from CSFLITE_ALLOWED_HOSTS (G-10).
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD ["python", "/app/csflite/healthcheck.py"]

# One Gunicorn worker on 0.0.0.0:$PORT. Gunicorn writes its error log to stderr, so 2>&1 sends it to
# stdout with the rest of the logs (INV-26). Gunicorn's control socket is off: nothing uses it.
CMD ["sh", "-c", "exec gunicorn --workers 1 --timeout 120 --bind 0.0.0.0:${PORT} --access-logfile - --error-logfile - --no-control-socket csflite.wsgi:application 2>&1"]
