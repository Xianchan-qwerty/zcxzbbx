FROM python:3.11-slim

LABEL maintainer="CTF Challenge — zenki's world"
LABEL description="H4Perps CTF Web Challenge — Medium/Hard"

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    sqlite3 \
    zip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY app/ .

# Create data directory for SQLite
RUN mkdir -p /app/data

# Place the flag
RUN echo "H4Perps{welcome_to_zenkis_world}" > /flag.txt && \
    chmod 444 /flag.txt

# Entrypoint: initialize DB then run app
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 5000

ENTRYPOINT ["/entrypoint.sh"]
