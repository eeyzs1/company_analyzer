import pytest

from app.services.scoring_service import ScoringService


@pytest.fixture
def service():
    return ScoringService()


def test_calculate_dimension_score_low_risk(service):
    score = service.calculate_dimension_score("工商与经营概况", "low")
    assert 70 <= score <= 100


def test_calculate_dimension_score_medium_risk(service):
    score = service.calculate_dimension_score("工商与经营概况", "medium")
    assert 40 <= score <= 70


def test_calculate_dimension_score_high_risk(service):
    score = service.calculate_dimension_score("工商与经营概况", "high")
    assert 1 <= score <= 40


def test_calculate_dimension_score_positive_summary(service):
    score = service.calculate_dimension_score("发展前景", "medium", "公司增长迅速，创新领先")
    assert score > 55


def test_calculate_dimension_score_negative_summary(service):
    score = service.calculate_dimension_score("负面舆情", "medium", "公司存在裁员和诉讼风险")
    assert score < 55


def test_calculate_overall_score(service):
    dimension_scores = {
        "工商与经营概况": 80,
        "发展前景": 75,
        "管理层能力": 70,
        "组织架构": 65,
        "薪酬体系": 60,
        "人才培养": 55,
        "企业文化": 70,
        "负面舆情": 50,
        "员工待遇": 65,
    }
    overall = service.calculate_overall_score(dimension_scores)
    assert 40 <= overall <= 100


def test_calculate_overall_score_empty(service):
    overall = service.calculate_overall_score({})
    assert overall == 0


def test_get_risk_indicator_red(service):
    assert service.get_risk_indicator(30) == "red"
    assert service.get_risk_indicator(39) == "red"


def test_get_risk_indicator_yellow(service):
    assert service.get_risk_indicator(40) == "yellow"
    assert service.get_risk_indicator(70) == "yellow"


def test_get_risk_indicator_green(service):
    assert service.get_risk_indicator(71) == "green"
    assert service.get_risk_indicator(100) == "green"


def test_get_recommendation_strong(service):
    rec = service.get_recommendation(85)
    assert rec["label"] == "强烈推荐"
    assert rec["level"] == "strong_recommend"


def test_get_recommendation_recommend(service):
    rec = service.get_recommendation(70)
    assert rec["label"] == "推荐"
    assert rec["level"] == "recommend"


def test_get_recommendation_cautious(service):
    rec = service.get_recommendation(55)
    assert rec["label"] == "谨慎考虑"
    assert rec["level"] == "cautious"


def test_get_recommendation_not_recommend(service):
    rec = service.get_recommendation(30)
    assert rec["label"] == "不推荐"
    assert rec["level"] == "not_recommend"


def test_generate_score_report(service):
    dimensions = [
        {"dimension_name": "工商与经营概况", "risk_level": "low", "summary": "经营稳定"},
        {"dimension_name": "发展前景", "risk_level": "medium", "summary": "增长中"},
    ]
    report = service.generate_score_report(dimensions)

    assert "overall_score" in report
    assert "recommendation" in report
    assert "dimension_scores" in report
    assert "scored_dimensions" in report
    assert len(report["scored_dimensions"]) == 2
