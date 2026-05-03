import pytest
from unittest.mock import patch


@pytest.mark.asyncio
async def test_upsert_and_get_user(tmp_path):
    db_path = str(tmp_path / "test.db")
    with patch("services.database.settings") as mock_cfg:
        mock_cfg.db_path = db_path
        from services.database import init_db, upsert_user, get_user_models
        await init_db()
        await upsert_user(42, "testuser")
        models = await get_user_models(42)
        assert models is not None


@pytest.mark.asyncio
async def test_save_and_get_tzs(tmp_path):
    db_path = str(tmp_path / "test.db")
    with patch("services.database.settings") as mock_cfg:
        mock_cfg.db_path = db_path
        from services.database import init_db, upsert_user, save_tz, get_user_tzs
        await init_db()
        await upsert_user(42, "testuser")
        await save_tz(42, "Тестовый проект", "# Техническое задание\n## Контекст\nТест")
        tzs = await get_user_tzs(42)
        assert len(tzs) == 1
        assert "Тестовый проект" in tzs[0]["title"]


@pytest.mark.asyncio
async def test_max_5_tzs(tmp_path):
    db_path = str(tmp_path / "test.db")
    with patch("services.database.settings") as mock_cfg:
        mock_cfg.db_path = db_path
        from services.database import init_db, upsert_user, save_tz, get_user_tzs
        await init_db()
        await upsert_user(99, "user")
        for i in range(7):
            await save_tz(99, f"ТЗ #{i}", f"Контент {i}")
        tzs = await get_user_tzs(99)
        assert len(tzs) <= 5
