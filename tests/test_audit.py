import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_audit_finds_undefined_variable():
    code = "print(x)"
    mock_response = "## 🔍 Найденные проблемы\n1. NameError: переменная x не определена\n\n## ✅ Исправленный код\n```python\nx = None\nprint(x)\n```"

    with patch("services.code_auditor.openrouter") as mock_or:
        mock_or.generate = AsyncMock(return_value=mock_response)
        from services.code_auditor import audit_code
        result = await audit_code(code)

    assert "NameError" in result or "не определена" in result or "x" in result


@pytest.mark.asyncio
async def test_audit_returns_corrected_code():
    code = "def foo():\n    pass\nfoo(x=1)"
    mock_response = "## ✅ Исправленный код\n```python\ndef foo(x=None):\n    pass\nfoo(x=1)\n```"

    with patch("services.code_auditor.openrouter") as mock_or:
        mock_or.generate = AsyncMock(return_value=mock_response)
        from services.code_auditor import audit_code
        result = await audit_code(code)

    assert "```" in result or "код" in result.lower()
