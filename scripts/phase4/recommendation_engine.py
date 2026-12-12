import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

class RecommendationEngine:
    def __init__(self, config: dict = None):
        self.config = config or {}

    def get_recommendations(self, outcome: str, risk_level: str, top_features: list, patient_values: dict) -> dict:
        """
        Generate evidence-based clinical recommendations based on predicted outcome and risk level.
        """
        interventions = []
        monitoring = []
        escalation = ""
        
        # Determine escalation based on risk level
        if risk_level == 'CRITICAL':
            escalation = 'Immediate attending notification required. Consider rapid response team activation.'
        elif risk_level == 'HIGH':
            escalation = 'Notify attending physician within 30 minutes. Increase monitoring frequency.'
        elif risk_level == 'MODERATE':
            escalation = 'Continue current monitoring. Re-evaluate in 2 hours.'
        else:
            escalation = 'Continue routine monitoring per unit protocol.'

        # Extract values for rules
        lactate = patient_values.get('lactate', 0)
        wbc = patient_values.get('wbc', 0)
        temp = patient_values.get('temperature', 37)
        hr = patient_values.get('heart_rate', 80)
        rr = patient_values.get('respiratory_rate', 16)
        sbp = patient_values.get('systolic_bp', 120)
        map_val = patient_values.get('mean_arterial_pressure', 85)
        spo2 = patient_values.get('spo2', 98)
        fio2 = patient_values.get('fio2', 21)
        ph = patient_values.get('ph', 7.4)
        creatinine = patient_values.get('creatinine', 1.0)
        bun = patient_values.get('bun', 20)
        potassium = patient_values.get('potassium', 4.0)
        urine_output = patient_values.get('urine_output', 1.0)

        if outcome == 'sepsis':
            if lactate > 2.0:
                interventions.append({'action': 'Obtain blood cultures', 'urgency': 'STAT', 'rationale': 'Elevated lactate indicating hypoperfusion'})
                interventions.append({'action': 'Start broad-spectrum antibiotics within 1 hour', 'urgency': 'STAT', 'rationale': 'Sepsis protocol'})
            if wbc > 12 or wbc < 4:
                interventions.append({'action': 'CBC with differential', 'urgency': 'URGENT', 'rationale': 'Abnormal WBC count'})
                interventions.append({'action': 'Consider infectious workup', 'urgency': 'URGENT', 'rationale': 'Identify source of infection'})
            if temp > 38.3 or temp < 36:
                interventions.append({'action': 'Blood cultures x2', 'urgency': 'STAT', 'rationale': 'Fever or hypothermia'})
            if hr > 90 and rr > 20:
                interventions.append({'action': 'Assess for SIRS criteria', 'urgency': 'URGENT', 'rationale': 'Tachycardia and tachypnea'})
                interventions.append({'action': 'Fluid resuscitation', 'urgency': 'URGENT', 'rationale': 'Potential hypovolemia'})
            if sbp < 90 or map_val < 65:
                interventions.append({'action': '30mL/kg crystalloid bolus', 'urgency': 'STAT', 'rationale': 'Hypotension'})
                interventions.append({'action': 'Consider vasopressors', 'urgency': 'STAT', 'rationale': 'Refractory hypotension'})
            monitoring.extend(['Lactate q2h', 'Urine output q1h', 'Repeat cultures if no improvement in 48h', 'Monitor temperature q30min'])

        elif outcome == 'respiratory_failure':
            if spo2 < 92:
                interventions.append({'action': 'Increase supplemental O2', 'urgency': 'STAT', 'rationale': 'Hypoxemia'})
                interventions.append({'action': 'Consider high-flow nasal cannula', 'urgency': 'URGENT', 'rationale': 'Improve oxygenation'})
            if rr > 25:
                interventions.append({'action': 'ABG analysis', 'urgency': 'STAT', 'rationale': 'Tachypnea'})
                interventions.append({'action': 'Chest X-ray', 'urgency': 'URGENT', 'rationale': 'Evaluate lung pathology'})
            if fio2 > 60:
                interventions.append({'action': 'Consider intubation', 'urgency': 'STAT', 'rationale': 'High oxygen requirement'})
                interventions.append({'action': 'Pulmonology consult', 'urgency': 'URGENT', 'rationale': 'Expert management needed'})
            if ph < 7.35:
                interventions.append({'action': 'Assess ventilation', 'urgency': 'STAT', 'rationale': 'Acidemia'})
                interventions.append({'action': 'Consider BiPAP/CPAP', 'urgency': 'URGENT', 'rationale': 'Ventilatory support'})
            monitoring.extend(['SpO2 continuous', 'ABG q4h', 'Chest X-ray q12h'])

        elif outcome == 'aki':
            if creatinine > 1.5:  # Simplified baseline check
                interventions.append({'action': 'Renal panel stat', 'urgency': 'STAT', 'rationale': 'Elevated creatinine'})
                interventions.append({'action': 'Urine electrolytes', 'urgency': 'URGENT', 'rationale': 'Determine etiology of AKI'})
            if bun > 40:
                interventions.append({'action': 'Fluid status assessment', 'urgency': 'URGENT', 'rationale': 'Evaluate for prerenal azotemia'})
                interventions.append({'action': 'Consider nephrology consult', 'urgency': 'ROUTINE', 'rationale': 'Specialist evaluation'})
            if potassium > 5.5:
                interventions.append({'action': 'ECG stat', 'urgency': 'STAT', 'rationale': 'Hyperkalemia risk for arrhythmias'})
                interventions.append({'action': 'Calcium gluconate', 'urgency': 'STAT', 'rationale': 'Cardioprotection'})
                interventions.append({'action': 'Kayexalate', 'urgency': 'URGENT', 'rationale': 'Potassium lowering'})
            if urine_output < 0.5:
                interventions.append({'action': 'Fluid challenge', 'urgency': 'URGENT', 'rationale': 'Oliguria'})
                interventions.append({'action': 'Bladder scan', 'urgency': 'URGENT', 'rationale': 'Rule out obstruction'})
            monitoring.extend(['BMP q6h', 'Strict I&O', 'Daily weight'])

        elif outcome == 'cardiac':
            if hr > 120 or hr < 50:
                interventions.append({'action': '12-lead ECG stat', 'urgency': 'STAT', 'rationale': 'Abnormal heart rate'})
            if sbp < 90:
                interventions.append({'action': 'Fluid bolus', 'urgency': 'STAT', 'rationale': 'Hypotension'})
                interventions.append({'action': 'Consider vasopressors', 'urgency': 'STAT', 'rationale': 'Maintain perfusion'})
                interventions.append({'action': 'Cardiology consult', 'urgency': 'URGENT', 'rationale': 'Specialist management'})
            if map_val < 65:
                interventions.append({'action': 'Assess volume status', 'urgency': 'URGENT', 'rationale': 'Inadequate perfusion pressure'})
                interventions.append({'action': 'Start vasopressors', 'urgency': 'STAT', 'rationale': 'Support MAP'})
            monitoring.extend(['Troponin q6h', 'Continuous telemetry', 'Echo if new findings'])

        elif outcome == 'mortality':
            # Simplified high risk check
            if risk_level in ['CRITICAL', 'HIGH']:
                interventions.append({'action': 'ICU attending review', 'urgency': 'STAT', 'rationale': 'High risk of mortality'})
                interventions.append({'action': 'Goals of care discussion', 'urgency': 'URGENT', 'rationale': 'Establish care alignment'})
            if lactate > 4:
                interventions.append({'action': 'Aggressive resuscitation', 'urgency': 'STAT', 'rationale': 'Severe hypoperfusion'})
                interventions.append({'action': 'Consider ICU team huddle', 'urgency': 'URGENT', 'rationale': 'Multidisciplinary planning'})
            monitoring.extend(['Hourly vital signs', 'Nursing 1:1 if critical'])

        # Deduplicate monitoring
        monitoring = list(set(monitoring))

        return {
            'outcome': outcome,
            'risk_level': risk_level,
            'interventions': interventions,
            'monitoring': monitoring,
            'escalation': escalation
        }
