import asyncio
import pytest
import aiosqlite
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db(tmp_path):
    db_path = str(tmp_path / "test.db")
    with patch("services.database.settings") as mock_cfg:
        mock_cfg.db_path = db_path
        from services.database import init_db
        await init_db()
        yield db_path


@pytest.fixture
def mock_openrouter():
    with patch("services.openrouter.openrouter") as mock:
        mock.generate = AsyncMock(return_value="Mocked LLM response")
        mock.generate_image = AsyncMock(return_value=b"fake_image_bytes")
        yield mock


@pytest.fixture
def mock_message():
    msg = MagicMock()
    msg.from_user = MagicMock()
    msg.from_user.id = 12345
    msg.from_user.username = "testuser"
    msg.answer = AsyncMock()
    msg.answer_photo = AsyncMock()
    msg.answer_document = AsyncMock()
    msg.text = ""
    return msg
