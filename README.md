<div align="center">

# Telegram Chat Finder & Broadcaster

**Автоматический поиск тематических чатов и рассылка сообщений в Telegram с удобным управлением через inline-меню.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-3.x-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)
![Telethon](https://img.shields.io/badge/Telethon-MTProto-1E96C8?style=for-the-badge&logo=telegram&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-aiosqlite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

</div>

---

## О проекте

Инструмент объединяет **Bot API (`aiogram`)** для визуальной панели управления и **Client API (`Telethon`)** для работы от лица пользовательского аккаунта. Все действия выполняются в одном асинхронном процессе без лишних зависимостей.

### Основные возможности
- **Парсинг чатов** — поиск публичных групп и супергрупп по заданным ключевым словам.
- **Умная рассылка** — автоматическое вступление в чаты и отправка сообщений со случайными задержками.
- **Локальная база данных** — сохранение найденных чатов и статусов (`в очереди` / `вступил` / `отправлено`) в SQLite для защиты от дублей.
- **Inline-интерфейс** — полное управление, просмотр статистики и очистка базы прямо через кнопки в Telegram.

---

## Структура проекта

```text
├── bot.py              # Основной код бота и воркера Telethon
├── requirements.txt    # Список необходимых зависимостей
├── instruction.txt     # Пошаговая инструкция по запуску для пользователя
├── .gitignore          # Исключения для Git (сессии, БД, кэш)
└── README.md           # Описание проекта
```

---

## Быстрый старт

### 1. Клонирование репозитория
```bash
git clone https://github.com/G1raY/telegram-chat-broadcaster.git
cd telegram-chat-broadcaster
```

### 2. Установка зависимостей
Рекомендуется использовать виртуальное окружение:
```bash
python -m venv venv
source venv/bin/activate  # для Linux/macOS
venv\Scripts\activate     # для Windows

pip install -r requirements.txt
```

### 3. Настройка конфигурации
Откройте файл `bot.py` и укажите свои параметры в блоке настроек:

| Параметр | Описание | Где получить |
| :--- | :--- | :--- |
| `BOT_TOKEN` | Токен управляющего бота | [@BotFather](https://t.me/BotFather) |
| `API_ID` | Идентификатор приложения Telegram | [my.telegram.org](https://my.telegram.org) |
| `API_HASH` | Секретный ключ приложения | [my.telegram.org](https://my.telegram.org) |
| `ADMIN_ID` | Ваш цифровой Telegram ID | [@userinfobot](https://t.me/userinfobot) |

### 4. Запуск
```bash
python bot.py
```
> **Примечание:** При первом запуске в консоли потребуется ввести номер телефона аккаунта и код подтверждения из Telegram для создания файла сессии (`user_session.session`). После этого отправьте `/start` вашему боту.

---

## Рекомендации по безопасности
- Используйте отдельный прогретый аккаунт для рассылок, чтобы избежать ограничений со стороны Telegram.
- Не публикуйте файлы `*.session` и `chats.db` в открытом доступе (они уже добавлены в `.gitignore`).

---

<div align="center">

**made by @G1raYxDarkness**

</div>
