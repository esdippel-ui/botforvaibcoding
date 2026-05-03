import json
import re
from pathlib import Path
from services.openrouter import openrouter

_PLATFORMS_PATH = Path(__file__).parent.parent / "data" / "deploy_platforms.json"

with open(_PLATFORMS_PATH, encoding="utf-8") as f:
    PLATFORMS = json.load(f)["platforms"]

PYTHON_LIBS = re.compile(r"^(?:import|from)\s+([a-zA-Z_][a-zA-Z0-9_]*)", re.MULTILINE)
NODE_REQUIRE = re.compile(r"""(?:require|import)\s*\(?['"]([^'"./][^'"]*)['"]\)?""")


def parse_deps(code: str) -> dict:
    python_deps = list(set(PYTHON_LIBS.findall(code)))
    node_deps = list(set(NODE_REQUIRE.findall(code)))

    is_python = bool(python_deps) or "def " in code or "import " in code
    is_node = bool(node_deps) or "const " in code or "module.exports" in code

    lang = "python" if is_python else ("nodejs" if is_node else "unknown")
    deps = python_deps if is_python else node_deps

    is_telegram_bot = any(lib in deps for lib in ["aiogram", "telebot", "telegram", "pyrogram", "python_telegram_bot"])
    is_web = any(lib in deps for lib in ["flask", "fastapi", "django", "express", "uvicorn", "starlette"])
    is_api = is_web or any(lib in deps for lib in ["aiohttp", "httpx", "requests"])

    return {
        "language": lang,
        "dependencies": deps[:20],
        "project_type": "telegram_bot" if is_telegram_bot else ("web" if is_web else ("api" if is_api else "unknown")),
        "has_sqlite": "sqlite3" in deps or "aiosqlite" in deps or "SQLite" in code,
    }


RECOMMEND_SYSTEM = """Ты DevOps-инженер. На основе анализа проекта и базы данных платформ дай КОНКРЕТНУЮ рекомендацию.

Формат ответа СТРОГО:

## 🚀 Рекомендую: [Название платформы]

**Почему именно она:**
[2-3 конкретные причины исходя из зависимостей проекта]

## 📋 Пошаговый деплой

[Пронумерованные шаги с конкретными командами и ссылками]

## ⚠️ Важно учесть
[Критические нюансы: переменные окружения, volume для БД и т.д.]

## 🔄 Альтернатива
[Одна альтернативная платформа и чем отличается]

Будь конкретным. Упоминай реальные имена из зависимостей пользователя."""


async def recommend_platform(project_type: str, deps_info: dict) -> str:
    platforms_summary = json.dumps(PLATFORMS, ensure_ascii=False, indent=2)
    user_context = (
        f"Тип проекта: {project_type}\n"
        f"Язык: {deps_info.get('language', 'unknown')}\n"
        f"Зависимости: {', '.join(deps_info.get('dependencies', []))}\n"
        f"SQLite: {'да' if deps_info.get('has_sqlite') else 'нет'}\n"
        f"Определённый тип: {deps_info.get('project_type', 'unknown')}"
    )
    messages = [
        {"role": "system", "content": RECOMMEND_SYSTEM},
        {
            "role": "user",
            "content": (
                f"Вот данные о проекте:\n{user_context}\n\n"
                f"База доступных платформ:\n{platforms_summary}\n\n"
                "Дай рекомендацию по деплою."
            ),
        },
    ]
    return await openrouter.generate(messages, max_tokens=1500, temperature=0.4)
