FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data

EXPOSE 8000

# Ollama runs on the host: docker run -e OLLAMA_HOST=http://host.docker.internal:11434 ...
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
