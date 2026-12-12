"""
Phase 4 - Recommendation Engine
Provides rule-based clinical recommendations with urgency levels and guideline citations.

IMPORTANT: All recommendations include the mandatory disclaimer:
"Decision support only. Requires clinician review."

All recommendations cite source guidelines. No drug doses are provided.
"""
from typing import Dict, List, Any


class RecommendationEngine:
    """
    Generates rule-based clinical recommendations based on risk levels and findings.

    Urgency levels:
    - STAT: Immediate intervention required (within minutes)
    - ASAP: Urgent intervention needed (within 1-2 hours)
    - ROUTINE: Standard monitoring and care protocols
    """

    DISCLAIMER = "Decision support only. Requires clinician review."

    def __init__(self):
        """Initialize recommendation engine."""
        pass

    def generate_recommendations(
        self,
        risks: Dict[str, Dict],
        risk_factors: Dict[str, List[Dict]],
        patient_data: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate clinical recommendations based on risk assessment.

        Args:
            risks: Dict with risk scores and levels for each outcome
            risk_factors: Dict with top risk factors per outcome
            patient_data: Optional patient data for context

        Returns:
            List of recommendation dicts with urgency, action, and guideline citation
        """
        recommendations = []

        # Check each outcome
        for outcome, risk in risks.items():
            score = risk['score']
            level = risk['level']

            if outcome == 'sepsis':
                recommendations.extend(self._sepsis_recommendations(score, level, risk_factors.get(outcome, [])))
            elif outcome == 'respiratory_failure':
                recommendations.extend(self._respiratory_recommendations(score, level, risk_factors.get(outcome, [])))
            elif outcome == 'aki':
                recommendations.extend(self._aki_recommendations(score, level, risk_factors.get(outcome, [])))
            elif outcome == 'cardiac':
                recommendations.extend(self._cardiac_recommendations(score, level, risk_factors.get(outcome, [])))
            elif outcome == 'mortality':
                recommendations.extend(self._mortality_recommendations(score, level, risk_factors.get(outcome, [])))

        # Add disclaimer to all recommendations
        for rec in recommendations:
            rec['disclaimer'] = self.DISCLAIMER

        # Sort by urgency priority
        urgency_order = {'STAT': 0, 'ASAP': 1, 'ROUTINE': 2}
        recommendations.sort(key=lambda x: urgency_order.get(x['urgency'], 3))

        return recommendations

    def _sepsis_recommendations(self, score: int, level: str, risk_factors: List[Dict]) -> List[Dict]:
        """Sepsis-specific recommendations."""
        recs = []

        if level == 'CRITICAL':
            recs.append({
                'outcome': 'sepsis',
                'urgency': 'STAT',
                'action': 'Initiate sepsis protocol immediately. Obtain blood cultures before antibiotics. Consider ICU consultation.',
                'guideline': 'Surviving Sepsis Campaign 2021 Guidelines',
                'rationale': f'Critical sepsis risk (score: {score})'
            })
            recs.append({
                'outcome': 'sepsis',
                'urgency': 'STAT',
                'action': 'Administer broad-spectrum antibiotics within 1 hour per institutional protocol.',
                'guideline': 'Surviving Sepsis Campaign 2021 Guidelines',
                'rationale': 'Early antibiotic administration improves mortality'
            })
            recs.append({
                'outcome': 'sepsis',
                'urgency': 'STAT',
                'action': 'Initiate fluid resuscitation per sepsis protocol. Target MAP ≥ 65 mmHg.',
                'guideline': 'Surviving Sepsis Campaign 2021 Guidelines',
                'rationale': 'Hemodynamic stabilization essential'
            })

        elif level == 'HIGH':
            recs.append({
                'outcome': 'sepsis',
                'urgency': 'ASAP',
                'action': 'Assess for SIRS criteria and organ dysfunction. Obtain lactate level if not recent.',
                'guideline': 'Surviving Sepsis Campaign 2021 Guidelines',
                'rationale': f'High sepsis risk (score: {score})'
            })
            recs.append({
                'outcome': 'sepsis',
                'urgency': 'ASAP',
                'action': 'Order blood cultures if infection suspected. Review antibiotic coverage if on therapy.',
                'guideline': 'Surviving Sepsis Campaign 2021 Guidelines',
                'rationale': 'Early identification enables targeted treatment'
            })

        elif level == 'MODERATE':
            recs.append({
                'outcome': 'sepsis',
                'urgency': 'ROUTINE',
                'action': 'Monitor for signs of infection. Increase vital sign frequency to q2h.',
                'guideline': 'Surviving Sepsis Campaign 2021 Guidelines',
                'rationale': f'Moderate sepsis risk (score: {score})'
            })

        return recs

    def _respiratory_recommendations(self, score: int, level: str, risk_factors: List[Dict]) -> List[Dict]:
        """Respiratory failure recommendations."""
        recs = []

        if level == 'CRITICAL':
            recs.append({
                'outcome': 'respiratory_failure',
                'urgency': 'STAT',
                'action': 'Assess respiratory status immediately. Prepare for possible intubation. Notify respiratory therapy.',
                'guideline': 'ARDS Network Protocol, NIH 2000',
                'rationale': f'Critical respiratory failure risk (score: {score})'
            })
            recs.append({
                'outcome': 'respiratory_failure',
                'urgency': 'STAT',
                'action': 'Obtain arterial blood gas. Optimize oxygenation (target SpO2 ≥ 92%).',
                'guideline': 'ARDS Network Protocol, NIH 2000',
                'rationale': 'Assess gas exchange and acid-base status'
            })

        elif level == 'HIGH':
            recs.append({
                'outcome': 'respiratory_failure',
                'urgency': 'ASAP',
                'action': 'Increase respiratory monitoring. Consider non-invasive ventilation if indicated.',
                'guideline': 'ARDS Network Protocol, NIH 2000',
                'rationale': f'High respiratory failure risk (score: {score})'
            })

        elif level == 'MODERATE':
            recs.append({
                'outcome': 'respiratory_failure',
                'urgency': 'ROUTINE',
                'action': 'Monitor respiratory rate and SpO2 closely. Ensure adequate oxygen delivery.',
                'guideline': 'ARDS Network Protocol, NIH 2000',
                'rationale': f'Moderate respiratory risk (score: {score})'
            })

        return recs

    def _aki_recommendations(self, score: int, level: str, risk_factors: List[Dict]) -> List[Dict]:
        """AKI recommendations."""
        recs = []

        if level == 'CRITICAL':
            recs.append({
                'outcome': 'aki',
                'urgency': 'STAT',
                'action': 'Urgent nephrology consultation. Assess for renal replacement therapy indications.',
                'guideline': 'KDIGO AKI Guidelines 2012',
                'rationale': f'Critical AKI risk (score: {score})'
            })
            recs.append({
                'outcome': 'aki',
                'urgency': 'STAT',
                'action': 'Review and adjust nephrotoxic medications. Ensure adequate renal perfusion.',
                'guideline': 'KDIGO AKI Guidelines 2012',
                'rationale': 'Prevent further renal injury'
            })

        elif level == 'HIGH':
            recs.append({
                'outcome': 'aki',
                'urgency': 'ASAP',
                'action': 'Monitor renal function closely (BUN/Cr, urine output). Adjust medication dosing for renal function.',
                'guideline': 'KDIGO AKI Guidelines 2012',
                'rationale': f'High AKI risk (score: {score})'
            })

        elif level == 'MODERATE':
            recs.append({
                'outcome': 'aki',
                'urgency': 'ROUTINE',
                'action': 'Ensure adequate hydration. Avoid nephrotoxic agents if possible. Monitor urine output.',
                'guideline': 'KDIGO AKI Guidelines 2012',
                'rationale': f'Moderate AKI risk (score: {score})'
            })

        return recs

    def _cardiac_recommendations(self, score: int, level: str, risk_factors: List[Dict]) -> List[Dict]:
        """Cardiac event recommendations."""
        recs = []

        if level == 'CRITICAL':
            recs.append({
                'outcome': 'cardiac',
                'urgency': 'STAT',
                'action': 'Urgent cardiology consultation. Obtain 12-lead ECG and cardiac biomarkers.',
                'guideline': 'AHA/ACC Guidelines for Acute Coronary Syndromes 2021',
                'rationale': f'Critical cardiac risk (score: {score})'
            })

        elif level == 'HIGH':
            recs.append({
                'outcome': 'cardiac',
                'urgency': 'ASAP',
                'action': 'Increase cardiac monitoring. Assess for chest pain, dyspnea, or hemodynamic instability.',
                'guideline': 'AHA/ACC Guidelines for Acute Coronary Syndromes 2021',
                'rationale': f'High cardiac risk (score: {score})'
            })

        elif level == 'MODERATE':
            recs.append({
                'outcome': 'cardiac',
                'urgency': 'ROUTINE',
                'action': 'Continue cardiac monitoring. Optimize hemodynamic parameters.',
                'guideline': 'AHA/ACC Guidelines for Acute Coronary Syndromes 2021',
                'rationale': f'Moderate cardiac risk (score: {score})'
            })

        return recs

    def _mortality_recommendations(self, score: int, level: str, risk_factors: List[Dict]) -> List[Dict]:
        """General mortality risk recommendations."""
        recs = []

        if level == 'CRITICAL':
            recs.append({
                'outcome': 'mortality',
                'urgency': 'STAT',
                'action': 'Urgent clinical assessment. Consider goals of care discussion. Intensify monitoring.',
                'guideline': 'Society of Critical Care Medicine Guidelines',
                'rationale': f'Critical overall mortality risk (score: {score})'
            })

        elif level == 'HIGH':
            recs.append({
                'outcome': 'mortality',
                'urgency': 'ASAP',
                'action': 'Comprehensive clinical review. Address modifiable risk factors. Consider ICU level of care.',
                'guideline': 'Society of Critical Care Medicine Guidelines',
                'rationale': f'High mortality risk (score: {score})'
            })

        return recs


if __name__ == '__main__':
    # Test recommendation engine
    print("Testing RecommendationEngine...")

    engine = RecommendationEngine()

    # Test case: High sepsis risk
    risks = {
        'sepsis': {'score': 75, 'level': 'HIGH', 'probability': 0.75},
        'respiratory_failure': {'score': 35, 'level': 'LOW', 'probability': 0.35},
        'aki': {'score': 45, 'level': 'MODERATE', 'probability': 0.45},
        'cardiac': {'score': 20, 'level': 'LOW', 'probability': 0.20},
        'mortality': {'score': 55, 'level': 'MODERATE', 'probability': 0.55}
    }

    risk_factors = {
        'sepsis': [
            {'feature': 'lactate', 'value': 3.5},
            {'feature': 'temperature', 'value': 39.2}
        ]
    }

    recommendations = engine.generate_recommendations(risks, risk_factors)

    print(f"\nGenerated {len(recommendations)} recommendations:")
    print("="*80)

    for i, rec in enumerate(recommendations, 1):
        print(f"\n{i}. [{rec['urgency']}] {rec['outcome'].upper()}")
        print(f"   Action: {rec['action']}")
        print(f"   Guideline: {rec['guideline']}")
        print(f"   Rationale: {rec['rationale']}")
        print(f"   {rec['disclaimer']}")

    print("\n" + "="*80)
    print("RecommendationEngine tests completed!")
