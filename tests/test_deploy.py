import pytest
from services.deploy_analyzer import parse_deps


def test_detects_telegram_bot():
    code = "import aiogram\nfrom aiogram import Router"
    result = parse_deps(code)
    assert result["project_type"] == "telegram_bot"
    assert result["language"] == "python"
    assert "aiogram" in result["dependencies"]


def test_detects_web():
    code = "from fastapi import FastAPI\nimport uvicorn"
    result = parse_deps(code)
    assert result["project_type"] in ("web", "api")
    assert result["language"] == "python"


def test_detects_sqlite():
    code = "import aiosqlite\nimport aiogram"
    result = parse_deps(code)
    assert result["has_sqlite"] is True


def test_detects_nodejs():
    code = "const express = require('express');\nconst app = express();"
    result = parse_deps(code)
    assert result["language"] == "nodejs"


def test_unknown_project():
    code = "print('hello world')"
    result = parse_deps(code)
    assert result["language"] == "python"
    assert result["project_type"] == "unknown"
