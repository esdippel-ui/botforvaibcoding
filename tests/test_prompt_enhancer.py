import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_enhance_makes_prompt_longer():
    original = "логотип финтех"
    enhanced_mock = "fintech logo, minimalist flat design, dark navy blue and gold, clean geometric shapes, 8k, vector style, white background"

    with patch("services.prompt_enhancer.openrouter") as mock_or:
        mock_or.generate = AsyncMock(return_value=enhanced_mock)
        from services.prompt_enhancer import enhance_image_prompt
        result = await enhance_image_prompt(original)

    assert len(result) > len(original)
    assert result == enhanced_mock


@pytest.mark.asyncio
async def test_enhance_strips_whitespace():
    with patch("services.prompt_enhancer.openrouter") as mock_or:
        mock_or.generate = AsyncMock(return_value="  enhanced prompt  ")
        from services.prompt_enhancer import enhance_image_prompt
        result = await enhance_image_prompt("test")
    assert result == "enhanced prompt"
