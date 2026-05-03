from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from services.database import get_stats
from services.knowledge_base import reload as reload_kb
from config import settings

router = Router()


def _is_admin(user_id: int) -> bool:
    return settings.admin_user_id != 0 and user_id == settings.admin_user_id


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer("❌ Нет доступа.")
        return

    stats = await get_stats()
    by_type_text = "\n".join(
        f"  • {row['type']}: {row['count']}"
        for row in stats["by_type"]
    ) or "  нет данных"

    text = (
        f"📊 <b>Статистика VibeMaster AI</b>\n\n"
        f"👥 Пользователей: <b>{stats['total_users']}</b>\n"
        f"⚡ Генераций всего: <b>{stats['total_generations']}</b>\n"
        f"✅ Успешных: <b>{stats['successful_generations']}</b>\n"
        f"🔤 Токенов использовано: <b>{stats['total_tokens']:,}</b>\n\n"
        f"<b>По типам:</b>\n{by_type_text}"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("reload_kb"))
async def cmd_reload_kb(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        await message.answer("❌ Нет доступа.")
        return

    try:
        reload_kb()
        await message.answer("✅ База знаний Claude Code перезагружена.")
    except Exception as e:
        await message.answer(f"❌ Ошибка перезагрузки: {e}")
