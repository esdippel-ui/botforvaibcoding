import logging
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from fsm.tz_states import TZStates
from services.openrouter import openrouter
from services.database import save_tz, log_generation
from services.rate_limiter import rate_limiter
from handlers.start import MAIN_MENU

log = logging.getLogger(__name__)
router = Router()

TZ_SYSTEM_PROMPT = """Ты эксперт по техническим заданиям для вайб-кодеров.
Составь подробное, структурированное ТЗ на основе ответов пользователя.
Используй Markdown. Структура СТРОГО:

# Техническое задание: {goal}

## 1. Контекст
[описание проблемы и цели]

## 2. Целевая аудитория
[кто будет использовать продукт]

## 3. Функциональные требования
[пронумерованный список функций]

## 4. Технические ограничения
[стек, ограничения, API]

## 5. Критерии приёмки
[чёткие, проверяемые условия готовности]

## 6. Рекомендуемые следующие шаги
[3-5 конкретных шагов для старта разработки]

Пиши ёмко, конкретно, без воды. Формат оптимизирован для Claude Code."""

BACK_KB = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="↩️ Изменить предыдущий", callback_data="tz_back")]
])

STEP_QUESTIONS = [
    ("goal", "📝 <b>Шаг 1/5.</b> Опиши основную цель продукта (1–2 предложения).\n\n<i>Например: Телеграм-бот для напоминаний пить воду каждый час.</i>"),
    ("audience", "👥 <b>Шаг 2/5.</b> Кто целевая аудитория?\n\n<i>Например: офисные работники 25–40 лет, которые забывают пить воду.</i>"),
    ("features", "⚙️ <b>Шаг 3/5.</b> Перечисли ключевые функции через запятую.\n\n<i>Например: напоминания по расписанию, статистика за день, настройка интервала.</i>"),
    ("constraints", "🔧 <b>Шаг 4/5.</b> Технические ограничения (стек, API, бюджет).\n\n<i>Можешь написать «нет ограничений» или пропустить, нажав кнопку ниже.</i>"),
    ("result", "🎯 <b>Шаг 5/5.</b> Желаемый результат?\n\n<i>Например: MVP телеграм-бот, рабочий прототип, полноценный продукт.</i>"),
]

SKIP_KB = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="⏭️ Пропустить", callback_data="tz_skip")],
    [InlineKeyboardButton(text="↩️ Изменить предыдущий", callback_data="tz_back")],
])

STATE_ORDER = ["goal", "audience", "features", "constraints", "result"]
STATE_MAP = {
    "goal": TZStates.goal,
    "audience": TZStates.audience,
    "features": TZStates.features,
    "constraints": TZStates.constraints,
    "result": TZStates.result,
}


def _get_kb(step_key: str) -> InlineKeyboardMarkup:
    if step_key == "constraints":
        return SKIP_KB
    return BACK_KB if step_key != "goal" else InlineKeyboardMarkup(inline_keyboard=[])


async def _start_tz(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(TZStates.goal)
    _, question = STEP_QUESTIONS[0]
    await message.answer(question, parse_mode="HTML")


@router.message(F.text == "📝 Создать ТЗ")
async def btn_create_tz(message: Message, state: FSMContext) -> None:
    await _start_tz(message, state)


@router.message(Command("newproject"))
async def cmd_newproject(message: Message, state: FSMContext) -> None:
    await _start_tz(message, state)


async def _ask_step(message: Message, state: FSMContext, step_index: int) -> None:
    key, question = STEP_QUESTIONS[step_index]
    next_state = STATE_MAP[key]
    await state.set_state(next_state)
    kb = _get_kb(key)
    await message.answer(question, parse_mode="HTML", reply_markup=kb if kb.inline_keyboard else None)


@router.message(TZStates.goal, F.text)
async def step_goal(message: Message, state: FSMContext) -> None:
    await state.update_data(goal=message.text)
    await _ask_step(message, state, 1)


@router.message(TZStates.audience, F.text)
async def step_audience(message: Message, state: FSMContext) -> None:
    await state.update_data(audience=message.text)
    await _ask_step(message, state, 2)


@router.message(TZStates.features, F.text)
async def step_features(message: Message, state: FSMContext) -> None:
    await state.update_data(features=message.text)
    await _ask_step(message, state, 3)


@router.message(TZStates.constraints, F.text)
async def step_constraints(message: Message, state: FSMContext) -> None:
    await state.update_data(constraints=message.text)
    await _ask_step(message, state, 4)


@router.callback_query(TZStates.constraints, F.data == "tz_skip")
async def skip_constraints(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.update_data(constraints="Нет ограничений")
    await _ask_step(callback.message, state, 4)


@router.message(TZStates.result, F.text)
async def step_result(message: Message, state: FSMContext) -> None:
    await state.update_data(result=message.text)
    await _generate_tz(message, state)


@router.callback_query(F.data == "tz_back")
async def go_back(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    current = await state.get_state()
    current_key = current.split(":")[-1] if current else "goal"
    idx = STATE_ORDER.index(current_key) if current_key in STATE_ORDER else 0
    prev_idx = max(0, idx - 1)
    await _ask_step(callback.message, state, prev_idx)


async def _generate_tz(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.set_state(TZStates.generating)

    if not rate_limiter.is_allowed(message.from_user.id):
        await state.clear()
        await message.answer("⚠️ Слишком много запросов. Подожди минуту и попробуй снова.", reply_markup=MAIN_MENU)
        return

    thinking = await message.answer("✍️ Генерирую ТЗ... Обычно это занимает 10–30 секунд.")

    user_summary = (
        f"Цель: {data.get('goal', '')}\n"
        f"Аудитория: {data.get('audience', '')}\n"
        f"Функции: {data.get('features', '')}\n"
        f"Ограничения: {data.get('constraints', 'нет')}\n"
        f"Результат: {data.get('result', '')}"
    )

    messages = [
        {"role": "system", "content": TZ_SYSTEM_PROMPT},
        {"role": "user", "content": f"Составь ТЗ по следующим данным:\n\n{user_summary}"},
    ]

    try:
        tz_content = await openrouter.generate(messages, max_tokens=3000, temperature=0.6)
        title = data.get("goal", "Без названия")[:80]
        await save_tz(message.from_user.id, title, tz_content)
        await log_generation(message.from_user.id, "tz", openrouter._text_headers.get("model", "default"), True)
    except Exception as e:
        log.error("TZ generation failed: %s", e)
        await log_generation(message.from_user.id, "tz", "unknown", False)
        await thinking.delete()
        await state.clear()
        await message.answer("❌ Сервис перегружен, попробуй через минуту.", reply_markup=MAIN_MENU)
        return

    await thinking.delete()
    await state.clear()

    await message.answer("✅ <b>ТЗ готово!</b> Скопируй текст ниже и вставь в Claude Code:", parse_mode="HTML")

    # Send TZ as plain text in a separate message for easy copy
    if len(tz_content) > 4000:
        # Split long TZ into chunks
        for i in range(0, len(tz_content), 4000):
            await message.answer(tz_content[i:i+4000])
    else:
        await message.answer(tz_content)

    repeat_kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔄 Создать ещё", callback_data="tz_new"),
            InlineKeyboardButton(text="📜 История ТЗ", callback_data="show_history"),
        ]
    ])
    await message.answer("Что дальше?", reply_markup=repeat_kb)


@router.callback_query(F.data == "tz_new")
async def tz_new(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await _start_tz(callback.message, state)


# Catch non-text messages in FSM states
@router.message(TZStates.goal)
@router.message(TZStates.audience)
@router.message(TZStates.features)
@router.message(TZStates.constraints)
@router.message(TZStates.result)
async def wrong_input_in_tz(message: Message) -> None:
    await message.answer("✏️ Пожалуйста, отвечай текстом. Для отмены введи /cancel")
