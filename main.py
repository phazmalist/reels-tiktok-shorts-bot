import asyncio
import collections
import contextlib
import glob
import html
import logging
import os
import re
import shutil
import sqlite3
import tempfile
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    BusinessConnection,
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

# ================= КОНФИГУРАЦИЯ =================
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

DB_PATH = "bot_data.db"
DEFAULT_COOKIES_FILE = "cookies.txt"
MAX_LINKS_PER_MESSAGE = 3
PARALLEL_DOWNLOADS = 2
DOWNLOAD_TIMEOUT = 300

FORMAT_BEST = (
    "bv*[vcodec~='^(avc|h264)']+ba[acodec~='^(mp4a|aac)']"
    "/bv*[vcodec~='^(avc|h264)']+ba"
    "/bv*+ba/b[ext=mp4]/b"
)
FORMAT_SINGLE = "b[ext=mp4]/b"

URL_RE = re.compile(
    r"https?://(?:"
    r"(?:www\.|m\.)?youtube\.com/shorts/[\w-]{6,}"
    r"|youtu\.be/[\w-]{6,}"
    r"|(?:www\.|m\.)?instagram\.com/(?:share/)?(?:reels?|p|r)/[\w-]+"
    r"|(?:vm|vt|lite)\.tiktok\.com/[\w-]+"
    r"|(?:www\.|m\.)?tiktok\.com/(?:@[\w.\-]+/(?:video|photo)/\d+|t/[\w-]+|v/\d+|share/video/\d+)"
    r")[^\s<>\"']*",
    re.IGNORECASE,
)

# Эмодзи и шаблоны сообщений из исходного модуля
STRINGS = {
    "start": (
        "<blockquote><tg-emoji emoji-id=\"5424692575594376190\">📌</tg-emoji> "
        "<b>Скачивание Shorts, Reels и TikTok в лучшем качестве</b></blockquote>\n\n"
        "• Просто отправь ссылку в чат или используй команду <code>/dv ссылка</code>\n"
        "• Подключи бота через <b>Telegram Business</b>, чтобы включить авто-скачивание роликов прямо в личных переписках."
    ),
    "no_link": (
        "<blockquote><tg-emoji emoji-id=\"5426891160763264335\">⚠️</tg-emoji> <b>Нет ссылки!</b>\n"
        "Укажи ссылку на Shorts, Reels или TikTok или ответь командой на сообщение со ссылкой.</blockquote>"
    ),
    "processing": (
        "<blockquote><tg-emoji emoji-id=\"5345778951031658558\">💬</tg-emoji> "
        "<b>Скачиваю видео...</b></blockquote>"
    ),
    "error": (
        "<blockquote><tg-emoji emoji-id=\"5426891160763264335\">⚠️</tg-emoji> "
        "<b>Не удалось скачать:</b></blockquote>\n<blockquote expandable>{}</blockquote>"
    ),
    "yt_missing": "Не установлен <code>yt-dlp</code>. Установи: <code>pip install -U yt-dlp</code>.",
    "too_large": "Видео больше лимита ({} МБ).",
    "need_cookies": "Платформа требует вход или ограничила запросы (нужен актуальный <code>cookies.txt</code>).",
    "no_file": "Загрузка завершилась, но файл не найден.",
    "ignore_added": (
        "<blockquote><tg-emoji emoji-id=\"5260264520080695245\">🔕</tg-emoji> "
        "<b>Чат добавлен в список игнорирования!</b>\n<i>Авто-скачивание здесь отключено.</i></blockquote>"
    ),
    "ignore_removed": (
        "<blockquote><tg-emoji emoji-id=\"5260268501515377807\">📣</tg-emoji> "
        "<b>Чат удалён из списка игнорирования!</b>\n<i>Авто-скачивание снова активно.</i></blockquote>"
    ),
    "ignore_list": (
        "<blockquote><tg-emoji emoji-id=\"5424692575594376190\">📌</tg-emoji> "
        "<b>Игнорируемые чаты:</b></blockquote>\n<blockquote expandable>{}</blockquote>"
    ),
    "ignore_list_empty": (
        "<blockquote><tg-emoji emoji-id=\"5426891160763264335\">⚠️</tg-emoji> "
        "<b>Список игнорируемых чатов пуст.</b></blockquote>"
    ),
    "ignore_cleared": (
        "<blockquote><tg-emoji emoji-id=\"5260268501515377807\">📣</tg-emoji> "
        "<b>Список игнорирования очищен!</b></blockquote>"
    ),
    "active_added": (
        "<blockquote><tg-emoji emoji-id=\"5260268501515377807\">🔔</tg-emoji> "
        "<b>Чат добавлен в список активных чатов!</b>\n<i>Авто-скачивание теперь активно для всех сообщений.</i></blockquote>"
    ),
    "active_removed": (
        "<blockquote><tg-emoji emoji-id=\"5260264520080695245\">🔕</tg-emoji> "
        "<b>Чат удалён из списка активных чатов!</b>\n<i>Авто-скачивание для чужих сообщений здесь отключено.</i></blockquote>"
    ),
    "active_list": (
        "<blockquote><tg-emoji emoji-id=\"5424692575594376190\">📌</tg-emoji> "
        "<b>Активные чаты (авто-скачивание):</b></blockquote>\n<blockquote expandable>{}</blockquote>"
    ),
    "active_list_empty": (
        "<blockquote><tg-emoji emoji-id=\"5426891160763264335\">⚠️</tg-emoji> "
        "<b>Список активных чатов пуст.</b></blockquote>"
    ),
    "active_cleared": (
        "<blockquote><tg-emoji emoji-id=\"5260268501515377807\">📣</tg-emoji> "
        "<b>Список активных чатов очищен!</b></blockquote>"
    ),
}

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


# ================= БАЗА ДАННЫХ =================
class Database:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                downloads INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS business_connections (
                connection_id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                is_enabled INTEGER DEFAULT 1,
                auto_mode TEXT DEFAULT 'off' -- 'off', 'in', 'out', 'both'
            );
            CREATE TABLE IF NOT EXISTS chat_rules (
                scope_id INTEGER NOT NULL,
                chat_id INTEGER NOT NULL,
                rule_type TEXT NOT NULL, -- 'active' или 'ignore'
                PRIMARY KEY (scope_id, chat_id)
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            INSERT OR IGNORE INTO settings (key, value) VALUES ('max_size_mb', '50');
            INSERT OR IGNORE INTO settings (key, value) VALUES ('proxy', '');
            INSERT OR IGNORE INTO settings (key, value) VALUES ('cookies_file', 'cookies.txt');
            """
        )
        self.conn.commit()

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        self.conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
        self.conn.commit()

    def register_user(self, user_id: int, username: Optional[str] = None):
        self.conn.execute(
            "INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)",
            (user_id, username or ""),
        )
        if username:
            self.conn.execute("UPDATE users SET username = ? WHERE user_id = ?", (username, user_id))
        self.conn.commit()

    def inc_downloads(self, user_id: int):
        self.conn.execute("UPDATE users SET downloads = downloads + 1 WHERE user_id = ?", (user_id,))
        self.conn.commit()

    def upsert_business_connection(self, connection_id: str, user_id: int, is_enabled: bool):
        row = self.conn.execute(
            "SELECT auto_mode FROM business_connections WHERE user_id = ? LIMIT 1", (user_id,)
        ).fetchone()
        mode = row["auto_mode"] if row else "off"
        self.conn.execute(
            """
            INSERT INTO business_connections (connection_id, user_id, is_enabled, auto_mode)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(connection_id) DO UPDATE SET
                user_id = excluded.user_id,
                is_enabled = excluded.is_enabled
            """,
            (connection_id, user_id, int(is_enabled), mode),
        )
        self.conn.commit()

    def get_business_by_conn(self, connection_id: str):
        return self.conn.execute(
            "SELECT * FROM business_connections WHERE connection_id = ?", (connection_id,)
        ).fetchone()

    def get_business_by_user(self, user_id: int):
        return self.conn.execute(
            "SELECT * FROM business_connections WHERE user_id = ? ORDER BY is_enabled DESC LIMIT 1",
            (user_id,),
        ).fetchone()

    def set_business_mode(self, user_id: int, mode: str):
        self.conn.execute(
            "UPDATE business_connections SET auto_mode = ? WHERE user_id = ?",
            (mode, user_id),
        )
        self.conn.commit()

    def get_chat_rule(self, scope_id: int, chat_id: int) -> Optional[str]:
        row = self.conn.execute(
            "SELECT rule_type FROM chat_rules WHERE scope_id = ? AND chat_id = ?",
            (scope_id, chat_id),
        ).fetchone()
        return row["rule_type"] if row else None

    def toggle_chat_rule(self, scope_id: int, chat_id: int, rule_type: str) -> bool:
        current = self.get_chat_rule(scope_id, chat_id)
        if current == rule_type:
            self.conn.execute("DELETE FROM chat_rules WHERE scope_id = ? AND chat_id = ?", (scope_id, chat_id))
            self.conn.commit()
            return False
        self.conn.execute(
            "INSERT OR REPLACE INTO chat_rules (scope_id, chat_id, rule_type) VALUES (?, ?, ?)",
            (scope_id, chat_id, rule_type),
        )
        self.conn.commit()
        return True

    def list_chat_rules(self, scope_id: int, rule_type: str) -> list[int]:
        rows = self.conn.execute(
            "SELECT chat_id FROM chat_rules WHERE scope_id = ? AND rule_type = ?",
            (scope_id, rule_type),
        ).fetchall()
        return [r["chat_id"] for r in rows]

    def clear_chat_rules(self, scope_id: int, rule_type: str):
        self.conn.execute(
            "DELETE FROM chat_rules WHERE scope_id = ? AND rule_type = ?",
            (scope_id, rule_type),
        )
        self.conn.commit()

    def get_stats(self) -> dict:
        users = self.conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
        downloads = self.conn.execute("SELECT COALESCE(SUM(downloads), 0) as s FROM users").fetchone()["s"]
        biz = self.conn.execute("SELECT COUNT(*) as c FROM business_connections WHERE is_enabled = 1").fetchone()["c"]
        return {"users": users, "downloads": downloads, "biz": biz}


db = Database(DB_PATH)
download_sem = asyncio.Semaphore(PARALLEL_DOWNLOADS)
processed_ids: collections.OrderedDict = collections.OrderedDict()


# ================= ЗАГРУЗЧИК (YT-DLP) =================
def extract_urls(text: str) -> list[str]:
    seen, out = set(), []
    for m in URL_RE.finditer(text or ""):
        u = m.group(0).rstrip(".,);]!?>'\"")
        u = re.sub(r"instagram\.com/share/(?:reels?|r)/", "instagram.com/reel/", u, flags=re.IGNORECASE)
        u = re.sub(r"instagram\.com/share/p/", "instagram.com/p/", u, flags=re.IGNORECASE)
        key = u.split("?")[0].rstrip("/").lower()
        if key not in seen:
            seen.add(key)
            out.append(u)
    return out


def format_error(err: Exception) -> str:
    msg = str(err)
    low = msg.lower()
    max_mb = db.get_setting("max_size_mb", "50")
    if msg == "YTDLP_MISSING":
        return STRINGS["yt_missing"]
    if msg.startswith("TOO_LARGE") or "larger than max-filesize" in low or "max-filesize" in low:
        return STRINGS["too_large"].format(max_mb)
    if msg == "NO_FILE":
        return STRINGS["no_file"]
    if "blocked from accessing this post" in low or "10204" in low:
        return "TikTok заблокировал запрос по IP (код 10204 / региональное ограничение)."
    if any(w in low for w in ("login", "cookies", "rate-limit", "rate limit", "empty media", "private", "sign in")):
        return STRINGS["need_cookies"] + f"\n\n<code>{html.escape(msg[-300:])}</code>"
    return f"<code>{html.escape(msg[-500:])}</code>"


def download_sync(url: str, workdir: str, max_bytes: int, cookies: str, proxy: str) -> dict:
    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError("YTDLP_MISSING") from exc

    base = {
        "outtmpl": os.path.join(workdir, "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "socket_timeout": 20,
        "retries": 3,
        "fragment_retries": 3,
        "restrictfilenames": True,
        "merge_output_format": "mp4",
        "max_filesize": max_bytes,
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    }
    if cookies and os.path.isfile(cookies):
        base["cookiefile"] = cookies
    if proxy:
        base["proxy"] = proxy

    info, last_err = None, None
    for fmt in (FORMAT_BEST, FORMAT_SINGLE):
        try:
            with yt_dlp.YoutubeDL(dict(base, format=fmt)) as ydl:
                info = ydl.extract_info(url, download=True)
            break
        except yt_dlp.utils.DownloadError as exc:
            last_err = exc
            low = str(exc).lower()
            if fmt != FORMAT_SINGLE and any(w in low for w in ("ffmpeg", "merg", "format", "codec", "available")):
                continue
            raise
    if info is None:
        raise last_err or RuntimeError("NO_FILE")

    if info.get("entries"):
        info = next((e for e in info["entries"] if e), info)

    rd = (info.get("requested_downloads") or [{}])[0]
    path = rd.get("filepath") or info.get("filepath")
    if not path or not os.path.isfile(path):
        files = sorted(
            [
                f for f in glob.glob(os.path.join(workdir, "*"))
                if os.path.isfile(f) and not f.endswith((".part", ".ytdl", ".temp", ".json", ".txt"))
            ],
            key=os.path.getsize,
            reverse=True,
        )
        path = files[0] if files else None
    if not path:
        raise RuntimeError("NO_FILE")
    if os.path.getsize(path) > max_bytes:
        raise RuntimeError("TOO_LARGE")

    return {
        "path": path,
        "duration": int(info.get("duration") or 0),
        "width": int(rd.get("width") or info.get("width") or 0),
        "height": int(rd.get("height") or info.get("height") or 0),
    }


async def fetch_and_send(
    bot: Bot,
    chat_id: int,
    url: str,
    reply_to_message_id: Optional[int] = None,
    business_connection_id: Optional[str] = None,
) -> None:
    max_mb = int(db.get_setting("max_size_mb", "50"))
    max_bytes = max_mb * 1024 * 1024
    cookies = db.get_setting("cookies_file", DEFAULT_COOKIES_FILE).strip()
    proxy = db.get_setting("proxy", "").strip()

    workdir = tempfile.mkdtemp(prefix="dv_")
    try:
        async with download_sem:
            loop = asyncio.get_running_loop()
            meta = await asyncio.wait_for(
                loop.run_in_executor(None, download_sync, url, workdir, max_bytes, cookies, proxy),
                timeout=DOWNLOAD_TIMEOUT,
            )

        video_file = FSInputFile(meta["path"])
        # Отправляем ТОЛЬКО видео, без какого-либо описания/подписи
        await bot.send_video(
            chat_id=chat_id,
            video=video_file,
            duration=meta["duration"] or None,
            width=meta["width"] if meta["width"] > 0 else None,
            height=meta["height"] if meta["height"] > 0 else None,
            supports_streaming=True,
            reply_to_message_id=reply_to_message_id,
            business_connection_id=business_connection_id,
        )
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


# ================= КЛАВИАТУРЫ =================
def build_business_kb(current_mode: str) -> InlineKeyboardMarkup:
    modes = [
        ("off", "❌ Выкл"),
        ("in", "📥 Входящие"),
        ("out", "📤 Исходящие"),
        ("both", "🔄 Оба"),
    ]
    buttons = []
    for code, label in modes:
        mark = "✅ " if current_mode == code else ""
        buttons.append(InlineKeyboardButton(text=f"{mark}{label}", callback_data=f"biz_mode:{code}"))
    return InlineKeyboardMarkup(inline_keyboard=[buttons[:2], buttons[2:]])


def build_business_text(mode: str, is_connected: bool) -> str:
    mode_names = {
        "off": "Выключено",
        "in": "Только входящие сообщения",
        "out": "Только исходящие сообщения",
        "both": "Входящие и исходящие (оба)",
    }
    status = "Подключён" if is_connected else "Не подключён"
    return (
        "<blockquote><tg-emoji emoji-id=\"5424692575594376190\">📌</tg-emoji> "
        "<b>Настройки Telegram Business</b></blockquote>\n\n"
        f"• Статус подключения: <b>{status}</b>\n"
        f"• Режим авто-скачивания: <b>{mode_names.get(mode, 'Выключено')}</b>\n\n"
        "<i>В личных переписках также работают команды /dv, /dvignore и /dvactive.</i>"
    )


def build_admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📏 Лимит МБ", callback_data="adm:set_size"),
                InlineKeyboardButton(text="🌐 Прокси", callback_data="adm:set_proxy"),
            ],
            [
                InlineKeyboardButton(text="🍪 Проверить cookies.txt", callback_data="adm:check_cookies"),
                InlineKeyboardButton(text="🔄 Обновить", callback_data="adm:refresh"),
            ],
        ]
    )


def build_admin_text() -> str:
    stats = db.get_stats()
    max_mb = db.get_setting("max_size_mb", "50")
    proxy = db.get_setting("proxy", "") or "Не задан"
    cookies_path = db.get_setting("cookies_file", DEFAULT_COOKIES_FILE)
    cookies_ok = "Найден ✅" if os.path.isfile(cookies_path) else "Отсутствует ❌"
    return (
        "<blockquote><tg-emoji emoji-id=\"5424692575594376190\">📌</tg-emoji> "
        "<b>Админ-панель</b></blockquote>\n\n"
        f"• Пользователей в базе: <b>{stats['users']}</b>\n"
        f"• Активных Business-подключений: <b>{stats['biz']}</b>\n"
        f"• Всего скачано видео: <b>{stats['downloads']}</b>\n\n"
        f"• Макс. размер файла: <b>{max_mb} МБ</b>\n"
        f"• Прокси: <code>{html.escape(proxy)}</code>\n"
        f"• Файл cookies: <b>{cookies_ok}</b>"
    )


# ================= РОУТЕРЫ И ХЕНДЛЕРЫ =================
router = Router()


class AdminStates(StatesGroup):
    waiting_size = State()
    waiting_proxy = State()


# --- Старт и меню Business ---
@router.message(Command("start", "business"))
async def cmd_start(message: Message):
    if message.from_user:
        db.register_user(message.from_user.id, message.from_user.username)
        biz = db.get_business_by_user(message.from_user.id)
        if biz:
            await message.answer(
                STRINGS["start"] + "\n\n" + build_business_text(biz["auto_mode"], bool(biz["is_enabled"])),
                reply_markup=build_business_kb(biz["auto_mode"]),
            )
            return
    await message.answer(STRINGS["start"])


# --- Событие привязки/отвязки Telegram Business ---
@router.business_connection()
async def on_business_connection(event: BusinessConnection, bot: Bot):
    user_id = event.user.id
    db.register_user(user_id, event.user.username)
    db.upsert_business_connection(event.id, user_id, event.is_enabled)
    biz = db.get_business_by_user(user_id)
    mode = biz["auto_mode"] if biz else "off"

    with contextlib.suppress(Exception):
        await bot.send_message(
            chat_id=user_id,
            text=build_business_text(mode, event.is_enabled),
            reply_markup=build_business_kb(mode),
        )


@router.callback_query(F.data.startswith("biz_mode:"))
async def cb_business_mode(call: CallbackQuery):
    mode = call.data.split(":", 1)[1]
    if mode not in ("off", "in", "out", "both"):
        return
    user_id = call.from_user.id
    db.set_business_mode(user_id, mode)
    biz = db.get_business_by_user(user_id)
    is_conn = bool(biz["is_enabled"]) if biz else False
    with contextlib.suppress(Exception):
        await call.message.edit_text(
            build_business_text(mode, is_conn),
            reply_markup=build_business_kb(mode),
        )
    await call.answer("Режим обновлён")


# --- Скрытая админ-панель (строго для ADMIN_ID) ---
@router.message(Command("admin"), F.from_user.id == ADMIN_ID)
async def cmd_admin(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(build_admin_text(), reply_markup=build_admin_kb())


@router.callback_query(F.data.startswith("adm:"), F.from_user.id == ADMIN_ID)
async def cb_admin(call: CallbackQuery, state: FSMContext):
    action = call.data.split(":", 1)[1]
    if action == "refresh":
        with contextlib.suppress(Exception):
            await call.message.edit_text(build_admin_text(), reply_markup=build_admin_kb())
        await call.answer("Обновлено")
    elif action == "check_cookies":
        path = db.get_setting("cookies_file", DEFAULT_COOKIES_FILE)
        exists = os.path.isfile(path)
        await call.answer(f"Файл {path}: {'найден' if exists else 'не найден'}", show_alert=True)
    elif action == "set_size":
        await state.set_state(AdminStates.waiting_size)
        await call.message.answer("Введи новый лимит размера видео в МБ (например: <code>50</code> или <code>2000</code>):")
        await call.answer()
    elif action == "set_proxy":
        await state.set_state(AdminStates.waiting_proxy)
        await call.message.answer(
            "Введи URL прокси (например: <code>http://user:pass@ip:port</code> или <code>socks5://ip:port</code>).\n"
            "Отправь <code>-</code> чтобы очистить прокси:"
        )
        await call.answer()


@router.message(AdminStates.waiting_size, F.from_user.id == ADMIN_ID)
async def adm_save_size(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not text.isdigit() or not (10 <= int(text) <= 4000):
        await message.answer("Укажи число от 10 до 4000.")
        return
    db.set_setting("max_size_mb", text)
    await state.clear()
    await message.answer(build_admin_text(), reply_markup=build_admin_kb())


@router.message(AdminStates.waiting_proxy, F.from_user.id == ADMIN_ID)
async def adm_save_proxy(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    db.set_setting("proxy", "" if text == "-" else text)
    await state.clear()
    await message.answer(build_admin_text(), reply_markup=build_admin_kb())


# --- Команды /dv, /dvignore, /dvactive (обычные чаты и Business) ---
async def handle_dv_command(message: Message, bot: Bot, args_text: str):
    urls = extract_urls(args_text)
    if not urls and message.reply_to_message:
        reply_text = message.reply_to_message.text or message.reply_to_message.caption or ""
        urls = extract_urls(reply_text)

    if not urls:
        await message.answer(STRINGS["no_link"])
        return

    status_msg = await message.answer(STRINGS["processing"])
    reply_to = message.reply_to_message.message_id if message.reply_to_message else message.message_id
    biz_id = message.business_connection_id

    errors = []
    for url in urls[:MAX_LINKS_PER_MESSAGE]:
        try:
            await fetch_and_send(
                bot=bot,
                chat_id=message.chat.id,
                url=url,
                reply_to_message_id=reply_to,
                business_connection_id=biz_id,
            )
            if message.from_user:
                db.inc_downloads(message.from_user.id)
        except Exception as exc:
            logger.error("dv failed for %s", url, exc_info=True)
            errors.append(format_error(exc))

    if errors:
        await status_msg.edit_text(STRINGS["error"].format("\n\n".join(errors)))
    else:
        with contextlib.suppress(Exception):
            await status_msg.delete()


def get_scope_id(message: Message) -> int:
    if message.business_connection_id:
        biz = db.get_business_by_conn(message.business_connection_id)
        if biz:
            return biz["user_id"]
    return message.chat.id


async def handle_rule_command(message: Message, args_text: str, rule_type: str):
    scope_id = get_scope_id(message)
    arg = args_text.strip().lower()

    if arg in ("list", "all", "список"):
        items = db.list_chat_rules(scope_id, rule_type)
        if not items:
            await message.answer(STRINGS[f"{rule_type}_list_empty"])
            return
        icon = "⭕️" if rule_type == "ignore" else "🔘"
        lines = [f"<tg-emoji emoji-id=\"5276252411286037788\">{icon}</tg-emoji> <code>{cid}</code>" for cid in items]
        await message.answer(STRINGS[f"{rule_type}_list"].format("\n".join(lines)))
        return

    if arg in ("clear", "reset", "очистить"):
        db.clear_chat_rules(scope_id, rule_type)
        await message.answer(STRINGS[f"{rule_type}_cleared"])
        return

    added = db.toggle_chat_rule(scope_id, message.chat.id, rule_type)
    key = f"{rule_type}_added" if added else f"{rule_type}_removed"
    await message.answer(STRINGS[key])


@router.message(Command("dv"))
async def cmd_dv(message: Message, command: CommandObject, bot: Bot):
    if message.from_user:
        db.register_user(message.from_user.id, message.from_user.username)
    await handle_dv_command(message, bot, command.args or "")


@router.message(Command("dvignore"))
async def cmd_dvignore(message: Message, command: CommandObject):
    await handle_rule_command(message, command.args or "", "ignore")


@router.message(Command("dvactive"))
async def cmd_dvactive(message: Message, command: CommandObject):
    await handle_rule_command(message, command.args or "", "active")


# --- Обработка Business-сообщений (команды + авто-скачивание) ---
@router.business_message()
async def on_business_message(message: Message, bot: Bot):
    text = message.text or message.caption or ""
    if not text:
        return

    # Поддержка команд /dv, /dvignore, /dvactive внутри бизнес-переписок
    low = text.lstrip().lower()
    if low.startswith("/dvignore"):
        arg = text.lstrip()[9:].strip()
        await handle_rule_command(message, arg, "ignore")
        return
    if low.startswith("/dvactive"):
        arg = text.lstrip()[9:].strip()
        await handle_rule_command(message, arg, "active")
        return
    if low.startswith("/dv"):
        arg = text.lstrip()[3:].strip()
        await handle_dv_command(message, bot, arg)
        return

    if "http" not in text or message.via_bot:
        return

    biz = db.get_business_by_conn(message.business_connection_id)
    if not biz or not biz["is_enabled"]:
        return

    owner_id = biz["user_id"]
    mode = biz["auto_mode"]  # 'off', 'in', 'out', 'both'

    # Проверка правил конкретного диалога
    rule = db.get_chat_rule(owner_id, message.chat.id)
    if rule == "ignore":
        return

    is_own = bool(message.from_user and message.from_user.id == owner_id)

    if rule != "active":
        if mode == "off":
            return
        if mode == "in" and is_own:
            return
        if mode == "out" and not is_own:
            return

    urls = extract_urls(text)
    if not urls:
        return

    dedup_key = ("biz", message.chat.id, message.message_id)
    if dedup_key in processed_ids:
        return
    processed_ids[dedup_key] = True
    if len(processed_ids) > 1000:
        processed_ids.popitem(last=False)

    asyncio.create_task(
        run_auto_download(
            bot=bot,
            message=message,
            urls=urls,
            owner_id=owner_id,
            show_errors=is_own,
            business_connection_id=message.business_connection_id,
        )
    )


# --- Обработка обычных сообщений (ЛС и группы) ---
@router.message(F.text | F.caption)
async def on_regular_message(message: Message, bot: Bot):
    text = message.text or message.caption or ""
    if "http" not in text or text.lstrip().startswith("/") or message.via_bot:
        return

    if message.from_user:
        db.register_user(message.from_user.id, message.from_user.username)

    is_private = message.chat.type == "private"
    rule = db.get_chat_rule(message.chat.id, message.chat.id)

    if rule == "ignore":
        return
    if not is_private and rule != "active":
        return

    urls = extract_urls(text)
    if not urls:
        return

    dedup_key = ("reg", message.chat.id, message.message_id)
    if dedup_key in processed_ids:
        return
    processed_ids[dedup_key] = True
    if len(processed_ids) > 1000:
        processed_ids.popitem(last=False)

    owner_id = message.from_user.id if message.from_user else 0
    asyncio.create_task(
        run_auto_download(
            bot=bot,
            message=message,
            urls=urls,
            owner_id=owner_id,
            show_errors=is_private,
            business_connection_id=None,
        )
    )


async def run_auto_download(
    bot: Bot,
    message: Message,
    urls: list[str],
    owner_id: int,
    show_errors: bool,
    business_connection_id: Optional[str],
):
    for url in urls[:MAX_LINKS_PER_MESSAGE]:
        status_msg = None
        failed = False
        try:
            status_msg = await message.answer(STRINGS["processing"])
            await fetch_and_send(
                bot=bot,
                chat_id=message.chat.id,
                url=url,
                reply_to_message_id=message.message_id,
                business_connection_id=business_connection_id,
            )
            if owner_id:
                db.inc_downloads(owner_id)
        except Exception as exc:
            failed = True
            logger.error("auto dv failed for %s", url, exc_info=True)
            if show_errors and status_msg:
                with contextlib.suppress(Exception):
                    await status_msg.edit_text(STRINGS["error"].format(format_error(exc)))
        finally:
            if status_msg and not (failed and show_errors):
                with contextlib.suppress(Exception):
                    await status_msg.delete()


# ================= ЗАПУСК =================
async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(router)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(
        bot,
        allowed_updates=[
            "message",
            "callback_query",
            "business_connection",
            "business_message",
        ],
    )


if __name__ == "__main__":
    asyncio.run(main())