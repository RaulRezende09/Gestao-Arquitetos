FROM python:3.12-slim

WORKDIR /app

# psycopg2-binary já traz os binários necessários; libpq-dev não é obrigatório,
# mas gcc é útil caso alguma dependência precise compilar.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Aplica as migrations pendentes e sobe a API.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
