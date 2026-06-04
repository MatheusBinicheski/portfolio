FROM mcr.microsoft.com/playwright/python:v1.45.0-jammy

WORKDIR /app
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e .

COPY app/ ./app/

ENV WORKER_CONCURRENCY=2 PYTHONUNBUFFERED=1
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
