import pytest
from services.knowledge_base import search, format_result


def test_search_compact():
    result = search("/compact")
    assert result is not None
    assert result["type"] == "command"
    assert result["data"]["name"] == "/compact"


def test_search_by_tag():
    result = search("сжать историю")
    assert result is not None


def test_search_limits():
    result = search("лимит токенов")
    assert result is not None
    assert result["type"] == "limits"


def test_search_effort():
    result = search("effort уровень")
    assert result is not None
    assert result["type"] == "effort"


def test_search_unknown_returns_none():
    result = search("xyzzyzzy_nonexistent_query_12345")
    assert result is None


def test_format_command():
    result = search("/plan")
    assert result is not None
    text = format_result(result)
    assert "/plan" in text
    assert len(text) > 20


def test_format_limits():
    result = search("токены лимит")
    if result and result["type"] == "limits":
        text = format_result(result)
        assert "200" in text  # 200k tokens
