# Hugging Face Spaces (Docker SDK) Configuration
# Copy this Dockerfile as root Dockerfile or set `app_port: 8501` in Space README.md YAML.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860 \
    CONTAINER_RUNTIME=docker

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY config.py app.py worker.py start_cloud.sh alembic.ini ./
COPY .streamlit ./.streamlit
COPY backend ./backend
COPY alembic ./alembic

RUN mkdir -p /app/data && chmod +x /app/start_cloud.sh \
    && useradd -m -u 1000 user && chown -R user:user /app
USER user

EXPOSE 7860
CMD ["sh", "start_cloud.sh"]
