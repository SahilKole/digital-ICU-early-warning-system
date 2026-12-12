"""
Phase 4 - Risk Scorer
Converts probabilities to 0-100 risk scores with defined severity levels.

THRESHOLDS (project-specific choices):
- CRITICAL: >= 80
- HIGH: >= 60
- MODERATE: >= 40
- LOW: < 40

These thresholds were chosen for this implementation to provide clinically
meaningful stratification. In a production deployment, these should be
calibrated based on local clinical workflows, alert fatigue considerations,
and validated against clinical outcomes.
"""
from typing import Dict, Tuple


class RiskScorer:
    """Converts outcome probabilities to risk scores and severity levels."""

    # Project-specific risk thresholds
    THRESHOLDS = {
        'CRITICAL': 80,
        'HIGH': 60,
        'MODERATE': 40,
        'LOW': 0
    }

    def __init__(self):
        """Initialize risk scorer with project-defined thresholds."""
        pass

    def probability_to_score(self, probability: float) -> int:
        """
        Convert probability [0, 1] to risk score [0, 100].

        Args:
            probability: Probability value between 0 and 1

        Returns:
            Risk score between 0 and 100
        """
        return int(probability * 100)

    def score_to_level(self, score: int) -> str:
        """
        Convert risk score to severity level.

        Args:
            score: Risk score between 0 and 100

        Returns:
            Risk level: 'CRITICAL', 'HIGH', 'MODERATE', or 'LOW'
        """
        if score >= self.THRESHOLDS['CRITICAL']:
            return 'CRITICAL'
        elif score >= self.THRESHOLDS['HIGH']:
            return 'HIGH'
        elif score >= self.THRESHOLDS['MODERATE']:
            return 'MODERATE'
        else:
            return 'LOW'

    def compute_risk(self, probability: float) -> Tuple[int, str]:
        """
        Compute risk score and level from probability.

        Args:
            probability: Probability value between 0 and 1

        Returns:
            Tuple of (score, level)
        """
        score = self.probability_to_score(probability)
        level = self.score_to_level(score)
        return score, level

    def compute_all_risks(self, probabilities: Dict[str, float]) -> Dict[str, Dict]:
        """
        Compute risk scores and levels for all outcomes.

        Args:
            probabilities: Dict mapping outcome names to probabilities

        Returns:
            Dict with risk scores and levels for each outcome
        """
        risks = {}
        for outcome, prob in probabilities.items():
            score, level = self.compute_risk(prob)
            risks[outcome] = {
                'probability': prob,
                'score': score,
                'level': level
            }
        return risks

    def compute_overall_risk(self, probabilities: Dict[str, float]) -> Tuple[int, str]:
        """
        Compute overall risk level based on highest individual risk.

        Args:
            probabilities: Dict mapping outcome names to probabilities

        Returns:
            Tuple of (max_score, overall_level)
        """
        if not probabilities:
            return 0, 'LOW'

        max_prob = max(probabilities.values())
        return self.compute_risk(max_prob)

    @staticmethod
    def get_threshold_documentation() -> str:
        """
        Return documentation of threshold choices.

        Returns:
            String documenting threshold rationale
        """
        return """
Risk Score Thresholds (Project-Specific):

CRITICAL (>= 80): Immediate clinical intervention required
- Represents very high likelihood of adverse outcome
- Triggers urgent alerts and stat interventions

HIGH (>= 60): Prompt clinical assessment needed
- Significant risk requiring timely intervention
- Triggers priority notifications to clinical team

MODERATE (>= 40): Increased monitoring recommended
- Elevated risk warranting closer observation
- May trigger routine clinical review

LOW (< 40): Standard care appropriate
- Baseline risk level
- Continue routine monitoring protocols

Note: These thresholds are implementation choices for this system.
In clinical deployment, thresholds should be validated against local
outcomes data and adjusted based on:
- Alert fatigue considerations
- Available clinical resources
- Patient population characteristics
- Local clinical workflows
"""


if __name__ == '__main__':
    # Test risk scorer
    print("Testing RiskScorer...")
    print(RiskScorer.get_threshold_documentation())

    scorer = RiskScorer()

    # Test cases
    test_probs = [0.05, 0.35, 0.55, 0.75, 0.95]

    print("\nTest Cases:")
    print(f"{'Probability':<12} {'Score':<6} {'Level':<10}")
    print("-" * 30)
    for prob in test_probs:
        score, level = scorer.compute_risk(prob)
        print(f"{prob:<12.2f} {score:<6} {level:<10}")

    # Test with outcome dict
    print("\nOutcome Risk Assessment:")
    outcomes = {
        'sepsis': 0.15,
        'respiratory_failure': 0.08,
        'aki': 0.22,
        'cardiac': 0.05,
        'mortality': 0.12
    }

    risks = scorer.compute_all_risks(outcomes)
    for outcome, risk in risks.items():
        print(f"{outcome:20s}: {risk['score']:3d} ({risk['level']})")

    overall_score, overall_level = scorer.compute_overall_risk(outcomes)
    print(f"\nOverall Risk: {overall_score} ({overall_level})")

    print("\nRiskScorer tests completed!")
