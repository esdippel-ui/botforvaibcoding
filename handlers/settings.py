from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from services.database import get_user_models, set_user_model
from config import settings as cfg

router = Router()

TEXT_MODELS = [
    ("anthropic/claude-3.5-sonnet", "Claude 3.5 Sonnet (рек.)"),
    ("anthropic/claude-3-haiku", "Claude 3 Haiku (быстрый)"),
    ("openai/gpt-4o", "GPT-4o"),
    ("openai/gpt-4o-mini", "GPT-4o Mini (дешёвый)"),
    ("google/gemini-pro-1.5", "Gemini 1.5 Pro"),
]

IMAGE_MODELS = [
    ("fal-ai/flux-pro", "Flux Pro (рек.)"),
    ("openai/dall-e-3", "DALL-E 3"),
    ("openai/dall-e-2", "DALL-E 2 (дешёвый)"),
]


def _text_model_kb() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"setmodel:text:{model_id}")]
        for model_id, label in TEXT_MODELS
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def _image_model_kb() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"setmodel:image:{model_id}")]
        for model_id, label in IMAGE_MODELS
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("setmodel"))
async def cmd_setmodel(message: Message) -> None:
    user_models = await get_user_models(message.from_user.id)
    current_text = user_models.get("preferred_text_model") or cfg.default_text_model
    current_image = user_models.get("preferred_image_model") or cfg.default_image_model

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Модель для ТЗ/текста", callback_data="setmodel_menu:text")],
        [InlineKeyboardButton(text="🎨 Модель для изображений", callback_data="setmodel_menu:image")],
    ])
    await message.answer(
        f"⚙️ <b>Настройки моделей</b>\n\n"
        f"📝 Текст: <code>{current_text}</code>\n"
        f"🎨 Изображения: <code>{current_image}</code>\n\n"
        "Выбери что хочешь изменить:",
        reply_markup=kb,
        parse_mode="HTML",
    )


@router.callback_query(F.data == "setmodel_menu:text")
async def menu_text_model(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.edit_text(
        "📝 <b>Выбери модель для генерации ТЗ и текста:</b>",
        reply_markup=_text_model_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "setmodel_menu:image")
async def menu_image_model(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.edit_text(
        "🎨 <b>Выбери модель для генерации изображений:</b>",
        reply_markup=_image_model_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("setmodel:"))
async def apply_model(callback: CallbackQuery) -> None:
    await callback.answer()
    _, model_type, model_id = callback.data.split(":", 2)
    await set_user_model(callback.from_user.id, model_type, model_id)
    type_name = "текстовая" if model_type == "text" else "для изображений"
    await callback.message.edit_text(
        f"✅ Модель {type_name} установлена: <code>{model_id}</code>",
        parse_mode="HTML",
    )
