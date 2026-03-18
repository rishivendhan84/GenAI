# FROM python:3.11-slim

# WORKDIR /app

# # Install system dependencies
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     build-essential \
#     && rm -rf /var/lib/apt/lists/*

# # Copy requirements first for layer caching
# COPY requirements.txt .

# # Improve pip reliability (inside Docker, not PowerShell)
# RUN pip install --upgrade pip && \
#     pip config set global.timeout 1000 && \
#     pip config set global.retries 10 && \
#     pip config set global.progress_bar off

# # Install dependencies
# RUN pip install --no-cache-dir --prefer-binary -r requirements.txt
# # RUN pip install --no-cache-dir -r requirements.txt

# # Copy source code
# COPY src/ src/
# COPY data/ data/

# # Create non-root user
# RUN adduser --disabled-password --gecos '' appuser
# USER appuser

# EXPOSE 8000

# CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]

FROM python:3.11-slim

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y \
    curl \
    ca-certificates \
    gcc \
    && update-ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Make pip stable (VERY IMPORTANT)
RUN pip install --upgrade pip && \
    pip config set global.timeout 1000 && \
    pip config set global.retries 10 && \
    pip config set global.progress_bar off

# Install dependencies (heavy ones included)
RUN pip install --no-cache-dir --prefer-binary -r requirements.txt

COPY . .

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]