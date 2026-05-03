import asyncio
import logging
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, BufferedInputFile
from fsm.visual_states import VisualStates
from services.openrouter import openrouter
from services.prompt_enhancer import enhance_image_prompt
from services.database import log_generation, get_user_models
from services.rate_limiter import rate_limiter
from config import settings
from handlers.start import MAIN_MENU

log = logging.getLogger(__name__)
router = Router()


async def _start_visual(message: Message, state: FSMContext) -> None:
    await state.set_state(VisualStates.waiting_prompt)
    await message.answer(
        "🎨 <b>Режим Визуал</b>\n\n"
        "Опиши, что нужно нарисовать. Я улучшу твой промпт и сгенерирую изображение.\n\n"
        "<i>Например: логотип для финтех-приложения, иконка бота-помощника, обложка для курса</i>\n\n"
        "Или введи /cancel для отмены.",
        parse_mode="HTML",
    )


@router.message(F.text == "🎨 Визуал")
async def btn_visual(message: Message, state: FSMContext) -> None:
    await _start_visual(message, state)


@router.message(Command("image"))
async def cmd_image(message: Message, state: FSMContext) -> None:
    await _start_visual(message, state)


@router.message(VisualStates.waiting_prompt, F.text)
async def handle_image_prompt(message: Message, state: FSMContext) -> None:
    user_prompt = message.text
    user_id = message.from_user.id

    if not rate_limiter.is_allowed(user_id):
        await state.clear()
        await message.answer("⚠️ Слишком много запросов. Подожди минуту.", reply_markup=MAIN_MENU)
        return

    await state.clear()
    status_msg = await message.answer("🎨 <b>Улучшаю промпт...</b>", parse_mode="HTML")

    asyncio.create_task(_generate_image_task(message, status_msg, user_prompt, user_id))


async def _generate_image_task(
    message: Message,
    status_msg: Message,
    user_prompt: str,
    user_id: int,
) -> None:
    try:
        enhanced = await enhance_image_prompt(user_prompt)
        await status_msg.edit_text(
            f"✨ <b>Промпт улучшен:</b>\n<blockquote>{enhanced[:300]}</blockquote>\n\n🖼 <b>Генерирую изображение...</b>",
            parse_mode="HTML",
        )

        user_models = await get_user_models(user_id)
        image_model = user_models.get("preferred_image_model") or settings.default_image_model

        try:
            image_bytes = await openrouter.generate_image(enhanced, model=image_model)
        except Exception:
            log.warning("Primary image model failed, trying fallback")
            image_bytes = await openrouter.generate_image(enhanced, model=settings.fallback_image_model)
            image_model = settings.fallback_image_model

        await status_msg.delete()
        photo = BufferedInputFile(image_bytes, filename="vibemaster_image.png")
        await message.answer_photo(
            photo,
            caption=f"✅ <b>Готово!</b>\n\n✨ <b>Улучшенный промпт:</b>\n<blockquote>{enhanced[:500]}</blockquote>",
            parse_mode="HTML",
        )
        await log_generation(user_id, "image", image_model, True)

    except Exception as e:
        log.error("Image generation failed: %s", e)
        await log_generation(user_id, "image", "unknown", False)
        await status_msg.edit_text(
            "❌ Сервис генерации перегружен. Попробуй через минуту или измени запрос."
        )


@router.message(VisualStates.waiting_prompt)
async def wrong_visual_input(message: Message) -> None:
    await message.answer("✏️ Опиши изображение текстом. Для отмены введи /cancel")
