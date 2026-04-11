import pytest
import json
from unittest.mock import AsyncMock, patch

from app.services.analysis_service import AnalysisService
from app.services.prompts.dimensions import DIMENSION_PROMPTS, QUICK_DIMENSIONS, DEEP_DIMENSIONS


@pytest.fixture
def service():
    return AnalysisService()


def test_quick_dimensions_count():
    assert len(QUICK_DIMENSIONS) == 5


def test_deep_dimensions_count():
    assert len(DEEP_DIMENSIONS) == 9


def test_all_dimensions_have_prompts():
    for dim_key in DEEP_DIMENSIONS:
        assert dim_key in DIMENSION_PROMPTS
        assert "name" in DIMENSION_PROMPTS[dim_key]
        assert "quick" in DIMENSION_PROMPTS[dim_key]
        assert "deep" in DIMENSION_PROMPTS[dim_key]


def test_quick_dimensions_subset_of_deep():
    for dim in QUICK_DIMENSIONS:
        assert dim in DEEP_DIMENSIONS


@pytest.mark.asyncio
async def test_analyze_dimension_returns_result(service):
    mock_response = json.dumps({
        "summary": "测试总结",
        "key_findings": ["发现1", "发现2"],
        "evidence": ["url1"],
        "risk_level": "low",
    })

    with patch("app.services.analysis_service.llm_client") as mock_llm:
        mock_llm.chat = AsyncMock(return_value=mock_response)
        result = await service._analyze_dimension("business_overview", {"test": "data"}, "quick")

    assert result is not None
    assert result["summary"] == "测试总结"
    assert result["risk_level"] == "low"


@pytest.mark.asyncio
async def test_analyze_dimension_handles_invalid_json(service):
    with patch("app.services.analysis_service.llm_client") as mock_llm:
        mock_llm.chat = AsyncMock(return_value="not json at all")
        result = await service._analyze_dimension("business_overview", {"test": "data"}, "quick")

    assert result is not None
    assert result["risk_level"] == "medium"


@pytest.mark.asyncio
async def test_analyze_dimension_handles_none_response(service):
    with patch("app.services.analysis_service.llm_client") as mock_llm:
        mock_llm.chat = AsyncMock(return_value=None)
        result = await service._analyze_dimension("business_overview", {"test": "data"}, "quick")

    assert result is None
