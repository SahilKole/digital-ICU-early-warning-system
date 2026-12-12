# ICU Risk Prediction API - Dockerfile
# Production-ready containerized deployment

FROM python:3.11-slim

# Metadata
LABEL maintainer="ICU Risk Prediction Team"
LABEL version="1.0.0"
LABEL description="ICU Patient Deterioration Prediction API"

# Set working directory
WORKDIR /app

# Environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for layer caching
COPY requirements-docker.txt .

# Install Python dependencies with pinned versions
RUN pip install --no-cache-dir -r requirements-docker.txt

# Create non-root user
RUN useradd -m -u 1000 -s /bin/bash appuser && \
    chown -R appuser:appuser /app

# Copy application code
COPY --chown=appuser:appuser scripts/ ./scripts/
COPY --chown=appuser:appuser data/processed/feature_names.json ./data/processed/
COPY --chown=appuser:appuser data/processed/feature_scaler.pkl ./data/processed/

# Copy model artifacts (only trained models, no raw data)
COPY --chown=appuser:appuser models/phase3/xgb_*.pkl ./models/phase3/
COPY --chown=appuser:appuser models/phase3/lstm_model.keras ./models/phase3/
COPY --chown=appuser:appuser models/phase3/attention_lstm_model.keras ./models/phase3/
COPY --chown=appuser:appuser models/phase3/ensemble/meta_learners.pkl ./models/phase3/ensemble/

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health').read()" || exit 1

# Run API server
CMD ["uvicorn", "scripts.phase4.api_app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--log-level", "info"]
