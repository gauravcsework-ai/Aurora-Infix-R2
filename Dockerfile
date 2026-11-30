
FROM python:3.14.10-slim

WORKDIR /app

# System dependencies for CPU inference and voice
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ffmpeg \
    espeak-ng \
    libespeak1 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
    torch \
    --index-url https://download.pytorch.org/whl/cpu

# Install your existing Python dependencies
COPY backend/requirements.txt /app/requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

# Copy your existing project
COPY . .

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app:/app/backend
ENV HF_HOME=/app/model-cache

EXPOSE 5000

# Run the existing Flask application
CMD ["gunicorn", "--workers", "1", "--threads", "2", "--timeout", "300", "--bind", "0.0.0.0:5000", "backend.app:app"]