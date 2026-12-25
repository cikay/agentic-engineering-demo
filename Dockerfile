FROM python:3.13-slim AS libraries
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/srv PIP_NO_CACHE_DIR=1
COPY pyproject.toml ./
RUN pip install --quiet .
RUN useradd --create-home app

FROM libraries AS tests
RUN pip install --quiet --group dev
COPY . .
RUN chown app /srv
USER app
CMD ["python", "-m", "pytest", "--cov"]

FROM libraries AS app
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
USER app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
