import logging
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from fsm.deploy_states import DeployStates
from services.deploy_analyzer import parse_deps, recommend_platform
from services.database import log_generation
from services.rate_limiter import rate_limiter
from handlers.start import MAIN_MENU

log = logging.getLogger(__name__)
router = Router()

PROJECT_TYPE_KB = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🤖 Telegram-бот", callback_data="deploy_type:telegram_bot"),
        InlineKeyboardButton(text="🌐 Веб-сайт", callback_data="deploy_type:web"),
    ],
    [
        InlineKeyboardButton(text="⚡ API-сервис", callback_data="deploy_type:api"),
        InlineKeyboardButton(text="❓ Не знаю", callback_data="deploy_type:unknown"),
    ],
])


@router.message(F.text == "🚀 Деплой")
async def btn_deploy(message: Message, state: FSMContext) -> None:
    await state.set_state(DeployStates.project_type)
    await message.answer(
        "🚀 <b>Режим Деплой</b>\n\n"
        "Я выступаю в роли твоего личного DevOps-инженера.\n\n"
        "Что запускаем?",
        reply_markup=PROJECT_TYPE_KB,
        parse_mode="HTML",
    )


@router.callback_query(DeployStates.project_type, F.data.startswith("deploy_type:"))
async def handle_project_type(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    project_type = callback.data.split(":")[1]
    await state.update_data(project_type=project_type)
    await state.set_state(DeployStates.code_upload)

    type_names = {
        "telegram_bot": "Telegram-бот",
        "web": "Веб-сайт",
        "api": "API-сервис",
        "unknown": "проект",
    }
    name = type_names.get(project_type, "проект")

    await callback.message.edit_text(
        f"✅ Понял, это <b>{name}</b>.\n\n"
        "📂 Теперь пришли мне основной файл кода (например, <code>bot.py</code>, <code>main.py</code>, <code>index.js</code>) "
        "или вставь содержимое текстом.\n\n"
        "Это поможет мне определить зависимости и дать точную рекомендацию.\n\n"
        "Или нажми /cancel для отмены.",
        parse_mode="HTML",
    )


@router.message(DeployStates.code_upload, F.text)
async def handle_deploy_code_text(message: Message, state: FSMContext) -> None:
    await _analyze_and_recommend(message, state, message.text)


@router.message(DeployStates.code_upload, F.document)
async def handle_deploy_code_file(message: Message, state: FSMContext) -> None:
    doc = message.document
    if doc.file_size and doc.file_size > 5 * 1024 * 1024:
        await message.answer("❌ Файл слишком большой. Отправь код текстом.")
        return
    status = await message.answer("📥 Читаю файл...")
    file = await message.bot.get_file(doc.file_id)
    file_bytes = await message.bot.download_file(file.file_path)
    code = file_bytes.read().decode("utf-8", errors="replace")
    await status.delete()
    await _analyze_and_recommend(message, state, code)


async def _analyze_and_recommend(message: Message, state: FSMContext, code: str) -> None:
    user_id = message.from_user.id

    if not rate_limiter.is_allowed(user_id):
        await state.clear()
        await message.answer("⚠️ Слишком много запросов. Подожди минуту.", reply_markup=MAIN_MENU)
        return

    data = await state.get_data()
    project_type = data.get("project_type", "unknown")
    await state.set_state(DeployStates.generating)

    thinking = await message.answer("🔍 <b>Анализирую зависимости и подбираю платформу...</b>", parse_mode="HTML")

    try:
        deps_info = parse_deps(code)
        if project_type == "unknown" and deps_info["project_type"] != "unknown":
            project_type = deps_info["project_type"]

        recommendation = await recommend_platform(project_type, deps_info)
        await log_generation(user_id, "deploy", "claude-3.5-sonnet", True)
    except Exception as e:
        log.error("Deploy recommendation failed: %s", e)
        await log_generation(user_id, "deploy", "unknown", False)
        await thinking.delete()
        await state.clear()
        await message.answer("❌ Сервис перегружен, попробуй через минуту.", reply_markup=MAIN_MENU)
        return

    await thinking.delete()
    await state.clear()

    deps_list = ", ".join(deps_info["dependencies"][:10]) if deps_info["dependencies"] else "не определены"
    header = (
        f"🔎 <b>Анализ проекта:</b>\n"
        f"Язык: <code>{deps_info['language']}</code>\n"
        f"Зависимости: <code>{deps_list}</code>\n\n"
    )
    await message.answer(header + recommendation, parse_mode="HTML")


@router.message(DeployStates.code_upload)
async def wrong_deploy_input(message: Message) -> None:
    await message.answer("✏️ Отправь файл кода или вставь текст. Для отмены введи /cancel")
