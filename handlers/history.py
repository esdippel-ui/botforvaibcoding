from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from services.database import get_user_tzs

router = Router()


async def _show_history(target: Message, user_id: int) -> None:
    tzs = await get_user_tzs(user_id)
    if not tzs:
        await target.answer("📜 У тебя пока нет сохранённых ТЗ. Используй «📝 Создать ТЗ».")
        return

    buttons = []
    for tz in tzs:
        title = tz["title"] or "Без названия"
        date = tz["created_at"][:10] if tz["created_at"] else ""
        buttons.append([
            InlineKeyboardButton(
                text=f"📄 {title[:35]}… ({date})",
                callback_data=f"tz_view:{tz['id']}",
            )
        ])

    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await target.answer(
        f"📜 <b>Твои последние ТЗ ({len(tzs)}):</b>\n\nНажми чтобы просмотреть.",
        reply_markup=kb,
        parse_mode="HTML",
    )


@router.message(Command("history"))
async def cmd_history(message: Message) -> None:
    await _show_history(message, message.from_user.id)


@router.callback_query(F.data == "show_history")
async def cb_show_history(callback: CallbackQuery) -> None:
    await callback.answer()
    await _show_history(callback.message, callback.from_user.id)


@router.callback_query(F.data.startswith("tz_view:"))
async def view_tz(callback: CallbackQuery) -> None:
    await callback.answer()
    tz_id = int(callback.data.split(":")[1])
    tzs = await get_user_tzs(callback.from_user.id)
    tz = next((t for t in tzs if t["id"] == tz_id), None)
    if not tz:
        await callback.message.answer("❌ ТЗ не найдено.")
        return

    content = tz["content"]
    title = tz["title"] or "Без названия"
    await callback.message.answer(f"📄 <b>{title}</b>\n\n{content[:4000]}", parse_mode="HTML")
    if len(content) > 4000:
        await callback.message.answer(content[4000:8000])
