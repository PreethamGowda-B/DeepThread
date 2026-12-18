FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY src ./src

EXPOSE 8000

CMD ["sh", "-c", "uvicorn multi_agent_research.server:app --host 0.0.0.0 --port ${PORT:-8000}"]
