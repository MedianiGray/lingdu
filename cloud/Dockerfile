FROM python:3.11-slim

WORKDIR /app
COPY server.py /app/server.py

ENV PORT=8787 \
    HOST=0.0.0.0 \
    DB_PATH=/data/sync.db \
    MAX_BODY=16777216

VOLUME /data
EXPOSE 8787

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import os,urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:%s/api/health'%os.environ.get('PORT','8787')).read()" || exit 1

CMD ["python", "server.py"]
