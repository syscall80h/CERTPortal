FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.lock ./
RUN pip install --no-cache-dir --no-deps -r requirements.lock

# Development: the source is bind-mounted on /srv and uvicorn reloads on change.
FROM base AS dev
RUN pip install --no-cache-dir pytest==9.2.0
ENV PYTHONPATH=/srv
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Production (default target).
FROM base AS prod
COPY pyproject.toml alembic.ini ./
COPY app ./app
COPY migrations ./migrations
RUN pip install --no-cache-dir --no-deps . && useradd --system --uid 10001 certportal
USER certportal
EXPOSE 8000
# The API is only reachable through the web container, so trusting forwarded headers from any peer is safe here.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
