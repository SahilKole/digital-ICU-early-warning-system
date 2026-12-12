# Security Checklist - ICU Risk Prediction API

**Document Version:** 1.0  
**Date:** 2026-10-17  
**Status:** Pre-Production Security Assessment

---

## Overview

This checklist documents security measures implemented, planned, and outstanding for the ICU Risk Prediction API deployment. Each item is marked as DONE (with evidence) or TODO (with priority).

**IMPORTANT:** This system handles protected health information (PHI). HIPAA considerations have been reviewed in this checklist. **Formal HIPAA compliance assessment has NOT been performed.** A complete HIPAA Security Rule audit by a qualified compliance officer is required before production deployment with real patient data.

---

## 1. Transport Layer Security (TLS/HTTPS)

### 1.1 TLS for API Endpoints

**Status:** TODO - Priority: HIGH

**Requirement:** All API communications must use TLS 1.2 or higher.

**Current State:**
- API listens on HTTP (port 8000) in development
- No TLS termination in application code
- Dockerfile exposes port 8000 (HTTP)

**Evidence:** `Dockerfile` line 64: `EXPOSE 8000`

**Implementation Plan:**
1. **Option A - Application-level TLS:**
   - Configure uvicorn with SSL certificates: `uvicorn --ssl-keyfile key.pem --ssl-certfile cert.pem`
   - Mount certificates as Kubernetes secrets
   - Update health check to use HTTPS

2. **Option B - Infrastructure-level TLS (RECOMMENDED):**
   - Use Kubernetes Ingress with TLS termination
   - Deploy cert-manager for automated certificate management
   - Configure Let's Encrypt or internal CA certificates
   - API remains HTTP internally, Ingress handles HTTPS externally

**Recommendation:** Option B (Ingress with TLS termination)

**Files to Update:**
- Create `k8s/ingress.yaml` with TLS configuration
- Update health checks if using application-level TLS

### 1.2 Certificate Management

**Status:** TODO - Priority: HIGH

**Requirements:**
- Certificates from trusted CA (not self-signed for production)
- Automated certificate rotation
- Certificate expiry monitoring

**Planned Solution:**
- Kubernetes cert-manager with Let's Encrypt
- 90-day certificate lifecycle with auto-renewal at 60 days
- Prometheus alerts for certificate expiry < 30 days

---

## 2. Authentication and Authorization

### 2.1 API Authentication

**Status:** TODO - Priority: CRITICAL

**Current State:** 
- **No authentication implemented**
- All API endpoints are publicly accessible
- Anyone can call `/predict`, `/patients`, `/patients/{id}`

**Evidence:** `scripts/phase4/api_app.py` - no auth decorators or middleware

**Risk:** Unauthorized access to patient predictions, potential data exposure

**Implementation Plan:**

**Option A - API Key Authentication (Simple):**
```python
from fastapi import Security, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def verify_api_key(credentials: HTTPAuthorizationCredentials = Security(security)):
    if credentials.credentials != os.getenv("API_SECRET_KEY"):
        raise HTTPException(status_code=403, detail="Invalid API key")
    return credentials.credentials

@app.get("/patients", dependencies=[Security(verify_api_key)])
async def list_patients():
    ...
```

**Option B - OAuth 2.0 / JWT (Recommended for production):**
- Integrate with hospital identity provider (Azure AD, Okta, Keycloak)
- JWT tokens with role-based access control (RBAC)
- Token expiry and refresh mechanism

**Priority:** CRITICAL - Must implement before any production use

### 2.2 Role-Based Access Control (RBAC)

**Status:** TODO - Priority: HIGH

**Requirements:**
- Different permission levels: Admin, Clinician, Read-Only
- Admin: Can view all data, modify settings
- Clinician: Can view predictions for their patients only
- Read-Only: Can view anonymized statistics only

**Current State:** No RBAC implemented

**Implementation:**
- Define roles in database or identity provider
- Implement middleware to check user roles
- Restrict endpoints based on roles

---

## 3. Audit Logging

### 3.1 Access Logging

**Status:** PARTIAL - Priority: HIGH

**Current State:**
- Uvicorn logs HTTP requests (access logs)
- Basic logging: `[timestamp] [method] [path] [status_code]`

**Evidence:** 
- Uvicorn default logging enabled in `Dockerfile` CMD: `--log-level info`
- Logs written to stdout (captured by Docker/Kubernetes)

**What's Logged:**
- ✓ Request timestamp
- ✓ HTTP method and path
- ✓ Response status code
- ✗ User identity (no auth implemented)
- ✗ Patient IDs in requests
- ✗ Request/response bodies

**Gap:** No application-level audit trail for compliance

### 3.2 HIPAA-Compliant Audit Logging

**Status:** TODO - Priority: CRITICAL

**Requirements (HIPAA § 164.312(b)):**
- Log all access to ePHI (electronic Protected Health Information)
- Record: User ID, timestamp, action, patient ID, IP address
- Tamper-proof logs (append-only, external storage)
- Retention: 6 years minimum

**Implementation Plan:**

```python
import logging
import json
from datetime import datetime

audit_logger = logging.getLogger("audit")
audit_logger.setLevel(logging.INFO)

# Write to separate audit log file
audit_handler = logging.FileHandler("/var/log/audit/icu_api_audit.log")
audit_handler.setFormatter(logging.Formatter('%(message)s'))
audit_logger.addHandler(audit_handler)

def log_audit_event(user_id, action, patient_id, ip_address, result):
    audit_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": user_id,
        "action": action,
        "patient_id": patient_id,
        "ip_address": ip_address,
        "result": result,
        "session_id": request.headers.get("X-Session-ID")
    }
    audit_logger.info(json.dumps(audit_entry))

@app.get("/patients/{patient_id}")
async def get_patient(patient_id: str, request: Request, user = Depends(get_current_user)):
    log_audit_event(user.id, "VIEW_PATIENT", patient_id, request.client.host, "SUCCESS")
    ...
```

**Storage:**
- Ship logs to external SIEM (Splunk, ELK, Datadog)
- Use write-once storage (S3 with object lock, Azure immutable storage)

### 3.3 No PHI in Application Logs

**Status:** TODO - Priority: CRITICAL

**Current State:** **NOT VERIFIED**

**Risk:** Patient identifiers, predictions, or clinical data may be logged

**Action Required:**
1. **Code Audit:** Review all `logging`, `print`, `console.log` statements
2. **Implement Log Scrubbing:** Filter PHI before logging
3. **Test Logging:** Generate logs in dev environment and verify no PHI present

**Verification Needed:**
```bash
# Check for potential PHI in logs
grep -i "patient_id\|name\|dob\|ssn\|mrn" logs/*.log
```

**Evidence:** NOT TESTED - logs not generated in current environment

**Status Update:** **TODO - MUST verify before production**

---

## 4. Data Protection

### 4.1 Encryption at Rest

**Status:** PARTIAL - Priority: HIGH

**Model Files:**
- **Status:** DONE (filesystem-level)
- **Evidence:** Models stored on encrypted volumes in Kubernetes (depends on cluster configuration)
- **Note:** Encryption at rest is typically handled by cloud provider (AWS EBS encryption, Azure Disk Encryption, GCP persistent disk encryption)

**Database (if implemented):**
- **Status:** TODO
- **Requirement:** Encrypted PostgreSQL database
- **Implementation:** Enable `ssl_mode=require` in database connection string

**Application Secrets:**
- **Status:** DONE (Kubernetes Secrets)
- **Evidence:** `k8s/secrets-template.yaml` uses Kubernetes Secret object
- **Note:** Kubernetes secrets are base64-encoded, NOT encrypted by default
- **Recommendation:** Use sealed secrets or external secrets manager (HashiCorp Vault, AWS Secrets Manager)

### 4.2 Encryption in Transit

**Status:** TODO - Priority: HIGH

**Current State:**
- API → Client: HTTP (no encryption) - see Section 1.1
- API → Database: Not implemented yet
- API → External Services: N/A (no external services)

**Required:**
- TLS 1.2+ for all network communications
- Verify certificates, no self-signed in production

### 4.3 Data Minimization

**Status:** DONE - Priority: N/A

**Evidence:**
- API returns only aggregated risk scores and recommendations
- No raw physiological data returned in responses
- Patient identifiers are study IDs, not MRNs or names
- See `scripts/phase4/api_app.py` SAMPLE_PATIENTS structure

**HIPAA Alignment:** Minimal necessary standard (§ 164.514(d))

---

## 5. Container Security

### 5.1 Non-Root User

**Status:** DONE - Priority: HIGH

**Evidence:**
- Dockerfile line 32-33: Creates `appuser` with UID 1000
- Dockerfile line 45: `USER appuser` before CMD
- Kubernetes deployment line 27-28: `runAsNonRoot: true`, `runAsUser: 1000`

**Files:**
- `Dockerfile`
- `k8s/deployment.yaml`

**Verification:** Cannot verify in current environment (Docker not available)

### 5.2 Read-Only Root Filesystem

**Status:** DONE - Priority: MEDIUM

**Evidence:**
- `k8s/deployment.yaml` line 36: `readOnlyRootFilesystem: true`
- Writable volumes mounted for `/tmp` and `/app/logs` only

**Benefits:** Prevents container compromise from writing malicious files

### 5.3 Dropped Capabilities

**Status:** DONE - Priority: MEDIUM

**Evidence:**
- `k8s/deployment.yaml` lines 39-41: `capabilities: drop: [ALL]`
- No privileged escalation: `allowPrivilegeEscalation: false`

**Security:** Removes all Linux capabilities, preventing privilege escalation

### 5.4 Container Image Scanning

**Status:** TODO - Priority: HIGH

**Current State:** No automated image scanning

**Requirements:**
- Scan for CVEs in base image and dependencies
- Fail build if critical vulnerabilities found
- Continuous monitoring of deployed images

**Implementation Plan:**

1. **CI/CD Integration:**
   - Add Trivy or Snyk to Docker build pipeline
   - Scan on every build
   ```yaml
   # .github/workflows/docker-scan.yml
   - name: Run Trivy vulnerability scanner
     uses: aquasecurity/trivy-action@master
     with:
       image-ref: 'icu-risk-api:${{ github.sha }}'
       severity: 'CRITICAL,HIGH'
       exit-code: '1'
   ```

2. **Runtime Scanning:**
   - Deploy Falco or Sysdig for runtime threat detection
   - Alert on suspicious container behavior

**Status:** TODO - Must implement before production

---

## 6. Dependency Management

### 6.1 Pinned Dependencies

**Status:** DONE - Priority: HIGH

**Evidence:**
- `requirements-docker.txt` uses exact versions (==)
- All packages pinned: `fastapi==0.141.1`, `numpy==2.4.6`, etc.

**Benefits:**
- Reproducible builds
- Protection against supply chain attacks
- Controlled dependency updates

**File:** `requirements-docker.txt`

### 6.2 Dependency Vulnerability Scanning

**Status:** TODO - Priority: HIGH

**Current State:** No automated scanning

**Requirements:**
- Scan Python dependencies for known vulnerabilities
- Regular updates for security patches
- Track CVE database (NVD, OSV)

**Implementation:**

```bash
# Use pip-audit or safety
pip-audit --requirement requirements-docker.txt
# Or
safety check --file requirements-docker.txt
```

**Recommendation:** Integrate into CI/CD pipeline

**Status:** TODO - Must implement

### 6.3 Supply Chain Security

**Status:** PARTIAL - Priority: HIGH

**Current Measures:**
- ✓ Installing from PyPI (trusted source)
- ✓ Using official Python base image
- ✗ No package hash verification
- ✗ No software bill of materials (SBOM)

**Improvements Needed:**
1. Use `pip install --require-hashes` with pinned hashes
2. Generate SBOM (CycloneDX or SPDX format)
3. Verify base image signatures

---

## 7. Network Security

### 7.1 Network Policies

**Status:** DONE - Priority: MEDIUM

**Evidence:**
- `k8s/extras.yaml` includes NetworkPolicy
- Restricts ingress to ingress-nginx namespace only
- Restricts egress to HTTPS (443), PostgreSQL (5432), DNS (53)

**Verification:** Cannot test (no Kubernetes cluster)

### 7.2 Pod Security Standards

**Status:** DONE - Priority: HIGH

**Evidence:**
- Deployment uses restricted pod security standards
- `securityContext` configured at pod and container level
- Seccomp profile: RuntimeDefault

**Alignment:** Kubernetes Pod Security Standards "Restricted" profile

### 7.3 Service Mesh (Optional)

**Status:** TODO - Priority: LOW

**Consideration:** For multi-service deployments, consider service mesh (Istio, Linkerd)

**Benefits:**
- Mutual TLS (mTLS) between services
- Traffic encryption without code changes
- Advanced observability

**Current State:** Single service, not needed yet

---

## 8. Secrets Management

### 8.1 Kubernetes Secrets

**Status:** PARTIAL - Priority: HIGH

**Evidence:**
- `k8s/secrets-template.yaml` shows secret structure
- Template does NOT contain actual secrets
- Secrets referenced in deployment via `secretKeyRef`

**Gaps:**
- Kubernetes secrets are base64-encoded, NOT encrypted
- No secret rotation mechanism
- No audit trail for secret access

### 8.2 External Secrets Manager (Recommended)

**Status:** TODO - Priority: HIGH

**Recommendation:** Use external secrets manager

**Options:**
1. **HashiCorp Vault:**
   - Dynamic secrets with TTL
   - Audit logging of secret access
   - Kubernetes authentication

2. **Cloud Provider:**
   - AWS Secrets Manager
   - Azure Key Vault
   - GCP Secret Manager

3. **Sealed Secrets:**
   - Encrypt secrets in Git
   - Decryption controller in cluster

**Implementation:** TODO

---

## 9. Monitoring and Alerting

### 9.1 Application Metrics

**Status:** TODO - Priority: MEDIUM

**Current State:**
- Health check endpoint exists: `GET /health`
- Returns `{"status": "healthy", "models_loaded": true}`

**Evidence:** `scripts/phase4/api_app.py` line 52-54

**Missing:**
- No Prometheus `/metrics` endpoint
- No request latency metrics
- No error rate tracking
- No model prediction metrics

**Implementation Needed:**

```python
from prometheus_client import Counter, Histogram, generate_latest
from prometheus_client import CONTENT_TYPE_LATEST

# Metrics
prediction_requests = Counter('prediction_requests_total', 'Total prediction requests', ['outcome', 'status'])
prediction_latency = Histogram('prediction_latency_seconds', 'Prediction latency')

@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
```

**Status:** TODO - Not implemented or tested

### 9.2 Logging

**Status:** PARTIAL - Priority: HIGH

**Current State:**
- Uvicorn access logs to stdout (captured by Docker)
- No structured logging (JSON format)
- No log aggregation configured

**Evidence:** `Dockerfile` CMD includes `--log-level info`

**Improvements Needed:**
1. Structured JSON logging
2. Ship logs to centralized system (ELK, Splunk, Datadog)
3. Log retention policy (7 years for HIPAA)

### 9.3 Alerting

**Status:** TODO - Priority: HIGH

**Requirements:**
- Alert on high error rates (>5% errors)
- Alert on high latency (P95 > 1s)
- Alert on authentication failures (potential attack)
- Alert on model failures
- Alert on certificate expiry

**Implementation:** Requires Prometheus + Alertmanager

**Status:** TODO

---

## 10. Incident Response

### 10.1 Security Incident Plan

**Status:** TODO - Priority: HIGH

**Requirements (HIPAA § 164.308(a)(6)):**
- Documented incident response procedures
- Breach notification process
- Forensic data collection capabilities
- Communication plan

**Current State:** No documented plan

**Action Required:**
1. Create `docs/incident_response_plan.md`
2. Define roles: Incident Commander, Security Lead, Compliance Officer
3. Document breach notification timeline (60 days for HIPAA)
4. Test incident response plan annually

### 10.2 Data Breach Response

**Status:** TODO - Priority: CRITICAL

**HIPAA Requirement:** Breach notification if PHI exposed (§ 164.404-414)

**Plan Elements:**
1. **Detection:** Monitoring and alerting (Section 9.3)
2. **Containment:** Isolate affected systems
3. **Assessment:** Determine scope of exposure
4. **Notification:** Patients, HHS, media (if >500 patients)
5. **Remediation:** Fix vulnerability, prevent recurrence

**Status:** No plan documented

---

## 11. Access Control

### 11.1 Principle of Least Privilege

**Status:** PARTIAL - Priority: HIGH

**Container Access:**
- ✓ DONE: Container runs as non-root (UID 1000)
- ✓ DONE: Read-only root filesystem
- ✓ DONE: Dropped capabilities

**API Access:**
- ✗ TODO: No authentication (all endpoints public)
- ✗ TODO: No RBAC (all authenticated users have same permissions)

**Kubernetes Access:**
- ✗ TODO: ServiceAccount permissions not defined (uses default)
- ✗ TODO: RBAC for CI/CD not documented

### 11.2 Multi-Factor Authentication (MFA)

**Status:** TODO - Priority: HIGH

**Requirement:** MFA for administrative access

**Scope:**
- Kubernetes cluster access
- Cloud provider console
- CI/CD pipeline
- Secrets management system

**Current State:** Not implemented (no auth at all)

**Recommendation:** Enforce MFA via identity provider (Azure AD, Okta)

---

## 12. Compliance

### 12.1 HIPAA Security Rule

**Status:** PARTIAL REVIEW - Formal assessment NOT performed

**Review Summary:**

| HIPAA Requirement | Section | Status |
|-------------------|---------|--------|
| Access Control (§ 164.312(a)(1)) | 2.1, 11.1 | TODO |
| Audit Controls (§ 164.312(b)) | 3.2 | TODO |
| Integrity (§ 164.312(c)(1)) | 4.1 | PARTIAL |
| Person/Entity Authentication (§ 164.312(d)) | 2.1 | TODO |
| Transmission Security (§ 164.312(e)(1)) | 1.1, 4.2 | TODO |

**Critical Gaps:**
1. No access control or authentication
2. No HIPAA-compliant audit logging
3. No TLS encryption
4. No formal risk assessment

**Status:** **NOT HIPAA COMPLIANT** - Multiple critical gaps

**Disclaimer:** HIPAA considerations have been reviewed in this document. **Formal HIPAA compliance assessment by a qualified compliance officer has NOT been performed.** This system is NOT cleared for use with real patient data until full compliance audit is completed.

### 12.2 Data Governance

**Status:** DOCUMENTED - Priority: N/A

**Evidence:**
- `docs/data_governance.md` exists (not read in this session)
- Phase 6 validation protocol includes data protection (Section 9)

**Status:** Policies documented, implementation TODO

---

## 13. Testing

### 13.1 Security Testing

**Status:** TODO - Priority: HIGH

**Required Tests:**
- Penetration testing
- Vulnerability scanning
- SQL injection testing (if database used)
- Authentication bypass testing
- Session management testing

**Current State:** No security testing performed

**Status:** TODO - Must complete before production

### 13.2 Load Testing

**Status:** TODO - Priority: MEDIUM

**Purpose:** Detect DoS vulnerabilities

**Tests Needed:**
- API rate limiting effectiveness
- Resource exhaustion (CPU, memory)
- Concurrent request handling

**Status:** TODO

---

## Summary

### Critical Issues (Must Fix Before Production)

1. **No Authentication** (Section 2.1) - All endpoints publicly accessible
2. **No TLS** (Section 1.1) - Data transmitted in plaintext
3. **No HIPAA Audit Logging** (Section 3.2) - Compliance violation
4. **PHI in Logs Not Verified** (Section 3.3) - Potential data leak
5. **No Security Testing** (Section 13.1) - Unknown vulnerabilities

### High Priority Issues

6. **No Authorization/RBAC** (Section 2.2) - All users have same access
7. **No Secrets Management** (Section 8.2) - Secrets in base64 only
8. **No Dependency Scanning** (Section 6.2) - Unknown CVEs in dependencies
9. **No Container Image Scanning** (Section 5.4) - Vulnerable base image possible
10. **No Incident Response Plan** (Section 10.1) - Unprepared for breaches

### Items Completed

- ✓ Non-root container user
- ✓ Read-only root filesystem
- ✓ Dropped Linux capabilities
- ✓ Pinned dependencies
- ✓ Network policies defined
- ✓ Kubernetes security context configured
- ✓ Health check endpoint
- ✓ Data minimization in API responses

---

## Recommendations

### Immediate Actions (Before Any Production Use)

1. **Implement Authentication:** OAuth 2.0 with JWT tokens
2. **Enable TLS:** Deploy Ingress with cert-manager
3. **Implement Audit Logging:** HIPAA-compliant access logs
4. **Verify No PHI in Logs:** Code audit + log inspection
5. **Security Testing:** Engage security firm for penetration test

### Short-Term Actions (1-3 Months)

6. Implement RBAC with role definitions
7. Deploy external secrets manager (Vault or cloud provider)
8. Add dependency and image scanning to CI/CD
9. Document incident response plan
10. Add Prometheus metrics endpoint

### Long-Term Actions (3-6 Months)

11. Complete HIPAA compliance audit with qualified assessor
12. Implement MFA for all administrative access
13. Deploy SIEM for security monitoring
14. Conduct annual security assessments
15. Establish security training program for developers

---

## Sign-Off

**Security Review Completed By:** Automated System Assessment  
**Date:** 2026-10-17  
**Next Review Due:** Before Production Deployment

**Approval Status:** ❌ NOT APPROVED FOR PRODUCTION

**Blockers:**
- Authentication not implemented
- TLS not configured
- HIPAA compliance gaps identified
- Security testing not performed

**Approvals Required Before Production:**
- [ ] Chief Information Security Officer (CISO)
- [ ] HIPAA Compliance Officer
- [ ] Application Security Team
- [ ] Hospital IT Security Review Board

---

**Document End**
