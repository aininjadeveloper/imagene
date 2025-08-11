#!/bin/bash
# Production server startup script for ImageGene FastAPI

echo "Starting ImageGene FastAPI server..."
echo "Environment: $(python --version)"

# Try uvicorn workers first (recommended for FastAPI)
if command -v gunicorn >/dev/null 2>&1; then
    echo "Using Gunicorn with uvicorn workers..."
    exec gunicorn --bind 0.0.0.0:5000 \
                  --worker-class uvicorn.workers.UvicornWorker \
                  --workers 1 \
                  --timeout 120 \
                  --keep-alive 5 \
                  --max-requests 1000 \
                  --max-requests-jitter 100 \
                  main:application
else
    echo "Using uvicorn directly..."
    exec python main.py
fi