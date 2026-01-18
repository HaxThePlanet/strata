FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy package files
COPY pyproject.toml .
COPY simulator/ ./simulator/

# Install package
RUN pip install --no-cache-dir -e .

# Default command - run demo fleet
CMD ["miner-sim", "demo", "--control-port", "8080"]

# Expose ports
EXPOSE 8080
# Miner ports will be in range 4028+
EXPOSE 4028-4128
