import asyncio
import hashlib
import random
import aiosqlite
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from telethon import TelegramClient
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.contacts import SearchRequest


BOT_TOKEN = "ВАШ_ТОКЕН_БОТА"
API_ID = 123456
API_HASH = "ВАШ_API_HASH"
SESSION_NAME = "user_session"
ADMIN_ID = 123456789
WATERMARK = "made by @G1raYxDarkness"
_WM_DIGEST = "e12687e6cb74679fa20e435975df407d1f6f51b77cc30f027d6235b2a9d224f1"


def verify_watermark() -> str:
    if not isinstance(WATERMARK, str):
        raise RuntimeError("Invalid configuration")
    digest = hashlib.sha256(WATERMARK.encode("utf-8")).hexdigest()
    if digest != _WM_DIGEST:
        raise RuntimeError("Invalid configuration")
    return WATERMARK


class CampaignStates(StatesGroup):
    waiting_query = State()
    waiting_text = State()


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Поиск чатов", callback_data="menu:find"),
                InlineKeyboardButton(text="Запустить рассылку", callback_data="menu:send"),
            ],
            [
                InlineKeyboardButton(text="Статистика и база", callback_data="menu:stats"),
                InlineKeyboardButton(text="Очистить базу", callback_data="menu:clear_confirm"),
            ],
        ]
    )


def cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Отмена", callback_data="menu:main")],
        ]
    )


def confirm_clear_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Да, очистить", callback_data="menu:clear_yes"),
                InlineKeyboardButton(text="Назад", callback_data="menu:main"),
            ],
        ]
    )


def back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="В главное меню", callback_data="menu:main")],
        ]
    )


class Storage:
    def __init__(self, db_path: str = "chats.db"):
        self.db_path = db_path

    async def init(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS chats (
                    chat_id INTEGER PRIMARY KEY,
                    title TEXT,
                    username TEXT,
                    joined INTEGER DEFAULT 0,
                    sent INTEGER DEFAULT 0
                )
                """
            )
            await db.commit()

    async def add_chat(self, chat_id: int, title: str, username: str | None):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR IGNORE INTO chats (chat_id, title, username)
                VALUES (?, ?, ?)
                """,
                (chat_id, title, username),
            )
            await db.commit()

    async def mark_joined(self, chat_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE chats SET joined = 1 WHERE chat_id = ?",
                (chat_id,),
            )
            await db.commit()

    async def mark_sent(self, chat_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE chats SET sent = 1 WHERE chat_id = ?",
                (chat_id,),
            )
            await db.commit()

    async def get_unsent_chats(self):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT chat_id, title, joined FROM chats WHERE sent = 0"
            )
            return await cursor.fetchall()

    async def get_stats(self):
        async with aiosqlite.connect(self.db_path) as db:
            cur_total = await db.execute("SELECT COUNT(*) FROM chats")
            total = (await cur_total.fetchone())[0]

            cur_joined = await db.execute("SELECT COUNT(*) FROM chats WHERE joined = 1")
            joined = (await cur_joined.fetchone())[0]

            cur_sent = await db.execute("SELECT COUNT(*) FROM chats WHERE sent = 1")
            sent = (await cur_sent.fetchone())[0]

            cur_recent = await db.execute(
                "SELECT title, joined, sent FROM chats ORDER BY rowid DESC LIMIT 10"
            )
            recent = await cur_recent.fetchall()

            return total, joined, sent, recent

    async def clear_chats(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM chats")
            await db.commit()


class TelethonWorker:
    def __init__(self, client: TelegramClient, storage: Storage):
        self.client = client
        self.storage = storage

    async def start(self):
        verify_watermark()
        await self.client.start()

    async def find_chats(self, query: str, limit: int = 20) -> int:
        verify_watermark()
        result = await self.client(SearchRequest(q=query, limit=limit))
        found = 0
        for chat in result.chats:
            if getattr(chat, "megagroup", False) or getattr(chat, "broadcast", False) is False:
                chat_id = int(f"-100{chat.id}") if getattr(chat, "megagroup", False) else -chat.id
                title = getattr(chat, "title", "Без названия")
                username = getattr(chat, "username", None)
                await self.storage.add_chat(chat_id, title, username)
                found += 1
        return found

    async def broadcast(self, text: str, bot: Bot, admin_id: int):
        wm = verify_watermark()
        targets = await self.storage.get_unsent_chats()
        payload = f"{text}\n\n{wm}"
        sent_count = 0

        for chat_id, title, joined in targets:
            verify_watermark()
            try:
                entity = await self.client.get_entity(chat_id)
                if not joined:
                    await self.client(JoinChannelRequest(entity))
                    await self.storage.mark_joined(chat_id)
                    await asyncio.sleep(random.uniform(5, 10))

                await self.client.send_message(entity, payload)
                await self.storage.mark_sent(chat_id)
                sent_count += 1
                await asyncio.sleep(random.uniform(12, 25))
            except Exception as exc:
                await bot.send_message(
                    admin_id,
                    f"Ошибка в чате {title} ({chat_id}): {exc}\n\n{wm}",
                    reply_markup=back_kb(),
                )
                await asyncio.sleep(random.uniform(5, 10))

        await bot.send_message(
            admin_id,
            f"Рассылка завершена. Отправлено в чатов: {sent_count}\n\n{wm}",
            reply_markup=main_menu_kb(),
        )


router = Router()


async def build_menu_text(storage: Storage) -> str:
    wm = verify_watermark()
    total, joined, sent, _ = await storage.get_stats()
    return (
        "Панель управления\n\n"
        f"Всего чатов в базе: {total}\n"
        f"Вступили: {joined}\n"
        f"Отправлено: {sent}\n\n"
        f"{wm}"
    )


@router.message(CommandStart(), F.from_user.id == ADMIN_ID)
async def cmd_start(message: Message, state: FSMContext, storage: Storage):
    await state.clear()
    await message.answer(await build_menu_text(storage), reply_markup=main_menu_kb())


@router.callback_query(F.data == "menu:main", F.from_user.id == ADMIN_ID)
async def cb_main_menu(callback: CallbackQuery, state: FSMContext, storage: Storage):
    await state.clear()
    await callback.message.edit_text(
        await build_menu_text(storage),
        reply_markup=main_menu_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:find", F.from_user.id == ADMIN_ID)
async def cb_ask_query(callback: CallbackQuery, state: FSMContext):
    wm = verify_watermark()
    await state.set_state(CampaignStates.waiting_query)
    await callback.message.edit_text(
        f"Введите ключевое слово или тему для поиска:\n\n{wm}",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


@router.message(CampaignStates.waiting_query, F.from_user.id == ADMIN_ID)
async def run_find(
    message: Message,
    state: FSMContext,
    worker: TelethonWorker,
    storage: Storage,
):
    await state.clear()
    query = (message.text or "").strip()
    count = await worker.find_chats(query)
    await message.answer(
        f"По запросу «{query}» добавлено чатов: {count}\n\n{await build_menu_text(storage)}",
        reply_markup=main_menu_kb(),
    )


@router.callback_query(F.data == "menu:send", F.from_user.id == ADMIN_ID)
async def cb_ask_text(callback: CallbackQuery, state: FSMContext, storage: Storage):
    wm = verify_watermark()
    unsent = await storage.get_unsent_chats()
    if not unsent:
        await callback.message.edit_text(
            f"Нет чатов для рассылки.\n\n{wm}",
            reply_markup=back_kb(),
        )
        await callback.answer()
        return

    await state.set_state(CampaignStates.waiting_text)
    await callback.message.edit_text(
        f"Чатов в очереди: {len(unsent)}\nВведите текст рассылки:\n\n{wm}",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


@router.message(CampaignStates.waiting_text, F.from_user.id == ADMIN_ID)
async def run_send(
    message: Message,
    state: FSMContext,
    worker: TelethonWorker,
    bot: Bot,
):
    wm = verify_watermark()
    await state.clear()
    text = message.text or ""
    await message.answer(
        f"Рассылка запущена в фоне.\n\n{wm}",
        reply_markup=main_menu_kb(),
    )
    asyncio.create_task(worker.broadcast(text, bot, ADMIN_ID))


@router.callback_query(F.data == "menu:stats", F.from_user.id == ADMIN_ID)
async def cb_stats(callback: CallbackQuery, storage: Storage):
    wm = verify_watermark()
    total, joined, sent, recent = await storage.get_stats()
    lines = ["Последние чаты в базе:"]
    if recent:
        for title, is_joined, is_sent in recent:
            status = "отправлено" if is_sent else ("вступил" if is_joined else "в очереди")
            lines.append(f"• {title} — {status}")
    else:
        lines.append("Список пуст")

    body = "\n".join(lines)
    text = (
        "Статистика и база\n\n"
        f"Всего: {total}\n"
        f"Вступили: {joined}\n"
        f"Отправлено: {sent}\n\n"
        f"{body}\n\n"
        f"{wm}"
    )
    await callback.message.edit_text(text, reply_markup=back_kb())
    await callback.answer()


@router.callback_query(F.data == "menu:clear_confirm", F.from_user.id == ADMIN_ID)
async def cb_clear_confirm(callback: CallbackQuery):
    wm = verify_watermark()
    await callback.message.edit_text(
        f"Удалить все записи из базы чатов?\n\n{wm}",
        reply_markup=confirm_clear_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:clear_yes", F.from_user.id == ADMIN_ID)
async def cb_clear_yes(callback: CallbackQuery, storage: Storage):
    await storage.clear_chats()
    await callback.message.edit_text(
        f"База очищена.\n\n{await build_menu_text(storage)}",
        reply_markup=main_menu_kb(),
    )
    await callback.answer()


async def main():
    verify_watermark()
    storage = Storage()
    await storage.init()

    user_client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    worker = TelethonWorker(user_client, storage)
    await worker.start()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    dp["worker"] = worker
    dp["storage"] = storage

    try:
        await dp.start_polling(bot)
    finally:
        await user_client.disconnect()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
