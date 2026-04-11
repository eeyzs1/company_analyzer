import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.task_manager import TaskManager


@pytest.fixture
def manager():
    return TaskManager()


def test_get_progress_unknown(manager):
    progress = manager.get_progress(999)
    assert progress["phase"] == "unknown"
    assert progress["percentage"] == 0


def test_get_progress_set(manager):
    manager._progress[1] = {"phase": "crawling", "percentage": 50}
    progress = manager.get_progress(1)
    assert progress["phase"] == "crawling"
    assert progress["percentage"] == 50


@pytest.mark.asyncio
async def test_start_crawl_creates_tasks(manager):
    with patch("app.services.task_manager.async_session") as mock_session_cls:
        mock_session = AsyncMock()
        mock_session_cls.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session_cls.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_task = MagicMock()
        mock_task.id = 1
        mock_session.flush = AsyncMock()
        mock_session.commit = AsyncMock()
        mock_session.add = MagicMock()

        with patch.object(manager, "_run_crawl_pipeline", new_callable=AsyncMock):
            task_ids = await manager.start_crawl(1, "测试公司")

    assert len(task_ids) == 4
