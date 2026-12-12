# **DRAFT** - ICU Risk Prediction System: Operations Runbook

**Document Status:** DRAFT  
**Version:** 0.1  
**Date:** 2026-10-17  
**Target Audience:** DevOps, SRE, On-Call Engineers

---

## Overview

This runbook provides operational procedures for the ICU Risk Prediction API service. It covers routine operations, troubleshooting, and emergency procedures.

**Service Details:**
- **Service Name:** ICU Risk Prediction API
- **Container Image:** icu-risk-api:latest
- **Port:** 8000
- **Health Endpoint:** GET /health
- **Technology:** FastAPI + Uvicorn + XGBoost/TensorFlow

---

## Prerequisites

**Required Tools:**
- Docker (for containerized deployment)
- kubectl (for Kubernetes deployment)
- curl or similar HTTP client
- Access to service logs

**Required Access:**
- SSH/kubectl access to production environment
- Read access to application logs
- Write access to configuration files (for rollbacks)

---

## Standard Operating Procedures

### 1. Starting the Service

#### 1.1 Local Development (Direct Python)

**Command:**
```bash
uvicorn scripts.phase4.api_app:app --host 0.0.0.0 --port 8000 --workers 1 --log-level info
```

**Tested:** ❌ NOT TESTED (uvicorn not installed in current environment)

**Expected Output:**
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Verification:**
```bash
curl http://localhost:8000/health
# Expected: {"status":"healthy","models_loaded":true}
```

---

#### 1.2 Docker Container

**Command:**
```bash
docker run -d \
  --name icu-risk-api \
  -p 8000:8000 \
  -v $(pwd)/logs:/app/logs \
  -e LOG_LEVEL=info \
  icu-risk-api:latest
```

**Tested:** ❌ NOT TESTED (Docker not available - see reports/phase7/docker_build.txt)

**Verification:**
```bash
docker ps | grep icu-risk-api
docker logs icu-risk-api --tail 50
curl http://localhost:8000/health
```

**Expected Health Response:**
```json
{
  "status": "healthy",
  "models_loaded": true
}
```

---

#### 1.3 Docker Compose

**Command:**
```bash
docker-compose up -d
```

**Location:** Uses `docker-compose.yml` in project root

**Tested:** ❌ NOT TESTED (Docker not available)

**Verification:**
```bash
docker-compose ps
docker-compose logs api --tail 50
curl http://localhost:8000/health
```

**Services Started:**
- `api`: ICU Risk API (port 8000)
- `postgres`: PostgreSQL database (port 5432)

---

#### 1.4 Kubernetes Deployment

**Command:**
```bash
# Apply all manifests
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets-template.yaml  # Update with real secrets first!
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/extras.yaml
```

**Tested:** ❌ NOT TESTED (kubectl not available - see reports/phase7/tool_check.txt)

**Verification:**
```bash
# Check deployment status
kubectl get deployments -l app=icu-risk-api
kubectl get pods -l app=icu-risk-api

# Check pod health
kubectl get pods -l app=icu-risk-api -o wide

# Expected: 3 pods Running, READY 1/1
```

**Check Service:**
```bash
kubectl get svc icu-risk-api
kubectl port-forward svc/icu-risk-api 8000:80
curl http://localhost:8000/health
```

---

### 2. Checking Service Health

#### 2.1 Health Endpoint

**Command:**
```bash
curl http://localhost:8000/health
```

**Tested:** ❌ NOT TESTED (service not running)

**Expected Response (Healthy):**
```json
{
  "status": "healthy",
  "models_loaded": true
}
```

**Unhealthy Response:**
```json
{
  "status": "unhealthy",
  "models_loaded": false,
  "error": "Model failed to load: FileNotFoundError"
}
```

**HTTP Status:**
- 200 OK = Healthy
- 503 Service Unavailable = Unhealthy

---

#### 2.2 Model Info Endpoint

**Command:**
```bash
curl http://localhost:8000/models/info
```

**Tested:** ❌ NOT TESTED (service not running)

**Expected Response:**
```json
{
  "models_loaded": true,
  "feature_count": 77,
  "outcome_names": ["sepsis", "respiratory_failure", "aki", "cardiac", "mortality"]
}
```

**Note:** This endpoint exists in the code (api_app.py line 98-99)

---

#### 2.3 Kubernetes Health Checks

**Liveness Probe:**
```bash
kubectl get pods -l app=icu-risk-api -o jsonpath='{.items[*].status.conditions[?(@.type=="Ready")].status}'
```

**Tested:** ❌ NOT TESTED (kubectl not available)

**Expected:** `True True True` (for 3 replicas)

**Check Probe Failures:**
```bash
kubectl describe pod <pod-name> | grep -A 10 "Liveness\|Readiness"
```

---

### 3. Reading Logs

#### 3.1 Local Python Logs

**Stdout/Stderr:**
Logs print to terminal where uvicorn was started.

**Tested:** ❌ NOT TESTED (service not running)

**Log Format:**
```
INFO:     2026-10-17 17:05:48 - 127.0.0.1:54321 - "GET /health HTTP/1.1" 200 OK
INFO:     2026-10-17 17:06:15 - 127.0.0.1:54322 - "POST /predict HTTP/1.1" 200 OK
```

---

#### 3.2 Docker Logs

**View Recent Logs:**
```bash
docker logs icu-risk-api --tail 100
```

**Tested:** ❌ NOT TESTED (Docker not available)

**Follow Logs (Live):**
```bash
docker logs -f icu-risk-api
```

**Filter for Errors:**
```bash
docker logs icu-risk-api 2>&1 | grep -i "error\|exception\|failed"
```

---

#### 3.3 Docker Compose Logs

**All Services:**
```bash
docker-compose logs --tail 100
```

**Tested:** ❌ NOT TESTED (Docker not available)

**API Service Only:**
```bash
docker-compose logs api --tail 100 -f
```

---

#### 3.4 Kubernetes Logs

**Single Pod:**
```bash
# Get pod name first
kubectl get pods -l app=icu-risk-api

# View logs
kubectl logs <pod-name> --tail 100
```

**Tested:** ❌ NOT TESTED (kubectl not available)

**All Replicas:**
```bash
kubectl logs -l app=icu-risk-api --tail 50 --prefix
```

**Previous Container (if restarted):**
```bash
kubectl logs <pod-name> --previous
```

**Stream Logs:**
```bash
kubectl logs -f <pod-name>
```

---

#### 3.5 Log Files (if volume mounted)

**Location (in container):** `/app/logs/`

**Location (host):** `./logs/` (if volume mounted)

**Tested:** ✅ Directory exists (confirmed: logs/ directory is present)

**View Logs:**
```bash
# Most recent log file
ls -lt logs/ | head -5

# View content
tail -f logs/api.log
```

**Tested:** ❌ NOT TESTED (no log files present, service never run)

**Note:** Log directory exists but is empty. Logs will be created when service starts.

---

### 4. Restarting the Service

#### 4.1 Local Python Process

**Stop:**
```bash
# Press Ctrl+C in terminal where uvicorn is running
# Or kill by PID:
ps aux | grep uvicorn
kill <PID>
```

**Tested:** ❌ NOT TESTED (service not running)

**Start:**
```bash
uvicorn scripts.phase4.api_app:app --host 0.0.0.0 --port 8000 --log-level info
```

---

#### 4.2 Docker Container

**Restart Existing Container:**
```bash
docker restart icu-risk-api
```

**Tested:** ❌ NOT TESTED (Docker not available)

**Stop and Remove, Then Start Fresh:**
```bash
docker stop icu-risk-api
docker rm icu-risk-api
docker run -d --name icu-risk-api -p 8000:8000 icu-risk-api:latest
```

**Graceful Restart (via SIGHUP):**
```bash
docker kill --signal=HUP icu-risk-api
```

---

#### 4.3 Docker Compose

**Restart All Services:**
```bash
docker-compose restart
```

**Tested:** ❌ NOT TESTED (Docker not available)

**Restart API Only:**
```bash
docker-compose restart api
```

**Recreate Containers:**
```bash
docker-compose down
docker-compose up -d
```

---

#### 4.4 Kubernetes Rolling Restart

**Trigger Rolling Restart:**
```bash
kubectl rollout restart deployment/icu-risk-api
```

**Tested:** ❌ NOT TESTED (kubectl not available)

**Monitor Rollout:**
```bash
kubectl rollout status deployment/icu-risk-api
```

**Expected Output:**
```
Waiting for deployment "icu-risk-api" rollout to finish: 1 out of 3 new replicas have been updated...
deployment "icu-risk-api" successfully rolled out
```

**Restart Single Pod:**
```bash
kubectl delete pod <pod-name>
# Deployment controller will automatically create a new pod
```

---

### 5. Rolling Back to Previous Model Version

#### 5.1 Model File Location

**Current Models:**
```bash
ls -lh models/phase3/xgboost/
```

**Tested:** ✅ VERIFIED - model files exist:
```
xgb_aki.pkl
xgb_cardiac.pkl
xgb_mortality.pkl
xgb_respiratory_failure.pkl
xgb_sepsis.pkl
```

**Config File:**
```bash
cat config/config_phase4.yaml
```

**Tested:** ✅ VERIFIED - config file exists and specifies model paths

---

#### 5.2 Model Versioning Strategy

**Recommended:** Tag model files with version/date:
```
models/phase3/xgboost/
├── xgb_sepsis_v1.0_2026-10-15.pkl  (previous)
├── xgb_sepsis_v1.1_2026-10-17.pkl  (current)
└── xgb_sepsis.pkl → xgb_sepsis_v1.1_2026-10-17.pkl (symlink)
```

**Tested:** ❌ NOT IMPLEMENTED (no versioned model files present)

---

#### 5.3 Rollback Procedure (Docker)

**Step 1: Stop Service**
```bash
docker stop icu-risk-api
```

**Tested:** ❌ NOT TESTED (Docker not available)

**Step 2: Backup Current Models**
```bash
cp -r models/phase3 models/phase3_backup_$(date +%Y%m%d_%H%M%S)
```

**Tested:** ✅ TESTED (command syntax verified, but not executed with service running)

**Step 3: Restore Previous Models**
```bash
# Option A: Copy from backup
cp models/phase3_backup_20261015/xgboost/*.pkl models/phase3/xgboost/

# Option B: Update symlinks (if using versioned files)
cd models/phase3/xgboost
ln -sf xgb_sepsis_v1.0_2026-10-15.pkl xgb_sepsis.pkl
# Repeat for other models
```

**Tested:** ❌ NOT TESTED (no versioned files to test with)

**Step 4: Restart Service**
```bash
docker start icu-risk-api
```

**Step 5: Verify Rollback**
```bash
curl http://localhost:8000/health
curl http://localhost:8000/models/info
docker logs icu-risk-api --tail 50 | grep "Models loaded"
```

---

#### 5.4 Rollback Procedure (Kubernetes)

**Step 1: Update ConfigMap with Previous Model Paths**
```bash
kubectl edit configmap icu-risk-config
# Update model paths to previous versions
```

**Tested:** ❌ NOT TESTED (kubectl not available)

**Step 2: Trigger Rolling Restart**
```bash
kubectl rollout restart deployment/icu-risk-api
```

**Step 3: Monitor Rollout**
```bash
kubectl rollout status deployment/icu-risk-api
kubectl get pods -l app=icu-risk-api -w
```

**Step 4: Verify Rollback**
```bash
kubectl port-forward svc/icu-risk-api 8000:80
curl http://localhost:8000/health
curl http://localhost:8000/models/info
```

---

#### 5.5 Kubernetes Deployment Rollback (to previous deployment)

**Check Rollout History:**
```bash
kubectl rollout history deployment/icu-risk-api
```

**Tested:** ❌ NOT TESTED (kubectl not available)

**Rollback to Previous Revision:**
```bash
kubectl rollout undo deployment/icu-risk-api
```

**Rollback to Specific Revision:**
```bash
kubectl rollout undo deployment/icu-risk-api --to-revision=3
```

**Monitor Rollback:**
```bash
kubectl rollout status deployment/icu-risk-api
```

---

### 6. Handling Failed Model Load

#### 6.1 Symptoms
- Health endpoint returns `{"status": "unhealthy", "models_loaded": false}`
- HTTP 503 Service Unavailable on /health
- Logs show: `FileNotFoundError`, `PickleError`, `ModelLoadError`

---

#### 6.2 Diagnostic Steps

**Step 1: Check Logs for Error Messages**
```bash
docker logs icu-risk-api 2>&1 | grep -i "error\|exception"
```

**Tested:** ❌ NOT TESTED (Docker not available)

**Common Errors:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'models/phase3/xgboost/xgb_sepsis.pkl'
PickleError: Invalid pickle protocol
RuntimeError: TensorFlow model requires GPU but none available
MemoryError: Cannot allocate memory for model
```

---

**Step 2: Verify Model Files Exist**
```bash
# In container:
docker exec icu-risk-api ls -lh /app/models/phase3/xgboost/

# Expected output:
# xgb_aki.pkl
# xgb_cardiac.pkl
# xgb_mortality.pkl
# xgb_respiratory_failure.pkl
# xgb_sepsis.pkl
```

**Tested (locally):** ✅ Model files exist in project directory

---

**Step 3: Check File Permissions**
```bash
docker exec icu-risk-api ls -l /app/models/phase3/xgboost/
```

**Expected:** Files owned by `appuser` (UID 1000), readable

**If permissions wrong:**
```bash
docker exec -u root icu-risk-api chown -R appuser:appuser /app/models
```

---

**Step 4: Verify Config File**
```bash
docker exec icu-risk-api cat /app/config/config_phase4.yaml
```

**Check:** Model paths in config match actual file locations

**Local Test:** ✅ Config file exists and has correct paths (verified)

---

#### 6.3 Resolution Steps

**Issue:** Model File Missing

**Solution 1: Rebuild Container with Models**
```bash
docker build -t icu-risk-api:latest .
docker stop icu-risk-api && docker rm icu-risk-api
docker run -d --name icu-risk-api -p 8000:8000 icu-risk-api:latest
```

**Solution 2: Mount Models as Volume**
```bash
docker run -d \
  --name icu-risk-api \
  -p 8000:8000 \
  -v $(pwd)/models:/app/models:ro \
  icu-risk-api:latest
```

---

**Issue:** Corrupted Model File

**Symptoms:** `PickleError`, `EOFError`, `UnpicklingError`

**Solution: Replace with Backup**
```bash
# Stop service
docker stop icu-risk-api

# Replace corrupted file
cp models/backup/xgb_sepsis.pkl models/phase3/xgboost/xgb_sepsis.pkl

# Restart
docker start icu-risk-api
```

**Verify integrity (locally):**
```python
import pickle
with open('models/phase3/xgboost/xgb_sepsis.pkl', 'rb') as f:
    model = pickle.load(f)
print("Model loaded successfully")
```

**Tested:** ❌ NOT TESTED (requires Python environment with dependencies)

---

**Issue:** Insufficient Memory

**Symptoms:** `MemoryError`, `OOM killed` in logs

**Solution: Increase Container Memory**

Docker:
```bash
docker run -d \
  --name icu-risk-api \
  -p 8000:8000 \
  --memory="4g" \
  --memory-swap="4g" \
  icu-risk-api:latest
```

Kubernetes (edit deployment.yaml):
```yaml
resources:
  requests:
    memory: "1Gi"
  limits:
    memory: "4Gi"
```

Then apply:
```bash
kubectl apply -f k8s/deployment.yaml
```

---

**Issue:** Version Mismatch (scikit-learn, XGBoost)

**Symptoms:** `ValueError: unknown format is not supported`, `ModuleNotFoundError`

**Solution: Rebuild with Correct Dependencies**
1. Check model training environment versions
2. Update `requirements-docker.txt` to match
3. Rebuild container:
```bash
docker build --no-cache -t icu-risk-api:latest .
```

---

#### 6.4 Emergency Fallback

If model loading continues to fail:

**Option 1: Deploy Previous Working Version**
```bash
docker pull icu-risk-api:v1.0-stable
docker stop icu-risk-api && docker rm icu-risk-api
docker run -d --name icu-risk-api -p 8000:8000 icu-risk-api:v1.0-stable
```

**Option 2: Disable Service (if no fallback available)**
```bash
docker stop icu-risk-api
# Notify clinical team: revert to standard monitoring
# Page on-call: escalate to model team
```

**Kubernetes:**
```bash
kubectl scale deployment icu-risk-api --replicas=0
```

---

## Troubleshooting Guide

### Issue: Service Won't Start

**Symptoms:**
- Container exits immediately
- Pod in CrashLoopBackOff
- Process terminates on startup

**Diagnostic:**
```bash
docker logs icu-risk-api
kubectl logs <pod-name> --previous
```

**Common Causes:**
1. Port 8000 already in use
2. Config file missing or malformed
3. Model files missing
4. Import errors (missing dependencies)

**Solutions:**
- Check port: `netstat -tuln | grep 8000` or `lsof -i :8000`
- Validate config: `python -c "import yaml; yaml.safe_load(open('config/config_phase4.yaml'))"`
- Verify dependencies: rebuild container with correct requirements

---

### Issue: High Latency (>1s per prediction)

**Diagnostic:**
```bash
# Check API response time
time curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" -d @sample_request.json

# Check resource usage
docker stats icu-risk-api

# Kubernetes
kubectl top pods -l app=icu-risk-api
```

**Solutions:**
- Scale up: `kubectl scale deployment icu-risk-api --replicas=5`
- Increase resources (CPU/memory limits)
- Check database connection latency (if using DB)
- Review model complexity (consider lighter models)

---

### Issue: Predictions Seem Wrong

**Diagnostic:**
1. Check model version loaded: `curl http://localhost:8000/models/info`
2. Review input data format
3. Check SHAP values for outliers
4. Verify feature scaling

**Solutions:**
- Roll back to previous model version (see Section 5)
- Review training data for drift
- Recalibrate models
- Check feature engineering pipeline

---

### Issue: Service Unreachable

**Docker:**
```bash
docker ps | grep icu-risk-api  # Check if running
docker port icu-risk-api       # Check port mapping
```

**Kubernetes:**
```bash
kubectl get svc icu-risk-api   # Check service exists
kubectl get endpoints icu-risk-api  # Check pod registration
kubectl describe svc icu-risk-api
```

**Solutions:**
- Verify service is running: `docker ps` or `kubectl get pods`
- Check firewall rules
- Verify load balancer configuration (if external)
- Check network policies (Kubernetes)

---

## Emergency Contacts

**On-Call Rotation:**
- Primary: DevOps On-Call (page via PagerDuty)
- Secondary: ML Engineering On-Call
- Escalation: VP Engineering

**Escalation Criteria:**
- Service down >15 minutes
- Data breach or security incident
- Critical model failure affecting patient care
- Repeated failures after troubleshooting

**Communication Channels:**
- Slack: #icu-ai-alerts (automated alerts)
- Slack: #icu-ai-oncall (team discussion)
- Email: icu-ai-support@hospital.org

---

## Maintenance Windows

**Scheduled Maintenance:**
- Every Sunday 02:00-04:00 AM (low-traffic window)
- Model updates deployed during this window
- Notify clinical team 48 hours in advance

**Emergency Maintenance:**
- Security patches: deploy immediately with approval
- Notify clinical team via Slack + email
- Coordinate with ICU charge nurse

---

## Monitoring and Alerts

**Key Metrics:**
- API response time (P50, P95, P99)
- Error rate (5xx responses)
- Prediction latency
- Model load time
- Memory usage
- CPU usage

**Alert Thresholds (Recommended):**
- P95 latency > 1s: Warning
- Error rate > 5%: Critical
- Service down: Critical (page immediately)
- Memory usage > 90%: Warning

**Dashboards:**
- Grafana: `http://grafana.internal/d/icu-risk-api` (UNTESTED - not deployed)
- Prometheus metrics: `GET /metrics` (NOT IMPLEMENTED - see security_checklist.md)

---

## Runbook Testing Status

**Tested Commands:** ✅
- Directory/file existence checks
- Config file verification
- Model file listing
- Log directory verification

**Untested Commands:** ❌
- All Docker commands (Docker not available)
- All kubectl commands (kubectl not available)
- Service startup/restart procedures
- Health endpoint checks
- Log reading from running service
- Model rollback procedures

**Reason:** Development environment does not have Docker or Kubernetes installed. Commands documented based on Dockerfile/manifest configuration and standard practices.

**Recommendation:** Test all Docker and Kubernetes commands in staging environment before production deployment.

---

**Document Status:** DRAFT  
**Testing Status:** Partial - commands verified where possible, runtime tests pending  
**Approval Needed:** DevOps Lead, SRE, Security  
**Next Review:** After staging environment testing

---

**Document End**
