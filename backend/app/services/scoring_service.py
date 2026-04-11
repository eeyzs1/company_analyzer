from typing import Optional

from app.config import settings
from app.services.prompts.dimensions import DIMENSION_PROMPTS


DIMENSION_KEY_MAP = {
    "工商与经营概况": "business_overview",
    "发展前景": "development_prospects",
    "管理层能力": "management_capability",
    "组织架构": "org_structure",
    "薪酬体系": "compensation_system",
    "人才培养": "talent_development",
    "企业文化": "company_culture",
    "负面舆情": "negative_sentiment",
    "员工待遇": "employee_treatment",
}


class ScoringService:
    def calculate_dimension_score(self, dimension_name: str, risk_level: str, summary: str = "") -> int:
        base_scores = {
            "low": 75,
            "medium": 55,
            "high": 30,
        }
        score = base_scores.get(risk_level, 50)

        positive_words = ["增长", "领先", "优秀", "创新", "稳定", "完善", "良好"]
        negative_words = ["下降", "亏损", "裁员", "违规", "诉讼", "欠薪", "风险"]

        if summary:
            pos_count = sum(1 for w in positive_words if w in summary)
            neg_count = sum(1 for w in negative_words if w in summary)
            adjustment = (pos_count - neg_count) * 3
            score = max(1, min(100, score + adjustment))

        return score

    def calculate_overall_score(self, dimension_scores: dict) -> float:
        weights = settings.SCORE_WEIGHTS
        total_weight = 0
        weighted_sum = 0

        for dim_name, score in dimension_scores.items():
            dim_key = DIMENSION_KEY_MAP.get(dim_name, dim_name)
            weight = weights.get(dim_key, 0)
            if weight > 0:
                weighted_sum += score * weight
                total_weight += weight

        if total_weight == 0:
            return 0

        return round(weighted_sum / total_weight, 1)

    def get_risk_indicator(self, score: int) -> str:
        if score < 40:
            return "red"
        elif score <= 70:
            return "yellow"
        else:
            return "green"

    def get_recommendation(self, overall_score: float) -> dict:
        if overall_score >= 80:
            return {
                "label": "强烈推荐",
                "level": "strong_recommend",
                "color": "green",
                "reasoning": "该公司在多个维度表现优秀，整体风险较低，是值得优先考虑的就业选择。",
            }
        elif overall_score >= 65:
            return {
                "label": "推荐",
                "level": "recommend",
                "color": "blue",
                "reasoning": "该公司整体表现良好，大部分维度评分较高，可以考虑加入。",
            }
        elif overall_score >= 45:
            return {
                "label": "谨慎考虑",
                "level": "cautious",
                "color": "yellow",
                "reasoning": "该公司存在一些值得关注的问题，建议深入了解后再做决定。",
            }
        else:
            return {
                "label": "不推荐",
                "level": "not_recommend",
                "color": "red",
                "reasoning": "该公司在多个维度存在较大风险，建议谨慎评估或寻找其他机会。",
            }

    def generate_score_report(self, dimensions: list) -> dict:
        dimension_scores = {}
        scored_dimensions = []

        for dim in dimensions:
            name = dim.get("dimension_name", "")
            risk_level = dim.get("risk_level", "medium")
            summary = dim.get("summary", "")

            score = self.calculate_dimension_score(name, risk_level, summary)
            risk_indicator = self.get_risk_indicator(score)

            dimension_scores[name] = score
            scored_dimensions.append({
                "dimension_name": name,
                "score": score,
                "risk_level": risk_level,
                "risk_indicator": risk_indicator,
                "summary": summary,
                "key_findings": dim.get("key_findings", []),
                "evidence": dim.get("evidence", []),
            })

        overall_score = self.calculate_overall_score(dimension_scores)
        recommendation = self.get_recommendation(overall_score)

        return {
            "overall_score": overall_score,
            "recommendation": recommendation,
            "dimension_scores": dimension_scores,
            "scored_dimensions": scored_dimensions,
        }


scoring_service = ScoringService()
