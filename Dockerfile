# Small image: slim Python base, only runtime dependencies.
FROM python:3.12-slim

# Do not write .pyc files, flush logs immediately (important for log shipping).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

# Copy requirements first so Docker can cache the dependency layer.
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ .

# Run as a non-root user (security best practice).
RUN useradd --create-home appuser
USER appuser

EXPOSE 5000

# Docker marks the container "unhealthy" if /health stops answering.
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request as u; u.urlopen('http://localhost:5000/health', timeout=2)"

# gunicorn is a production WSGI server (Flask's built-in server is for development only).
# ONE worker with several threads: prometheus_client keeps counters in process memory,
# so with multiple worker processes every /metrics scrape would show different numbers.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "main:app"]
