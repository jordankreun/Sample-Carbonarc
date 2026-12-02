FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000

WORKDIR /app

# Dependencies first so code edits don't bust the pip cache layer.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY wsgi.py .

# Run as a non-root user. /data holds the SQLite file when STORE=sqlite.
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser

EXPOSE 5000

# One worker process (the store is in-memory, so more processes would each
# have their own data), several threads (the store's lock makes that safe).
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT} --workers 1 --threads 4 --access-logfile - wsgi:app"]
