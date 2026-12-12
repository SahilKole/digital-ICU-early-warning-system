# **DRAFT** - ICU Risk Prediction System: Incident Report Template

**Document Status:** DRAFT  
**Version:** 0.1  
**Date:** 2026-10-17  
**Purpose:** Standardized incident reporting for service disruptions, model failures, and security events

---

## Instructions

Use this template to document any incident involving the ICU Risk Prediction System. Complete all required sections within 24 hours of incident detection. Full root cause analysis due within 5 business days.

**When to file an incident report:**
- Service downtime >15 minutes
- Model prediction failures or errors
- Data quality issues affecting predictions
- Security breaches or suspected unauthorized access
- Patient safety concerns related to system use
- False alert rates >50% for >1 hour
- Missed critical events (retrospective reports)

---

## Incident Report

### Incident ID
**Format:** ICUAI-YYYY-MM-DD-### (e.g., ICUAI-2026-10-17-001)

**Incident ID:** ICUAI-________________

---

## Section 1: Incident Overview

### 1.1 Severity Level

**Select ONE:**

[ ] **SEV-1: CRITICAL**
- Complete service outage
- Patient safety directly impacted
- Data breach with PHI exposure
- Response: Immediate escalation, all hands on deck

[ ] **SEV-2: HIGH**
- Partial service degradation (>50% functionality lost)
- Multiple false alerts affecting clinical decisions
- Model failure for major outcome (e.g., sepsis prediction down)
- Response: Urgent response within 1 hour, page on-call

[ ] **SEV-3: MODERATE**
- Service degradation (<50% functionality lost)
- Elevated false alert rate (30-50%)
- Single outcome model degraded
- Performance issues (high latency)
- Response: Address within 4 hours, notify team

[ ] **SEV-4: LOW**
- Minor bugs or UI issues
- Isolated false alerts
- Non-critical performance degradation
- Documentation errors
- Response: Address in next sprint, no immediate action

---

### 1.2 Incident Summary

**Brief description (1-2 sentences):**

```
[Summarize what happened, e.g., "API service became unresponsive at 14:35, 
resulting in no risk score updates for 45 minutes. Service restored at 15:20."]
```

---

### 1.3 Impact Assessment

**Clinical Impact:**

[ ] No clinical impact - caught before affecting care  
[ ] Minor - alerts delayed but no patient harm  
[ ] Moderate - delayed interventions, no adverse outcomes  
[ ] Major - missed deterioration, patient harm occurred  
[ ] Unknown - under investigation  

**If patient harm occurred, complete Patient Safety Event Report separately.**

**Number of patients affected:** __________

**Duration of impact:** __________ (HH:MM)

**Clinical workflows disrupted:**

[ ] Risk score unavailable  
[ ] SHAP explanations missing  
[ ] Recommendations not displayed  
[ ] Dashboard inaccessible  
[ ] False/misleading predictions  
[ ] Other: __________

---

### 1.4 Detection

**How was the incident detected?**

[ ] Automated monitoring alert  
[ ] Clinician report  
[ ] On-call engineer noticed during routine check  
[ ] Post-hoc analysis (retrospective)  
[ ] Other: __________

**Detected by:** __________ (name/role)

**Detection time:** __________ (YYYY-MM-DD HH:MM)

---

## Section 2: Timeline

**Use 24-hour format (HH:MM). Add rows as needed.**

| Time | Event | Action Taken | Person |
|------|-------|--------------|--------|
| HH:MM | Incident began (first sign of issue) | | |
| HH:MM | Incident detected | | |
| HH:MM | On-call notified | | |
| HH:MM | Investigation started | | |
| HH:MM | Root cause identified | | |
| HH:MM | Fix applied | | |
| HH:MM | Service restored | | |
| HH:MM | Incident resolved (full functionality) | | |

**Example:**

| Time | Event | Action Taken | Person |
|------|-------|--------------|--------|
| 14:35 | API stopped responding to health checks | Alert triggered in PagerDuty | Automated |
| 14:37 | On-call engineer paged | Acknowledged alert, began investigation | J. Smith |
| 14:45 | OOM (out of memory) error found in logs | Identified root cause: memory leak | J. Smith |
| 14:50 | Decision to restart service | Coordinated with ICU charge nurse | J. Smith + K. Jones |
| 14:55 | Service restarted | `kubectl rollout restart deployment` | J. Smith |
| 15:05 | Health checks passing | Verified /health endpoint | J. Smith |
| 15:20 | All predictions resuming normally | Spot-checked 5 patient risk scores | K. Jones (RN) |

---

## Section 3: Root Cause Analysis

### 3.1 Root Cause

**What was the underlying cause of the incident?**

**Select primary category:**

[ ] **Infrastructure** - Server, network, cloud platform issue  
[ ] **Application** - Software bug, memory leak, crash  
[ ] **Model** - Model file corruption, version mismatch, inference failure  
[ ] **Data** - Missing data, data quality issue, database failure  
[ ] **Configuration** - Incorrect settings, deployment error  
[ ] **Human Error** - Incorrect command, accidental deletion  
[ ] **External Dependency** - EHR API down, database unavailable  
[ ] **Security** - Attack, breach, unauthorized access  
[ ] **Unknown** - Still under investigation  

**Detailed root cause (2-3 sentences):**

```
[Explain the technical root cause, e.g., "Memory leak in SHAP explainability 
module caused gradual memory exhaustion over 8 hours. Container reached 2Gi 
limit and was OOM-killed by Kubernetes. No automatic restart due to 
CrashLoopBackOff after 3 failed attempts."]
```

---

### 3.2 Contributing Factors

**What conditions allowed this incident to occur?**

[ ] Insufficient monitoring/alerting  
[ ] Inadequate testing (unit, integration, load)  
[ ] Configuration drift  
[ ] Lack of resource limits  
[ ] Poor error handling  
[ ] Missing documentation  
[ ] Inadequate training  
[ ] Process not followed  
[ ] Other: __________

**Details:**

```
[Explain contributing factors, e.g., "Memory usage was not monitored. 
No alert configured for high memory consumption. Load testing did not 
include SHAP computation for 24-hour periods."]
```

---

### 3.3 Why This Wasn't Caught Earlier

**5 Whys Analysis (recommended):**

1. **Why did the incident occur?**
   - Answer: _____________________________

2. **Why did that happen?**
   - Answer: _____________________________

3. **Why did that happen?**
   - Answer: _____________________________

4. **Why did that happen?**
   - Answer: _____________________________

5. **Why did that happen?**
   - Answer: _____________________________

**Example:**

1. Why did the service crash? → Memory exhaustion
2. Why did memory exhaust? → Memory leak in SHAP module
3. Why wasn't the leak detected? → No memory monitoring
4. Why was there no monitoring? → Prometheus /metrics endpoint not implemented
5. Why wasn't it implemented? → Deprioritized during initial development

---

## Section 4: Resolution and Recovery

### 4.1 Immediate Actions Taken

**What was done to restore service?**

```
[List actions in order, e.g.:
1. Restarted API service via `kubectl rollout restart deployment/icu-risk-api`
2. Verified health checks passing
3. Spot-checked predictions for 5 patients
4. Notified ICU staff that service was restored
]
```

---

### 4.2 Temporary Workarounds

**Were any temporary fixes applied?**

[ ] Yes  
[ ] No

**If yes, describe:**

```
[e.g., "Disabled SHAP explanations temporarily to prevent memory leak. 
Predictions continue but without explainability panel."]
```

**Workaround removal planned for:** __________ (date)

---

### 4.3 Data Integrity

**Was any data lost or corrupted?**

[ ] No data loss  
[ ] Temporary data unavailable (recovered)  
[ ] Permanent data loss  
[ ] Data corruption detected  
[ ] Unknown - under investigation

**If data affected, describe extent:**

```
[e.g., "Risk scores for 23 patients between 14:35-15:20 were not calculated. 
No historical data lost. All predictions resumed normally after restart."]
```

---

## Section 5: Corrective Actions

### 5.1 Immediate Corrective Actions (Completed)

**Actions taken within 24 hours to prevent recurrence:**

| Action | Owner | Status | Completion Date |
|--------|-------|--------|-----------------|
| Example: Implement memory monitoring | J. Smith | ✅ Complete | 2026-10-18 |
| | | | |
| | | | |

---

### 5.2 Long-Term Corrective Actions (Planned)

**Actions to prevent similar incidents in the future:**

| Action | Owner | Priority | Target Date | Status |
|--------|-------|----------|-------------|--------|
| Example: Fix memory leak in SHAP module | ML Team | HIGH | 2026-10-25 | In Progress |
| Example: Add load test with SHAP | QA Team | MEDIUM | 2026-11-01 | Planned |
| | | | | |
| | | | | |

**Priorities:**
- **CRITICAL:** Must complete before service returns to production
- **HIGH:** Complete within 1 week
- **MEDIUM:** Complete within 1 month
- **LOW:** Complete within 3 months

---

### 5.3 Process Improvements

**What processes or documentation need updating?**

[ ] Update runbook with new troubleshooting steps  
[ ] Add monitoring alerts  
[ ] Improve testing procedures  
[ ] Update training materials  
[ ] Revise deployment checklist  
[ ] Update incident response procedures  
[ ] Other: __________

**Details:**

```
[e.g., "Add section to runbook on diagnosing memory leaks. Create Prometheus 
alert for memory usage >80%. Add memory leak testing to QA checklist."]
```

---

## Section 6: Prevention

### 6.1 Similar Incidents

**Have similar incidents occurred before?**

[ ] Yes - reference previous incident ID: __________  
[ ] No - this is a new failure mode  

**If yes, why did previous corrective actions not prevent this?**

```
[Explain what was different this time or why previous fixes were inadequate]
```

---

### 6.2 Proactive Measures

**What can be done to detect this type of issue earlier?**

**Monitoring:**
- [ ] Add metric: __________
- [ ] Add alert: __________
- [ ] Add dashboard panel: __________

**Testing:**
- [ ] Add unit test: __________
- [ ] Add integration test: __________
- [ ] Add load/stress test: __________

**Process:**
- [ ] Add deployment check: __________
- [ ] Add code review requirement: __________
- [ ] Add documentation: __________

---

## Section 7: Communication

### 7.1 Notifications Sent

**Who was notified during the incident?**

| Stakeholder | Method | Time | Message |
|-------------|--------|------|---------|
| Example: ICU Charge Nurse | Phone | 14:50 | "API down, restarting, expect 15-min delay" |
| | | | |

---

### 7.2 Post-Incident Communication

**Who needs to be informed of the incident and resolution?**

[ ] Clinical leadership  
[ ] ICU staff (all)  
[ ] IT leadership  
[ ] Hospital administration  
[ ] Regulatory/compliance (if patient harm)  
[ ] Patients/families (if harm occurred)  

**Communication sent:** [ ] Yes  [ ] No  [ ] Pending

**Communication date:** __________

---

## Section 8: Lessons Learned

### 8.1 What Went Well

```
[List positive aspects, e.g.:
- Alert triggered within 2 minutes of failure
- On-call responded quickly
- Service restored within 45 minutes
- Good communication with clinical team
]
```

---

### 8.2 What Could Be Improved

```
[List areas for improvement, e.g.:
- Lack of memory monitoring delayed root cause identification
- No load testing with SHAP enabled
- Runbook didn't cover OOM scenarios
- Clinical team wasn't trained on what to do during downtime
]
```

---

### 8.3 Key Takeaways

**Top 3 lessons learned:**

1. __________________________________________________________

2. __________________________________________________________

3. __________________________________________________________

---

## Section 9: Sign-Off

### 9.1 Report Prepared By

**Name:** __________  
**Role:** __________  
**Date:** __________  
**Signature:** __________

---

### 9.2 Reviewed By

**Technical Lead:**
- Name: __________
- Signature: __________
- Date: __________

**Clinical Director:**
- Name: __________
- Signature: __________
- Date: __________

**Quality/Safety Officer (if patient impact):**
- Name: __________
- Signature: __________
- Date: __________

---

### 9.3 Incident Status

[ ] **Open** - Investigation ongoing  
[ ] **Corrective Actions in Progress** - Root cause identified, fixes being implemented  
[ ] **Resolved** - All corrective actions complete, incident closed  

**Final closure date:** __________

---

## Appendix A: Technical Details (Optional)

**Attach relevant logs, screenshots, metrics:**

- [ ] Error logs (paste excerpts or attach file)
- [ ] System metrics (CPU, memory, latency graphs)
- [ ] Screenshots of dashboard/monitoring
- [ ] Configuration files (before/after)
- [ ] Code diffs (if bug fix)

**File attachments:**

1. __________
2. __________
3. __________

---

## Appendix B: Patient Safety Report (If Applicable)

**If patient harm occurred, complete a separate Patient Safety Event Report per hospital policy.**

**Patient Safety Report ID:** __________

**Brief summary of harm:**

```
[e.g., "Patient X developed septic shock. Risk score was LOW (15%) 6 hours 
prior due to missing lactate data. Clinician did not perform additional 
assessment based on low score. Outcome: ICU stay extended by 3 days, 
no permanent harm."]
```

**Root cause in clinical context:**

```
[Explain how system failure contributed to patient outcome]
```

---

## Incident Report Archive

**Storage Location:** Secure shared drive / Incident management system  
**Retention:** 7 years (hospital policy / regulatory requirement)  
**Access:** Restricted to project team, clinical leadership, quality/safety

---

## Review Schedule

**Incident Review Meetings:**
- SEV-1: Within 24 hours (all stakeholders)
- SEV-2: Within 3 business days
- SEV-3: Within 1 week
- SEV-4: Next sprint retrospective

**Quarterly Incident Review:**
- Analyze trends across all incidents
- Identify systemic issues
- Prioritize prevention measures
- Report to hospital Quality Committee

---

**Document Status:** DRAFT  
**Approval Needed:** Clinical Director, Quality & Safety, IT Leadership  
**Next Review:** After first 5 incident reports filed  
**Form Availability:** Shared drive, intranet, incident management system

---

**Document End**
