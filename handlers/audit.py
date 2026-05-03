import logging
import io
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, BufferedInputFile
from fsm.audit_states import AuditStates
from services.code_auditor import audit_code
from services.database import log_generation
from services.rate_limiter import rate_limiter
from handlers.start import MAIN_MENU

log = logging.getLogger(__name__)
router = Router()

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


async def _start_audit(message: Message, state: FSMContext) -> None:
    await state.set_state(AuditStates.waiting_code)
    await message.answer(
        "🔍 <b>Аудит кода</b>\n\n"
        "⚠️ <i>Никакие данные не сохраняются после сессии.</i>\n\n"
        "Отправь код одним из способов:\n"
        "• Вставь текст прямо в чат\n"
        "• Прикрепи файл .py, .js, .ts, .go и т.д. (до 5 МБ)\n\n"
        "Введи /cancel для отмены.",
        parse_mode="HTML",
    )


@router.message(F.text == "🔍 Аудит кода")
async def btn_audit(message: Message, state: FSMContext) -> None:
    await _start_audit(message, state)


@router.message(Command("audit"))
async def cmd_audit(message: Message, state: FSMContext) -> None:
    await _start_audit(message, state)


@router.message(AuditStates.waiting_code, F.text)
async def handle_code_text(message: Message, state: FSMContext) -> None:
    code = message.text
    await _run_audit(message, state, code)


@router.message(AuditStates.waiting_code, F.document)
async def handle_code_file(message: Message, state: FSMContext) -> None:
    doc = message.document
    if doc.file_size and doc.file_size > MAX_FILE_SIZE:
        await message.answer("❌ Слишком большой файл. Отправь код текстом или ссылкой на GitHub Gist.")
        return

    status = await message.answer("📥 Скачиваю файл...")
    file = await message.bot.get_file(doc.file_id)
    file_bytes = await message.bot.download_file(file.file_path)
    code = file_bytes.read().decode("utf-8", errors="replace")
    await status.delete()
    await _run_audit(message, state, code)


async def _run_audit(message: Message, state: FSMContext, code: str) -> None:
    user_id = message.from_user.id

    if not rate_limiter.is_allowed(user_id):
        await state.clear()
        await message.answer("⚠️ Слишком много запросов. Подожди минуту.", reply_markup=MAIN_MENU)
        return

    await state.clear()
    thinking = await message.answer("🔍 <b>Анализирую код...</b> Обычно это занимает 10–20 секунд.", parse_mode="HTML")

    try:
        result = await audit_code(code)
        await log_generation(user_id, "audit", "claude-3.5-sonnet", True)
    except Exception as e:
        log.error("Code audit failed: %s", e)
        await log_generation(user_id, "audit", "unknown", False)
        await thinking.delete()
        await message.answer("❌ Сервис перегружен, попробуй через минуту.", reply_markup=MAIN_MENU)
        return

    await thinking.delete()

    if len(result) > 4000:
        # Send as a file
        result_bytes = result.encode("utf-8")
        doc = BufferedInputFile(result_bytes, filename="audit_result.md")
        await message.answer_document(doc, caption="✅ <b>Аудит завершён!</b> Результат в файле.", parse_mode="HTML")
    else:
        await message.answer(f"✅ <b>Аудит завершён!</b>\n\n{result}", parse_mode="HTML")


@router.message(AuditStates.waiting_code)
async def wrong_audit_input(message: Message) -> None:
    await message.answer("✏️ Отправь код текстом или прикрепи файл. Для отмены введи /cancel")
