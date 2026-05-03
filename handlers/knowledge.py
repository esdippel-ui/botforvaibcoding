import logging
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from services.knowledge_base import search, format_result, ask_llm
from services.rate_limiter import rate_limiter

log = logging.getLogger(__name__)
router = Router()

ALL_COMMANDS_KB = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="/compact", callback_data="kb_cmd:/compact"),
        InlineKeyboardButton(text="/plan", callback_data="kb_cmd:/plan"),
        InlineKeyboardButton(text="/init", callback_data="kb_cmd:/init"),
    ],
    [
        InlineKeyboardButton(text="/clear", callback_data="kb_cmd:/clear"),
        InlineKeyboardButton(text="/review", callback_data="kb_cmd:/review"),
        InlineKeyboardButton(text="/config", callback_data="kb_cmd:/config"),
    ],
    [
        InlineKeyboardButton(text="/memory", callback_data="kb_cmd:/memory"),
        InlineKeyboardButton(text="/context", callback_data="kb_cmd:/context"),
        InlineKeyboardButton(text="Effort levels", callback_data="kb_topic:effort"),
    ],
    [InlineKeyboardButton(text="📊 Лимиты токенов", callback_data="kb_topic:limits")],
])


@router.message(F.text == "📚 База Claude")
async def btn_knowledge(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "📚 <b>База знаний Claude Code</b>\n\n"
        "Выбери команду или тему кнопками, или напиши вопрос свободным текстом.\n\n"
        "<i>Например: «что делает /compact?», «как управлять контекстом?», «что такое effort?»</i>",
        reply_markup=ALL_COMMANDS_KB,
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("kb_cmd:"))
async def handle_kb_command(callback: CallbackQuery) -> None:
    await callback.answer()
    cmd_name = callback.data.split(":", 1)[1]
    result = search(cmd_name)
    if result:
        text = format_result(result)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="↩️ Все команды", callback_data="kb_back")]
        ])
        await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    else:
        await callback.message.edit_text(f"❓ Не нашёл информацию о <code>{cmd_name}</code>.", parse_mode="HTML")


@router.callback_query(F.data.startswith("kb_topic:"))
async def handle_kb_topic(callback: CallbackQuery) -> None:
    await callback.answer()
    topic = callback.data.split(":", 1)[1]
    result = search(topic)
    if result:
        text = format_result(result)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="↩️ Все команды", callback_data="kb_back")]
        ])
        await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data == "kb_back")
async def kb_back(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.edit_text(
        "📚 <b>База знаний Claude Code</b>\n\n"
        "Выбери команду или тему:",
        reply_markup=ALL_COMMANDS_KB,
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("kb_ask_llm:"))
async def handle_ask_llm(callback: CallbackQuery) -> None:
    await callback.answer()
    query = callback.data.split(":", 1)[1]
    thinking = await callback.message.answer("🤖 <b>Спрашиваю у AI...</b>", parse_mode="HTML")
    try:
        answer = await ask_llm(query)
        await thinking.delete()
        await callback.message.answer(
            f"🤖 <b>Ответ AI по запросу:</b> «{query[:50]}»\n\n{answer}",
            parse_mode="HTML",
        )
    except Exception as e:
        log.error("LLM fallback failed: %s", e)
        await thinking.edit_text("❌ Не удалось получить ответ от AI. Попробуй позже.")


@router.message(F.text & ~F.text.startswith("/"))
async def handle_free_text_knowledge(message: Message) -> None:
    query = message.text
    if len(query) < 3 or len(query) > 500:
        return

    user_id = message.from_user.id
    if not rate_limiter.is_allowed(user_id):
        await message.answer("⚠️ Слишком много запросов. Подожди минуту.")
        return

    result = search(query)
    if result:
        text = format_result(result)
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="↩️ К командам", callback_data="kb_back")]
        ])
        await message.answer(text, reply_markup=kb, parse_mode="HTML")
    else:
        # Offer LLM fallback
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🤖 Спросить у AI", callback_data=f"kb_ask_llm:{query[:100]}")]
        ])
        await message.answer(
            f"🔍 Не нашёл в базе ответа на «{query[:80]}».\n\n"
            "Хочешь, спрошу у AI?",
            reply_markup=kb,
            parse_mode="HTML",
        )
