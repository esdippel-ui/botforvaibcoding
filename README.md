# VibeMaster AI

Telegram-бот — операционный центр вайб-кодера. Превращает мысли в ТЗ, ТЗ — в код и визуал, обучает работе с Claude Code.

## Возможности

| Режим | Команда | Описание |
|-------|---------|----------|
| 📝 Создать ТЗ | `/newproject` | Пошаговый опрос → готовое Markdown-ТЗ для Claude Code |
| 🎨 Визуал | `/image` | Улучшение промпта → генерация изображения через Flux/DALL-E |
| 📚 База Claude | кнопка | Интерактивная база знаний: команды, советы, лимиты |
| 🚀 Деплой | кнопка | Анализ кода → персонализированный гайд по деплою |
| 🔍 Аудит кода | `/audit` | Найдёт баги и вернёт исправленный код |
| 📜 История | `/history` | Последние 5 ТЗ |
| ⚙️ Настройки | `/setmodel` | Выбор LLM-модели для текста и изображений |

## Быстрый старт (локально)

```bash
git clone https://github.com/yourname/vibemaster-ai
cd vibemaster-ai

python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Заполни .env своими ключами

python bot.py
```

## Переменные окружения

Скопируй `.env.example` в `.env` и заполни:

| Переменная | Описание |
|-----------|----------|
| `TELEGRAM_BOT_TOKEN` | Токен от @BotFather |
| `OPENROUTER_API_KEY_TEXT` | API-ключ OpenRouter для LLM |
| `OPENROUTER_API_KEY_IMAGE` | API-ключ OpenRouter для изображений |
| `DEFAULT_TEXT_MODEL` | Модель для ТЗ (default: `anthropic/claude-3.5-sonnet`) |
| `DEFAULT_IMAGE_MODEL` | Модель для изображений (default: `fal-ai/flux-pro`) |
| `ADMIN_USER_ID` | Твой Telegram user_id для `/stats` и `/reload_kb` |
| `DB_PATH` | Путь к SQLite файлу (default: `db/vibemaster.db`) |

## Деплой на Railway

1. Загрузи код на GitHub
2. Зайди на [railway.app](https://railway.app) → New Project → Deploy from GitHub repo
3. Выбери репозиторий
4. В разделе **Variables** добавь все переменные из `.env`
5. Для сохранения данных БД: New → Volume → примонтируй к `/app/db`
6. Railway автоматически запустит бота через `Dockerfile`

> **Важно:** Добавь Railway Volume чтобы данные SQLite сохранялись между перезапусками.

## Структура проекта

```
vibemaster/
├── bot.py              # Точка входа
├── config.py           # Настройки из .env
├── handlers/           # Обработчики команд
├── fsm/                # Конечные автоматы
├── services/           # Бизнес-логика
├── middleware/         # Middleware (регистрация юзеров)
├── data/               # JSON-базы знаний и платформ
├── db/                 # SQLite база данных
└── tests/              # Тесты
```

## Разработка

```bash
# Запуск тестов
pytest tests/ --asyncio-mode=auto -v

# Линтер
ruff check .

# Автоисправление
ruff check . --fix
```
