"""
Phase 4 - Report Generator
Generates JSON and HTML reports for risk predictions.
"""
import json
from typing import Dict, Any
from datetime import datetime
from pathlib import Path


class ReportGenerator:
    """Generates formatted reports in JSON and HTML."""

    def __init__(self):
        """Initialize report generator."""
        pass

    def generate_json_report(
        self,
        patient_id: str,
        predictions: Dict[str, float],
        risks: Dict[str, Dict],
        risk_factors: Dict[str, Any],
        recommendations: list,
        processing_time_ms: float,
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Generate JSON report.

        Args:
            patient_id: Patient identifier
            predictions: Outcome probabilities
            risks: Risk scores and levels
            risk_factors: Top risk factors per outcome
            recommendations: Clinical recommendations
            processing_time_ms: Processing time
            metadata: Optional metadata

        Returns:
            Dict ready for JSON serialization
        """
        report = {
            'patient_id': patient_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'predictions': predictions,
            'risks': risks,
            'overall_risk': self._compute_overall_risk(risks),
            'risk_factors': risk_factors,
            'recommendations': recommendations,
            'processing_time_ms': processing_time_ms,
            'metadata': metadata or {},
            'version': '1.0',
            'model': 'Phase 3 Ensemble (Simple Average)'
        }

        return report

    def generate_html_report(
        self,
        patient_id: str,
        predictions: Dict[str, float],
        risks: Dict[str, Dict],
        risk_factors: Dict[str, Any],
        recommendations: list,
        processing_time_ms: float
    ) -> str:
        """
        Generate HTML report.

        Args:
            patient_id: Patient identifier
            predictions: Outcome probabilities
            risks: Risk scores and levels
            risk_factors: Top risk factors
            recommendations: Clinical recommendations
            processing_time_ms: Processing time

        Returns:
            HTML string
        """
        overall_score, overall_level = self._compute_overall_risk(risks)
        level_color = self._get_level_color(overall_level)

        # Build HTML
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ICU Risk Prediction Report - Patient {patient_id}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1000px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #007bff;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #555;
            margin-top: 30px;
            border-bottom: 2px solid #ddd;
            padding-bottom: 8px;
        }}
        .header-info {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 20px;
            padding: 15px;
            background-color: #f8f9fa;
            border-radius: 5px;
        }}
        .overall-risk {{
            text-align: center;
            padding: 20px;
            margin: 20px 0;
            border-radius: 8px;
            background-color: {level_color};
            color: white;
            font-size: 24px;
            font-weight: bold;
        }}
        .risk-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .risk-card {{
            padding: 15px;
            border-radius: 5px;
            border-left: 4px solid;
        }}
        .risk-card h3 {{
            margin: 0 0 10px 0;
            font-size: 16px;
            text-transform: capitalize;
        }}
        .risk-card .score {{
            font-size: 32px;
            font-weight: bold;
            margin: 5px 0;
        }}
        .risk-card .level {{
            font-size: 14px;
            font-weight: bold;
        }}
        .CRITICAL {{ border-left-color: #dc3545; background-color: #f8d7da; }}
        .HIGH {{ border-left-color: #fd7e14; background-color: #fff3cd; }}
        .MODERATE {{ border-left-color: #ffc107; background-color: #fff3cd; }}
        .LOW {{ border-left-color: #28a745; background-color: #d4edda; }}
        .recommendation {{
            margin: 15px 0;
            padding: 15px;
            border-left: 4px solid;
            border-radius: 5px;
        }}
        .recommendation.STAT {{ border-left-color: #dc3545; background-color: #f8d7da; }}
        .recommendation.ASAP {{ border-left-color: #fd7e14; background-color: #fff3cd; }}
        .recommendation.ROUTINE {{ border-left-color: #28a745; background-color: #d4edda; }}
        .recommendation h4 {{
            margin: 0 0 10px 0;
            color: #333;
        }}
        .recommendation .urgency {{
            display: inline-block;
            padding: 4px 8px;
            border-radius: 3px;
            font-weight: bold;
            font-size: 12px;
            margin-right: 10px;
        }}
        .urgency.STAT {{ background-color: #dc3545; color: white; }}
        .urgency.ASAP {{ background-color: #fd7e14; color: white; }}
        .urgency.ROUTINE {{ background-color: #28a745; color: white; }}
        .risk-factors {{
            margin: 10px 0;
        }}
        .factor {{
            padding: 8px;
            margin: 5px 0;
            background-color: #f8f9fa;
            border-radius: 3px;
            font-family: monospace;
        }}
        .disclaimer {{
            margin-top: 30px;
            padding: 15px;
            background-color: #fff3cd;
            border-left: 4px solid #ffc107;
            border-radius: 5px;
            font-weight: bold;
        }}
        .footer {{
            margin-top: 30px;
            padding-top: 20px;
            border-top: 2px solid #ddd;
            color: #777;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>ICU Risk Prediction Report</h1>

        <div class="header-info">
            <div>
                <strong>Patient ID:</strong> {patient_id}<br>
                <strong>Report Time:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
            </div>
            <div>
                <strong>Model:</strong> Phase 3 Ensemble<br>
                <strong>Processing Time:</strong> {processing_time_ms:.1f} ms
            </div>
        </div>

        <div class="overall-risk">
            Overall Risk: {overall_level} (Score: {overall_score})
        </div>

        <h2>Individual Outcome Risks</h2>
        <div class="risk-grid">
"""

        # Add risk cards
        for outcome, risk in risks.items():
            outcome_display = outcome.replace('_', ' ').title()
            html += f"""
            <div class="risk-card {risk['level']}">
                <h3>{outcome_display}</h3>
                <div class="score">{risk['score']}</div>
                <div class="level">{risk['level']}</div>
                <div style="font-size: 12px; color: #666; margin-top: 5px;">
                    P = {risk['probability']:.3f}
                </div>
            </div>
"""

        html += """
        </div>

        <h2>Top Risk Factors</h2>
"""

        # Add risk factors
        if risk_factors:
            for outcome, factors in risk_factors.items():
                if factors:
                    outcome_display = outcome.replace('_', ' ').title()
                    html += f"<h3>{outcome_display}</h3><div class='risk-factors'>"
                    for factor in factors[:5]:
                        html += f"<div class='factor'>{factor['feature']}: {factor.get('feature_value', 'N/A')} ({factor['direction']})</div>"
                    html += "</div>"

        html += """
        <h2>Clinical Recommendations</h2>
"""

        # Add recommendations
        if recommendations:
            for rec in recommendations:
                html += f"""
        <div class="recommendation {rec['urgency']}">
            <h4>
                <span class="urgency {rec['urgency']}">{rec['urgency']}</span>
                {rec['outcome'].replace('_', ' ').title()}
            </h4>
            <p><strong>Action:</strong> {rec['action']}</p>
            <p><strong>Guideline:</strong> {rec['guideline']}</p>
            <p><strong>Rationale:</strong> {rec['rationale']}</p>
            <p style="font-size: 12px; color: #666;"><em>{rec['disclaimer']}</em></p>
        </div>
"""
        else:
            html += "<p>No specific recommendations at this time. Continue standard monitoring.</p>"

        html += """
        <div class="disclaimer">
            ⚠️ IMPORTANT: This is a decision support tool only. All predictions and recommendations
            require clinician review and interpretation in the context of the complete clinical picture.
            Do not use as the sole basis for clinical decision-making.
        </div>

        <div class="footer">
            <p>Generated by ICU Risk Prediction System - Phase 4</p>
            <p>Model: Phase 3 Ensemble (Simple Average method selected via validation)</p>
        </div>
    </div>
</body>
</html>
"""

        return html

    def _compute_overall_risk(self, risks: Dict[str, Dict]) -> tuple:
        """Compute overall risk from individual risks."""
        if not risks:
            return 0, 'LOW'

        max_score = max(risk['score'] for risk in risks.values())

        if max_score >= 80:
            level = 'CRITICAL'
        elif max_score >= 60:
            level = 'HIGH'
        elif max_score >= 40:
            level = 'MODERATE'
        else:
            level = 'LOW'

        return max_score, level

    def _get_level_color(self, level: str) -> str:
        """Get color for risk level."""
        colors = {
            'CRITICAL': '#dc3545',
            'HIGH': '#fd7e14',
            'MODERATE': '#ffc107',
            'LOW': '#28a745'
        }
        return colors.get(level, '#6c757d')

    def save_json_report(self, report: Dict, output_path: Path):
        """Save JSON report to file."""
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)

    def save_html_report(self, html: str, output_path: Path):
        """Save HTML report to file."""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)


if __name__ == '__main__':
    # Test report generator
    print("Testing ReportGenerator...")

    generator = ReportGenerator()

    # Test data
    predictions = {
        'sepsis': 0.75,
        'respiratory_failure': 0.35,
        'aki': 0.45,
        'cardiac': 0.20,
        'mortality': 0.55
    }

    risks = {
        'sepsis': {'score': 75, 'level': 'HIGH', 'probability': 0.75},
        'respiratory_failure': {'score': 35, 'level': 'LOW', 'probability': 0.35},
        'aki': {'score': 45, 'level': 'MODERATE', 'probability': 0.45},
        'cardiac': {'score': 20, 'level': 'LOW', 'probability': 0.20},
        'mortality': {'score': 55, 'level': 'MODERATE', 'probability': 0.55}
    }

    risk_factors = {
        'sepsis': [
            {'feature': 'lactate', 'feature_value': 3.5, 'direction': 'increases'},
            {'feature': 'temperature', 'feature_value': 39.2, 'direction': 'increases'}
        ]
    }

    recommendations = [
        {
            'outcome': 'sepsis',
            'urgency': 'ASAP',
            'action': 'Assess for SIRS criteria and obtain lactate level.',
            'guideline': 'Surviving Sepsis Campaign 2021',
            'rationale': 'High sepsis risk',
            'disclaimer': 'Decision support only. Requires clinician review.'
        }
    ]

    # Generate JSON report
    json_report = generator.generate_json_report(
        patient_id='TEST001',
        predictions=predictions,
        risks=risks,
        risk_factors=risk_factors,
        recommendations=recommendations,
        processing_time_ms=125.5
    )

    print("\nJSON Report Keys:", list(json_report.keys()))
    print(f"Overall Risk: {json_report['overall_risk']}")

    # Generate HTML report
    html_report = generator.generate_html_report(
        patient_id='TEST001',
        predictions=predictions,
        risks=risks,
        risk_factors=risk_factors,
        recommendations=recommendations,
        processing_time_ms=125.5
    )

    print(f"\nHTML Report Length: {len(html_report)} characters")
    print("HTML Report generated successfully")

    # Save to file for manual inspection
    output_dir = Path("reports/phase4/test_reports")
    output_dir.mkdir(parents=True, exist_ok=True)

    generator.save_json_report(json_report, output_dir / "test_report.json")
    generator.save_html_report(html_report, output_dir / "test_report.html")

    print(f"\nTest reports saved to: {output_dir}")
    print("ReportGenerator tests completed!")
