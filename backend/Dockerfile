FROM python:3.14-slim

WORKDIR /app

# Install text-to-speech dependencies
RUN apt-get update && apt-get install -y \
    espeak-ng \
    libespeak-ng1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements ./requirements

RUN pip install --no-cache-dir -r requirements

# Copy backend source code
COPY . .

# Application port
EXPOSE 5000

# Start Flask using Gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--timeout", "300", "wsgi:app"]