import json
import logging
from pathlib import Path
from services.openrouter import openrouter

log = logging.getLogger(__name__)
_KB_PATH = Path(__file__).parent.parent / "data" / "claude_knowledge.json"

_kb: dict = {}


def _load() -> None:
    global _kb
    with open(_KB_PATH, encoding="utf-8") as f:
        _kb = json.load(f)
    log.info("Knowledge base loaded: %d commands, %d tips", len(_kb.get("commands", [])), len(_kb.get("tips", [])))


_load()


def reload() -> None:
    _load()


def _score(text: str, query: str) -> int:
    query_lower = query.lower()
    words = query_lower.split()
    score = 0
    text_lower = text.lower()
    for word in words:
        if word in text_lower:
            score += 2
        if text_lower.startswith(word):
            score += 3
    return score


def search(query: str) -> dict | None:
    query_lower = query.lower()
    best_item = None
    best_score = 0

    for cmd in _kb.get("commands", []):
        score = _score(cmd["name"], query_lower)
        for tag in cmd.get("tags", []):
            if tag in query_lower or query_lower in tag:
                score += 4
        score += _score(cmd.get("description", ""), query_lower)
        if score > best_score:
            best_score = score
            best_item = {"type": "command", "data": cmd}

    for tip in _kb.get("tips", []):
        score = 0
        for tag in tip.get("tags", []):
            if tag in query_lower or query_lower in tag:
                score += 4
        score += _score(tip.get("text", ""), query_lower)
        if score > best_score:
            best_score = score
            best_item = {"type": "tip", "data": tip}

    if query_lower in ("токены", "лимит", "limit", "context", "контекст окно"):
        return {"type": "limits", "data": _kb.get("limits", {})}

    if any(w in query_lower for w in ("effort", "эффорт", "уровень", "скорость")):
        return {"type": "effort", "data": _kb.get("effort_levels", {})}

    return best_item if best_score >= 3 else None


def format_result(item: dict) -> str:
    if item["type"] == "command":
        cmd = item["data"]
        text = f"📌 <b>{cmd['name']}</b>\n\n{cmd['description']}"
        if cmd.get("usage"):
            text += f"\n\n<b>Использование:</b> <code>{cmd['usage']}</code>"
        if cmd.get("example"):
            text += f"\n\n<b>Пример:</b> {cmd['example']}"
        if cmd.get("tip"):
            text += f"\n\n💡 <b>Совет:</b> {cmd['tip']}"
        return text

    if item["type"] == "tip":
        tip = item["data"]
        return f"💡 <b>Совет:</b>\n\n{tip['text']}"

    if item["type"] == "limits":
        limits = item["data"]
        return (
            f"📊 <b>Лимиты Claude Code</b>\n\n"
            f"• Контекст: <code>{limits.get('context_tokens', 200000):,}</code> токенов\n"
            f"• Вывод: <code>{limits.get('output_tokens', 8192):,}</code> токенов\n"
            f"• Предупреждение при: <code>{limits.get('warning_at_percent', 80)}%</code> заполнения\n\n"
            f"<i>{limits.get('note', '')}</i>"
        )

    if item["type"] == "effort":
        ef = item["data"]
        levels_text = "\n".join(
            f"• <b>{l['name']}</b>: {l['speed']} — {l['quality']} ({l['use_when']})"
            for l in ef.get("levels", [])
        )
        return f"⚡ <b>Effort-уровни</b>\n\n{ef.get('description', '')}\n\n{levels_text}"

    return "Информация не найдена."


LLM_FALLBACK_SYSTEM = """Ты эксперт по Claude Code (инструмент командной строки от Anthropic).
Ответь на вопрос пользователя кратко и точно. Используй примеры команд где уместно.
Если не уверен — скажи об этом честно и порекомендуй проверить документацию на docs.anthropic.com/claude-code"""


async def ask_llm(query: str) -> str:
    messages = [
        {"role": "system", "content": LLM_FALLBACK_SYSTEM},
        {"role": "user", "content": query},
    ]
    return await openrouter.generate(messages, max_tokens=800, temperature=0.5)
