FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml .
COPY src ./src
COPY automations/06-interactive-lead-magnet ./automations/06-interactive-lead-magnet

RUN pip install --no-cache-dir -e . && pip install --no-cache-dir fastapi uvicorn

EXPOSE 8000
CMD ["uvicorn", "automations.06-interactive-lead-magnet.app:app", "--host", "0.0.0.0", "--port", "8000"]
