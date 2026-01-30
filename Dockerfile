FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install system dependencies if needed (none for now)
# RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*

# Create a non-root user
RUN groupadd -r botuser && useradd -r -g botuser botuser

# Create and activate virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY bot/ ./bot/

# Change ownership to non-root user
RUN chown -R botuser:botuser /app /opt/venv
USER botuser

# Using shell form to allow environment variable expansion
CMD gunicorn app:app --worker-class aiohttp.GunicornWebWorker --bind 0.0.0.0:$PORT
