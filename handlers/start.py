from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

router = Router()

MAIN_MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📝 Создать ТЗ"), KeyboardButton(text="🎨 Визуал")],
        [KeyboardButton(text="📚 База Claude"), KeyboardButton(text="🚀 Деплой")],
        [KeyboardButton(text="🔍 Аудит кода")],
    ],
    resize_keyboard=True,
)

WELCOME_TEXT = (
    "⚡ <b>VibeMaster AI</b> 🤖\n\n"
    "🌌 Операционный центр вайб-кодера.\n"
    "Превращаю мысли в ТЗ, ТЗ — в код и визуал.\n\n"
    "🧪 <b>Выбери режим:</b>\n"
    "📝 <b>Создать ТЗ</b> — пошаговый конструктор технического задания\n"
    "🎨 <b>Визуал</b> — генерация изображений с улучшением промпта\n"
    "📚 <b>База Claude</b> — команды и лайфхаки Claude Code\n"
    "🚀 <b>Деплой</b> — куда и как задеплоить твой продукт\n"
    "🔍 <b>Аудит кода</b> — найду ошибки и предложу исправления"
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(WELCOME_TEXT, reply_markup=MAIN_MENU, parse_mode="HTML")


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    text = (
        "⚡ <b>VibeMaster AI — команды</b>\n\n"
        "/start — главное меню\n"
        "/newproject — создать новое ТЗ\n"
        "/image — сгенерировать изображение\n"
        "/history — последние 5 ТЗ\n"
        "/setmodel — выбрать LLM-модель\n"
        "/cancel — отменить текущую операцию\n"
        "/help — эта справка"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    await state.clear()
    if current:
        await message.answer("❌ Операция отменена. Возвращаюсь в главное меню.", reply_markup=MAIN_MENU)
    else:
        await message.answer("Нет активной операции.", reply_markup=MAIN_MENU)


@router.message(F.text == "❌ Отмена")
async def btn_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("❌ Отменено. Главное меню.", reply_markup=MAIN_MENU)
