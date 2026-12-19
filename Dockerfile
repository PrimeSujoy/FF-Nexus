FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CONTAINER_RUNTIME=docker

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY config.py app.py worker.py start_cloud.sh alembic.ini ./
COPY .streamlit ./.streamlit
COPY backend ./backend
COPY alembic ./alembic
COPY telegram-bot ./telegram-bot

RUN mkdir -p /app/data && chmod +x /app/start_cloud.sh \
    && useradd -m -u 1000 nexus && chown -R nexus:nexus /app
USER nexus

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import os, urllib.request; p=os.getenv('PORT','8501'); urllib.request.urlopen(f'http://127.0.0.1:{p}/_stcore/health', timeout=4)"

CMD ["sh", "start_cloud.sh"]
