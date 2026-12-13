<div align="center">

<a href="https://t.me/phazmalist_loader_bot">
  <img src="https://raw.githubusercontent.com/phazmalist/reels-tiktok-shorts-bot/main/loader_bot.jpg" width="140" alt="Downloader Bot Logo" style="border-radius: 28px;" />
</a>

# reels-tiktok-shorts-bot

**Telegram-бот для скачивания TikTok, Reels и YouTube Shorts с поддержкой Telegram Business API**  
*Telegram bot for downloading TikTok, Reels & YouTube Shorts with Telegram Business API support*

<br>

[![Try Bot](https://img.shields.io/badge/Telegram-@phazmalist__loader__bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/phazmalist_loader_bot)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-6750A4?style=for-the-badge&logo=telegram&logoColor=white)](https://docs.aiogram.dev/)
[![yt-dlp](https://img.shields.io/badge/yt--dlp-powered-B3261E?style=for-the-badge&logo=youtube&logoColor=white)](https://github.com/yt-dlp/yt-dlp)
[![License](https://img.shields.io/badge/License-MIT-386A20?style=for-the-badge)](LICENSE)

<br>

[![Русский](https://img.shields.io/badge/Язык-Русский-6750A4?style=for-the-badge)](#-русский)
[![English](https://img.shields.io/badge/Language-English-4F378B?style=for-the-badge)](#-english)

</div>

---

## 🇷🇺 Русский

> **Не хочешь хостить сам?**  
> Попробуй готового рабочего бота прямо сейчас: **[@phazmalist_loader_bot](https://t.me/phazmalist_loader_bot)**

### ✨ Основные возможности

- **🎬 Поддержка платформ:** `TikTok`, `Instagram Reels / Posts`, `YouTube Shorts`.
- **🧹 Чистая отправка:** бот отправляет **только видео** в лучшем качестве (H.264/AAC), без лишнего текста и подписей.
- **💼 Telegram Business API:** автоматическое подключение, режимы авто-скачивания прямо в личных переписках:
  - `❌ Выкл` — только по команде `/dv`
  - `📥 Входящие` — скачивать ссылки от собеседника
  - `📤 Исходящие` — скачивать только свои ссылки
  - `🔄 Оба` — скачивать все ссылки в диалоге
- **⚙️ Гибкие правила для чатов:**
  - `/dvignore` — добавить/убрать чат из чёрного списка (отключить авто-скачивание)
  - `/dvactive` — включить авто-скачивание для всех сообщений в группе или диалоге
- **🔐 Скрытая админ-панель (`/admin`):**
  - Строгая проверка `ADMIN_ID` на команде, всех callback-кнопках и FSM-состояниях
  - Статистика пользователей, скачиваний и активных Business-подключений
  - Изменение лимита размера файла (по умолчанию `50 МБ` — лимит Telegram Bot API)
  - Настройка прокси и проверка наличия `cookies.txt`

### 💬 Команды

| Команда | Описание |
| :--- | :--- |
| `/start`, `/business` | Запуск бота и меню настроек Telegram Business |
| `/dv <ссылка>` | Скачать видео (работает и ответом на сообщение со ссылкой) |
| `/dvignore [list \| clear]` | Управление списком игнорируемых чатов |
| `/dvactive [list \| clear]` | Управление списком активных чатов (авто-скачивание) |
| `/admin` | Панель администратора *(только для `ADMIN_ID`)* |

### 🚀 Установка и запуск

```bash
# 1. Клонировать репозиторий
git clone https://github.com/phazmalist/reels-tiktok-shorts-bot.git
cd reels-tiktok-shorts-bot

# 2. Установить зависимости
pip install -r requirements.txt

# 3. Создать .env из шаблона и указать свои данные
cp .env.example .env
# Заполните BOT_TOKEN и ADMIN_ID внутри .env

# 4. Запустить бота
python main.py
```

> **Примечание:** база данных `bot_data.db` создаётся автоматически при первом запуске. Если Instagram или TikTok требуют авторизацию, положите актуальный `cookies.txt` в корень проекта.

---

## 🇬🇧 English

> **Don't want to self-host?**  
> Try the live bot right now: **[@phazmalist_loader_bot](https://t.me/phazmalist_loader_bot)**

### ✨ Key Features

- **🎬 Supported Platforms:** `TikTok`, `Instagram Reels / Posts`, `YouTube Shorts`.
- **🧹 Clean Output:** sends **video only** in the best available quality (H.264/AAC), with no caption spam.
- **💼 Telegram Business API:** seamless connection with configurable auto-download modes in private chats:
  - `❌ Off` — manual `/dv` command only
  - `📥 Incoming` — auto-download links from other users
  - `📤 Outgoing` — auto-download only your own links
  - `🔄 Both` — auto-download all links in the conversation
- **⚙️ Per-Chat Rules:**
  - `/dvignore` — toggle ignore mode for a chat (disable auto-download)
  - `/dvactive` — enable auto-download for all messages in a group or chat
- **🔐 Secure Admin Panel (`/admin`):**
  - Strict `ADMIN_ID` filter enforced on the command, all callback buttons, and FSM states
  - User count, total downloads, and active Business connections stats
  - Dynamic file size limit configuration (default `50 MB` — Telegram Bot API limit)
  - Proxy setup and `cookies.txt` status check

### 💬 Commands

| Command | Description |
| :--- | :--- |
| `/start`, `/business` | Start the bot and open Telegram Business settings |
| `/dv <url>` | Download video (also works by replying to a message with a link) |
| `/dvignore [list \| clear]` | Manage ignored chats |
| `/dvactive [list \| clear]` | Manage active chats (auto-download enabled) |
| `/admin` | Admin panel *(restricted to `ADMIN_ID`)* |

### 🚀 Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/phazmalist/reels-tiktok-shorts-bot.git
cd reels-tiktok-shorts-bot

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create .env from example and fill in your credentials
cp .env.example .env
# Set BOT_TOKEN and ADMIN_ID inside .env

# 4. Run the bot
python main.py
```

> **Note:** `bot_data.db` is created automatically on first launch. If Instagram or TikTok require authentication, place an up-to-date `cookies.txt` file in the project root.

---

<div align="center">

[![GitHub Profile](https://img.shields.io/badge/GitHub-phazmalist-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/phazmalist)
[![Portfolio](https://img.shields.io/badge/Portfolio-archlinx.workers.dev-6750A4?style=for-the-badge&logo=googlechrome&logoColor=white)](https://phazmalist.archlinx.workers.dev/)

</div>
