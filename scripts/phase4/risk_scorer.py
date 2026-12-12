import numpy as np
from typing import Dict, Any, List
from scipy import stats

class RiskScorer:
    """Calculates, stratifies, and analyzes risk scores from model probabilities."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.thresholds = config.get('risk_thresholds', {
            'critical': 80,
            'high': 60,
            'moderate': 40,
            'low': 0
        })
        self.colors = config.get('colors', {
            'critical': "#FF0000",
            'high': "#FF6B35",
            'moderate': "#FFB800",
            'low': "#28A745"
        })

    def probability_to_score(self, prob: float) -> float:
        """Converts a probability (0-1) to a risk score (0-100)."""
        return min(max(prob * 100.0, 0.0), 100.0)

    def stratify_risk(self, score: float) -> Dict[str, Any]:
        """Categorizes a risk score into level, color, and priority."""
        if score >= self.thresholds['critical']:
            return {'level': 'CRITICAL', 'score': score, 'color': self.colors['critical'], 'priority': 0}
        elif score >= self.thresholds['high']:
            return {'level': 'HIGH', 'score': score, 'color': self.colors['high'], 'priority': 1}
        elif score >= self.thresholds['moderate']:
            return {'level': 'MODERATE', 'score': score, 'color': self.colors['moderate'], 'priority': 2}
        else:
            return {'level': 'LOW', 'score': score, 'color': self.colors['low'], 'priority': 3}

    def calculate_confidence(self, model_preds: Dict[str, float]) -> Dict[str, float]:
        """
        Uses the standard deviation of individual model predictions to compute a confidence metric.
        model_preds should be a dictionary like {'xgboost': 0.4, 'lstm': 0.5, 'attention': 0.45}
        """
        preds = list(model_preds.values())
        mean_pred = np.mean(preds)
        std_pred = np.std(preds)
        
        # Confidence logic: Lower std -> higher confidence (0-100%)
        # Max std for predictions in [0,1] is 0.5. We map std to a confidence score.
        confidence = max(0, 100 * (1 - (std_pred / 0.5)))
        
        # Simple CI assuming normal distribution (1.96 * std)
        ci_lower = max(0, mean_pred - 1.96 * std_pred)
        ci_upper = min(1, mean_pred + 1.96 * std_pred)
        
        return {
            'score_mean': self.probability_to_score(mean_pred),
            'ci_lower': self.probability_to_score(ci_lower),
            'ci_upper': self.probability_to_score(ci_upper),
            'confidence': confidence
        }

    def score_all_outcomes(self, probabilities: Dict[str, float], model_preds: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
        """Scores and stratifies all 5 outcomes, attaching confidence bounds."""
        result = {}
        for outcome, prob in probabilities.items():
            score = self.probability_to_score(prob)
            strat = self.stratify_risk(score)
            
            # Extract models predictions for this specific outcome
            outcome_model_preds = {
                model_name: preds[outcome] for model_name, preds in model_preds.items()
            }
            conf = self.calculate_confidence(outcome_model_preds)
            
            result[outcome] = {**strat, 'confidence_metrics': conf}
            
        return result


class TrendAnalyzer:
    """Analyzes historical risk scores for trends and projections."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.thresholds = config.get('risk_thresholds', {'critical': 80})

    def calculate_trend(self, historical_scores: List[float]) -> Dict[str, Any]:
        """
        Calculates linear regression slope over recent historical scores.
        Assuming scores are at 1-hour intervals.
        """
        if len(historical_scores) < 2:
            return {'slope': 0.0, 'direction': 'stable', 'r_squared': 0.0}
            
        x = np.arange(len(historical_scores))
        y = np.array(historical_scores)
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
        
        if slope > 2.0:
            direction = 'deteriorating'
        elif slope < -2.0:
            direction = 'improving'
        else:
            direction = 'stable'
            
        return {
            'slope': slope,
            'direction': direction,
            'r_squared': r_value ** 2
        }

    def project_risk(self, current_score: float, trend: Dict[str, Any]) -> Dict[str, Any]:
        """
        Projects future scores based on the current score and computed trend.
        """
        slope = trend['slope']
        
        score_4h = min(100.0, max(0.0, current_score + (slope * 4)))
        score_8h = min(100.0, max(0.0, current_score + (slope * 8)))
        
        time_to_critical = None
        if slope > 0:
            dist = self.thresholds['critical'] - current_score
            if dist > 0:
                time_to_critical = dist / slope
            else:
                time_to_critical = 0.0
                
        return {
            'projected_4h': score_4h,
            'projected_8h': score_8h,
            'time_to_critical_hours': time_to_critical
        }
