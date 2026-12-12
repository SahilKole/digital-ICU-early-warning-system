# Phase 4 Deployment Guide

## Prerequisites
- Python 3.9 or higher
- Trained Phase 3 models available in `models/phase3/` directory.
- Model architecture configurations (especially for custom layers like `AttentionLayer`).

## Installation Steps
1. Clone the repository to the target environment.
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration
Update configuration variables in `config/config_phase4.yaml` to ensure proper paths to model weights, scaler objects, and feature names mappings. 

## Running the API Server
Start the FastAPI server utilizing `uvicorn`:
```bash
uvicorn scripts.phase4.api_app:app --host 0.0.0.0 --port 8000 --workers 4
```

## Running the Demo
Execute the demo script to validate the end-to-end pipeline locally:
```bash
python scripts/phase4/run_demo.py
```
Outputs (JSON, HTML reports and plots) will be saved in `reports/phase4/` and `plots/phase4/`.

## Docker Deployment (Example Dockerfile)
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "scripts.phase4.api_app:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t icu-prediction-api .
docker run -p 8000:8000 icu-prediction-api
```

## Production Considerations
- **GPU Acceleration**: For heavy LSTM/Attention workloads, ensure CUDA is configured and install `tensorflow-gpu`.
- **Scaling**: Deploy via Kubernetes or AWS ECS with load balancing for concurrent batch predictions.
- **Monitoring**: Integrate Prometheus/Grafana to track API latency, error rates, and model drift metrics.

## EHR Integration Patterns
- Configure standard HL7 FHIR parsing to translate patient electronic health records directly into the 77-feature array.
- Integrate webhook callbacks to post predictions back to EHR alerts dashboards.
