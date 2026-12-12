# **DRAFT** - ICU Risk Prediction System: Clinical Training Outline

**Document Status:** DRAFT  
**Version:** 0.1  
**Date:** 2026-10-17  
**Duration:** 60 minutes  
**Target Audience:** ICU Clinicians, Nurses, and Care Coordinators

---

## Training Objectives

By the end of this session, participants will be able to:
1. Interpret the overall risk score and individual outcome probabilities
2. Understand the SHAP explainability panel and key risk factors
3. Recognize the system's limitations and when clinical judgment overrides predictions
4. Apply recommendations appropriately within their clinical workflow
5. Report false alerts and missed events for continuous improvement

---

## Session Outline

### Module 1: Introduction and System Overview (10 minutes)

#### What is the ICU Risk Prediction System?
- **Purpose:** Early warning system for ICU patient deterioration
- **Prediction window:** 12-24 hours ahead
- **Outcomes predicted:**
  - Sepsis
  - Respiratory failure
  - Acute kidney injury (AKI)
  - Cardiac events
  - Mortality

#### How It Works (High-Level)
- Analyzes 24 hours of patient data
- 77 clinical features (vital signs, labs, medications, interventions)
- Machine learning models trained on historical ICU data
- Updates every hour with new measurements
- **NOT** a diagnostic tool - it's a risk assessment aid

#### What the System Does NOT Do
- ❌ Does not replace clinical judgment
- ❌ Does not provide diagnoses
- ❌ Does not prescribe treatments
- ❌ Does not account for patient goals of care or family wishes
- ❌ Does not know recent clinical context (e.g., code blue 10 minutes ago)

---

### Module 2: Reading the Risk Dashboard (15 minutes)

#### Overall Risk Score (0-100)
- **CRITICAL (80-100):** Red - Immediate attention required
- **HIGH (60-79):** Orange - Close monitoring, prepare interventions
- **MODERATE (40-59):** Yellow - Increased vigilance
- **LOW (0-39):** Green - Standard monitoring

**Example:**
```
Patient: ICU-Bed-5
Overall Risk Score: 75 (HIGH)
Trend: ↑ Rising (was 62 two hours ago)
```

**Clinical Action:**
- Review patient now
- Check for missed labs or changes in status
- Consider earlier rounds or bedside evaluation

#### Individual Outcome Probabilities

Each outcome shows a probability (0-100%):

| Outcome | Probability | Interpretation |
|---------|-------------|----------------|
| Sepsis | 82% | **High risk** - Consider blood cultures, antibiotics |
| Respiratory Failure | 45% | Moderate risk - Monitor O2 sat, RR closely |
| Acute Kidney Injury | 30% | Low-moderate - Watch urine output, creatinine |
| Cardiac Event | 20% | Low risk - Routine monitoring |
| Mortality | 55% | **High risk** - Family discussion, goals of care |

**Key Points:**
- Probabilities are independent (patient can have multiple risks)
- Focus on HIGH probabilities (>60%) for immediate action
- Moderate probabilities (40-60%) warrant increased monitoring
- Low probabilities (<40%) do not mean zero risk

#### Trend Indicators
- **↑ Rising:** Risk increasing - patient deteriorating
- **→ Stable:** Risk steady - no significant change
- **↓ Falling:** Risk decreasing - patient improving

**Clinical Significance:**
- Rising trend with HIGH score = urgent evaluation
- Stable HIGH score = ongoing high-risk state
- Falling trend = interventions may be working (but continue monitoring)

---

### Module 3: SHAP Explainability Panel (15 minutes)

#### What is SHAP?
- **SHAP:** SHapley Additive exPlanations
- Shows which features are driving the risk prediction
- Helps you understand *why* the model flagged this patient

#### Reading the SHAP Panel

**Example SHAP Output:**

| Feature | Value | Direction | SHAP Impact |
|---------|-------|-----------|-------------|
| Lactate (most recent) | 3.5 mmol/L | ↑ Increases risk | +0.15 |
| Temperature | 39.2°C | ↑ Increases risk | +0.12 |
| Heart Rate (trend) | 125 bpm, rising | ↑ Increases risk | +0.10 |
| WBC Count | 16.5 K/μL | ↑ Increases risk | +0.08 |
| Creatinine (trend) | 2.1 mg/dL, rising | ↑ Increases risk | +0.07 |
| Blood Pressure | 85/50 mmHg | ↑ Increases risk | +0.06 |
| Mean Arterial Pressure | Low | ↑ Increases risk | +0.05 |

**How to Interpret:**
1. **Top features** (highest SHAP values) are most important
2. **Direction:** ↑ = increases risk, ↓ = decreases risk
3. **Value:** The actual patient measurement
4. **Impact:** How much this feature contributes to overall score

**Clinical Translation:**
- **Top 3 features** usually tell the story
- In this example: Elevated lactate + fever + tachycardia = sepsis concern
- Cross-check with your clinical assessment
- If top features don't make clinical sense, investigate (data error? recent intervention not yet reflected?)

#### When SHAP Doesn't Match Your Assessment

**Scenario:** Model shows high sepsis risk due to "elevated WBC," but you just gave a dose of steroids.

**Action:**
- Trust your clinical judgment
- Document the context in the chart
- The model will recalibrate with next update (1 hour)
- Report this as a "false alert" in the feedback survey

**Remember:** SHAP shows what the model "saw" in the data, not real-time context.

---

### Module 4: Clinical Recommendations (10 minutes)

#### How Recommendations Are Generated
- Based on risk level and specific outcome probabilities
- Follows evidence-based protocols (e.g., Surviving Sepsis Campaign)
- Categorized by urgency: STAT, ASAP, ROUTINE

#### Example Recommendations for HIGH Sepsis Risk (82%)

| Urgency | Recommendation | Rationale |
|---------|----------------|-----------|
| **STAT** | Obtain blood cultures (2 sets) and start broad-spectrum antibiotics | Sepsis protocol: antibiotics within 1 hour |
| **STAT** | Place arterial line for continuous BP monitoring | Hemodynamic instability indicated |
| **ASAP** | Order STAT lactate and complete metabolic panel | Trending lactate to assess response |
| **ASAP** | Increase IV fluid rate, consider vasopressors | Hypotension + elevated lactate |
| **ROUTINE** | Review recent microbiology results | Tailor antibiotics if cultures positive |

#### Clinical Review Required
- **Always** review recommendations before acting
- **Consider:**
  - Is this appropriate for this patient's goals of care?
  - Has this already been done?
  - Are there contraindications? (e.g., allergy, bleeding risk)
  - Does this fit the clinical picture?

#### When to Override Recommendations
- Patient is DNR/comfort measures only
- Intervention already performed (model may not "see" it yet)
- Clinical assessment contradicts prediction
- Patient-specific contraindications

**Document your reasoning** when you override high-priority recommendations.

---

### Module 5: System Limitations and Safe Use (10 minutes)

#### Known Limitations

1. **Data Lag**
   - Model updates every hour
   - Recent interventions may not be reflected yet
   - Example: Antibiotics given 10 minutes ago won't affect current score

2. **Training Data Bias**
   - Trained on historical ICU data from similar patient populations
   - May perform differently on:
     - Pediatric patients (if trained on adults)
     - Rare conditions not in training data
     - Post-surgical patients (if training data was medical ICU)

3. **Missing Context**
   - Model doesn't know:
     - Recent code blue or rapid response
     - Active palliative care discussions
     - Elective procedures planned
     - Family wishes or advance directives

4. **No Causal Understanding**
   - Model detects patterns, not causes
   - Example: "Dexamethasone given" might correlate with higher risk (because it's given to sicker patients), not because steroids cause harm

5. **False Positives and False Negatives**
   - **Sensitivity:** ~85% (catches most true events)
   - **Specificity:** ~80% (some false alarms)
   - **PPV:** ~60-70% (of HIGH alerts, 60-70% have actual event)
   - Translation: Not every alert is real, not every event is caught

#### Safe Use Guidelines

**DO:**
- ✅ Use as an early warning tool to prioritize rounds
- ✅ Cross-check predictions with clinical assessment
- ✅ Investigate HIGH/CRITICAL alerts promptly
- ✅ Document your clinical reasoning
- ✅ Report false alerts and missed events

**DON'T:**
- ❌ Rely solely on the score without examining the patient
- ❌ Delay urgent care because score is LOW
- ❌ Override clinical judgment for a prediction
- ❌ Use for triage decisions (e.g., ICU admission/discharge)
- ❌ Assume the model is always right

#### Reporting Issues
- **False Alert:** Score was HIGH, but patient did not deteriorate
- **Missed Event:** Score was LOW, but patient had adverse outcome
- **Data Error:** SHAP shows wrong values (e.g., "HR 200" but chart shows 80)
- **Technical Issue:** Dashboard not updating, system down

**How to Report:** Complete the feedback survey (link in dashboard) or email icu-ai-support@hospital.org

---

## Knowledge Check Quiz

### Question 1
**A patient has an overall risk score of 78 (HIGH) with sepsis probability of 85%. The top SHAP feature is "elevated lactate (3.8 mmol/L)." What is your first action?**

A) Wait for next update in 1 hour to confirm  
B) Document the alert and continue with routine care  
C) Review patient now, consider sepsis protocol (cultures, antibiotics)  
D) Decrease IV fluids to avoid volume overload  

**Answer:** C - HIGH score + sepsis risk warrants immediate evaluation and consideration of sepsis protocol.

---

### Question 2
**The SHAP panel shows "WBC 18 K/μL" as a top risk factor for sepsis, but you just reviewed the CBC and WBC is actually 10 K/μL. What should you do?**

A) Trust the SHAP value, the lab must be wrong  
B) Report this as a data error and use your clinical judgment  
C) Ignore the alert entirely  
D) Order a repeat CBC to confirm  

**Answer:** B - Data errors happen. Report it, trust your assessment, and the system will recalibrate with correct data.

---

### Question 3
**A patient has a LOW overall score (25) but is clinically deteriorating with worsening respiratory distress. What should you do?**

A) Wait for the score to rise before acting  
B) Trust the LOW score and continue routine monitoring  
C) Act immediately based on clinical assessment - the model may not have captured the change yet  
D) Call the model support team first  

**Answer:** C - **Clinical judgment always overrides the model.** Act on what you see.

---

### Question 4
**The system recommends "STAT: Place arterial line" for a patient with HIGH risk, but the patient is DNR/comfort measures only. What should you do?**

A) Follow the recommendation because it's STAT urgency  
B) Override the recommendation, document the patient's goals of care  
C) Escalate to the attending immediately  
D) Disable the alert system for this patient  

**Answer:** B - Recommendations must be reviewed in the context of patient goals. Document your reasoning.

---

### Question 5
**The dashboard shows a patient's risk rising from 55 to 72 over 2 hours. What does this trend indicate?**

A) The model is malfunctioning  
B) Patient is likely improving  
C) Patient is deteriorating, warrants evaluation  
D) No action needed, still below CRITICAL threshold  

**Answer:** C - Rising trend + HIGH score indicates deterioration. Evaluate promptly even if not CRITICAL yet.

---

### Question 6
**A HIGH sepsis alert was triggered, but the patient was already on broad-spectrum antibiotics for 6 hours. Why might the alert still be active?**

A) The model is wrong and should be ignored  
B) Data lag - the model hasn't "seen" the intervention yet, or patient hasn't responded  
C) Antibiotics don't affect sepsis risk  
D) The alert should have automatically cleared  

**Answer:** B - Model updates hourly and may lag behind interventions. Also, patient may not be responding yet.

---

### Question 7
**What does a SHAP impact value of +0.15 for "lactate 4.2 mmol/L" mean?**

A) Lactate increases risk by 15%  
B) This feature contributes significantly to the high risk score  
C) Normal lactate should be 0.15 mmol/L  
D) The model's confidence is 15%  

**Answer:** B - SHAP values show feature importance. Higher values = greater contribution to the prediction.

---

### Question 8
**True or False: The ICU Risk Prediction System can be used to decide which patients should be admitted to the ICU.**

**Answer:** **FALSE** - The system is for monitoring patients already in the ICU, not for triage or admission decisions.

---

### Question 9
**You notice the dashboard hasn't updated in 3 hours. What should you do?**

A) Assume patients are stable since there are no new alerts  
B) Report the technical issue and revert to standard monitoring  
C) Manually calculate risk scores from the chart  
D) Wait for it to fix itself  

**Answer:** B - System downtime should be reported, and you must revert to standard ICU monitoring practices.

---

### Question 10
**A patient with a MODERATE risk score (48) for AKI has a SHAP panel showing "creatinine 1.8 mg/dL, rising trend." What is the appropriate action?**

A) Initiate dialysis immediately  
B) Increase monitoring frequency, trend creatinine, check urine output  
C) Ignore it because MODERATE is not HIGH  
D) Discharge from ICU since risk is not CRITICAL  

**Answer:** B - MODERATE risk + rising trend warrants increased monitoring and attention, not aggressive intervention or dismissal.

---

## Post-Training Resources

**Quick Reference Guide:**  
See: `docs/quick_reference_guide.pdf` (1-page laminated card for ICU workstations)

**Video Tutorial:**  
Internal portal: `training.hospital.org/icu-risk-system` (15-minute walkthrough)

**Support Contacts:**
- **Technical Issues:** icu-ai-support@hospital.org or ext. 5-HELP
- **Clinical Questions:** Dr. [Medical Director], ext. 5-1234
- **Feedback/False Alerts:** Use in-dashboard feedback survey or email above

**Refresher Training:**  
Monthly 15-minute sessions, schedule TBD

---

## Trainer Notes

**Materials Needed:**
- PowerPoint slides with dashboard screenshots
- Laminated quick reference cards (1 per participant)
- Laptops with access to training/demo dashboard
- Printed quiz sheets
- Feedback forms

**Hands-On Exercise (if time permits):**
- Provide 3 sample patient scenarios
- Participants interpret risk scores, SHAP panels, and recommendations
- Discuss as a group

**Key Messages to Emphasize:**
1. This is a **decision support tool**, not a replacement for clinical judgment
2. **Always** examine the patient, especially with HIGH/CRITICAL alerts
3. **Report** false alerts and missed events - this improves the system
4. **Document** your reasoning when overriding recommendations
5. **Clinical judgment overrides** the model every time

---

**Document Status:** DRAFT  
**Approval Needed:** Medical Director, Nursing Education, IT Training  
**Next Review:** Before pilot launch

---

**Document End**
