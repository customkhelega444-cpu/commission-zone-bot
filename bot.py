
import os
import sqlite3
import asyncio
import logging
import html
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.error import TelegramError, RetryAfter
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ChatJoinRequestHandler,
    ContextTypes,
    filters,
)

# =====================================
# CONFIGURATION
# =====================================

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "0"))

DB = str(BASE_DIR / "subscribers.db")

IMAGE_CANDIDATES = [
    "welcome.webp",
    "welcome.jpg",
    "welcome.jpeg",
    "welcome.png",
    "welcome.webp.jpg",
]

APP_LINK = "https://land.meteorxx.net/?inviteCode=ehPLed"
GROUP_LINK = "https://t.me/+UF2dYgJiQdgxYjI9"
SUPPORT_LINK = "https://t.me/Zayn_Meteorpay"
CHANNEL_LINK = "https://t.me/+I1kj99PEGVJkMzgx"

BOT_USERNAME = "CommissionZone_Bot"

# PREMIUM EMOJI IDS

LIST_EMOJI = "5321131452274847846"
ROCKET = "6235302918967269680"
MONEY = "6235459831302460476"
FIRE = "6235778118443865838"
DIAMOND = "6147524086768604985"
BOLT = "5933931304394428667"

awaiting_broadcast = set()

# =====================================
# LOGGING
# =====================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# =====================================
# IMAGE PATH
# =====================================

def get_image_path():

    for filename in IMAGE_CANDIDATES:

        path = BASE_DIR / filename

        if path.is_file():
            return path

    for path in BASE_DIR.glob("welcome.*"):

        if path.is_file():
            return path

    return None


# =====================================
# DATABASE
# =====================================

def connect():
    return sqlite3.connect(DB)


def init_db():

    with connect() as db:

        db.execute("""
        CREATE TABLE IF NOT EXISTS subscribers (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            started INTEGER DEFAULT 0,
            joined_at TEXT
        )
        """)

        db.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            total INTEGER,
            success INTEGER,
            failed INTEGER,
            duration REAL
        )
        """)


def save_user(user, started=0):

    with connect() as db:

        db.execute("""
        INSERT INTO subscribers
        (user_id, username, first_name, started, joined_at)
        VALUES (?, ?, ?, ?, ?)

        ON CONFLICT(user_id) DO UPDATE SET
        username=excluded.username,
        first_name=excluded.first_name,
        started=MAX(subscribers.started, excluded.started)
        """, (
            user.id,
            user.username or "",
            user.first_name or "",
            started,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))


async def is_admin(update):

    return (
        update.effective_user is not None
        and update.effective_user.id == ADMIN_ID
    )


# =====================================
# PREMIUM EMOJI
# =====================================

def emoji(emoji_id, fallback):

    return (
        f'<tg-emoji emoji-id="{emoji_id}">'
        f'{fallback}</tg-emoji>'
    )


# =====================================
# PREMIUM WELCOME MESSAGE
# =====================================

def welcome_message():

    rocket = emoji(ROCKET, "🚀")
    money = emoji(MONEY, "💰")
    fire = emoji(FIRE, "🔥")
    diamond = emoji(DIAMOND, "💎")
    bolt = emoji(BOLT, "⚡")
    icon = emoji(LIST_EMOJI, "🔹")

    app = html.escape(APP_LINK, quote=True)
    group = html.escape(GROUP_LINK, quote=True)
    support = html.escape(SUPPORT_LINK, quote=True)
    channel = html.escape(CHANNEL_LINK, quote=True)

    text = (
        f"{rocket} <b>METEOR PAY – BUY &amp; SELL COMMISSION APP</b> {money}\n\n"

        f"Welcome to <b>Meteor Pay!</b> {fire}\n\n"

        f"{diamond} <b>WHY CHOOSE METEOR PAY?</b>\n\n"

        f"{icon} Earn <b>5% Commission</b> on Eligible Orders.\n"
        f"{icon} Simple Buy &amp; Sell System.\n"
        f"{icon} Attractive Earning Opportunities.\n"
        f"{icon} Fast Withdrawal (As Advertised).\n"
        f"{icon} Dedicated Customer Support.\n"
        f"{icon} Easy-to-Use Platform.\n\n"

        f"{money} <b>JOIN METEOR PAY NOW!</b>\n\n"

        f"📱 <b>APP LINK:</b>\n"
        f'<a href="{app}">{app}</a>\n'
        f'<a href="{app}">{app}</a>\n'
        f'<a href="{app}">{app}</a>\n\n'

        f"👥 <b>GROUP LINK:</b>\n"
        f'<a href="{group}">{group}</a>\n\n'

        f"🎧 <b>CUSTOMER SUPPORT:</b>\n"
        f'<a href="{support}">{support}</a>\n\n'

        f"📢 <b>CHANNEL LINK:</b>\n"
        f'<a href="{channel}">{channel}</a>\n\n'

        f"{fire} Don't miss any updates!\n\n"

        f"{bolt} <b>Your Journey, Your Effort, Your Earnings!</b>"
    )

    return text


# =====================================
# GET UPDATES BUTTON
# =====================================

def welcome_keyboard():

    return InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "🔔 GET UPDATES",
                url=f"https://t.me/{BOT_USERNAME}?start=updates"
            )
        ]

    ])


# =====================================
# USER MENU
# =====================================

def user_menu():

    keyboard = [

        [
            InlineKeyboardButton(
                "📱 Download App",
                url=APP_LINK
            )
        ],

        [
            InlineKeyboardButton(
                "👥 Join Telegram Group",
                url=GROUP_LINK
            )
        ],

        [
            InlineKeyboardButton(
                "🎧 Customer Support",
                url=SUPPORT_LINK
            )
        ],

        [
            InlineKeyboardButton(
                "📢 Join Telegram Channel",
                url=CHANNEL_LINK
            )
        ]

    ]

    return InlineKeyboardMarkup(keyboard)


async def show_menu(update, context):

    await update.effective_message.reply_text(
        "🚀 Welcome to Commission Zone!\n\n"
        "Choose an option below:",
        reply_markup=user_menu()
    )


# =====================================
# START COMMAND
# =====================================

async def start(update, context):

    user = update.effective_user

    if user:
        save_user(user, started=1)

    await show_menu(update, context)


# =====================================
# AUTOMATIC JOIN REQUEST
# =====================================

async def join_request(update, context):

    req = update.chat_join_request

    if not req or req.chat.id != CHANNEL_ID:
        return

    user = req.from_user

    save_user(user, started=0)

    logger.info(
        "New join request from %s",
        user.id
    )

    chat_id = req.user_chat_id

    # SEND IMAGE + DESCRIPTION + ONE BUTTON

    try:

        if not chat_id:

            logger.warning(
                "Private chat unavailable for user %s",
                user.id
            )

        else:

            image_path = get_image_path()

            if image_path:

                logger.info(
                    "Image found: %s",
                    image_path
                )

                with open(image_path, "rb") as photo:

                    await context.bot.send_photo(
                        chat_id=chat_id,
                        photo=photo,
                        caption=welcome_message(),
                        parse_mode=ParseMode.HTML,
                        reply_markup=welcome_keyboard()
                    )

                logger.info(
                    "Welcome image sent to %s",
                    user.id
                )

            else:

                logger.error(
                    "WELCOME IMAGE NOT FOUND in %s",
                    BASE_DIR
                )

                await context.bot.send_message(
                    chat_id=chat_id,
                    text=welcome_message(),
                    parse_mode=ParseMode.HTML,
                    reply_markup=welcome_keyboard(),
                    disable_web_page_preview=True
                )

    except TelegramError as e:

        logger.error(
            "Welcome message failed for %s: %s",
            user.id,
            e
        )

    except Exception:

        logger.exception(
            "Unexpected welcome message error"
        )

    # AUTOMATIC APPROVAL

    try:

        await context.bot.approve_chat_join_request(
            chat_id=CHANNEL_ID,
            user_id=user.id
        )

        logger.info(
            "Join request approved: %s",
            user.id
        )

    except TelegramError as e:

        logger.error(
            "Approval failed for %s: %s",
            user.id,
            e
        )


# =====================================
# ADMIN STATISTICS
# =====================================

async def stats(update, context):

    if not await is_admin(update):
        return

    with connect() as db:

        total = db.execute(
            "SELECT COUNT(*) FROM subscribers"
        ).fetchone()[0]

        active = db.execute(
            "SELECT COUNT(*) FROM subscribers WHERE started=1"
        ).fetchone()[0]

        pending = db.execute(
            "SELECT COUNT(*) FROM subscribers WHERE started=0"
        ).fetchone()[0]

    await update.message.reply_text(

        "📊 COMMISSION ZONE STATISTICS\n\n"

        f"Total Recorded Users: {total}\n"
        f"Bot Started Subscribers: {active}\n"
        f"Join Request Only: {pending}"

    )


# =====================================
# BROADCAST COMMAND
# =====================================

async def broadcast(update, context):

    if not await is_admin(update):
        return

    awaiting_broadcast.add(update.effective_user.id)

    await update.message.reply_text(

        "📢 BROADCAST MODE\n\n"

        "Send any message or media:\n\n"

        "• Text\n"
        "• Photo\n"
        "• Video\n"
        "• PDF\n"
        "• ZIP\n"
        "• Document\n"
        "• Audio / Voice\n\n"

        "Use /cancel to cancel."

    )


# =====================================
# CANCEL BROADCAST
# =====================================

async def cancel(update, context):

    if not await is_admin(update):
        return

    awaiting_broadcast.discard(
        update.effective_user.id
    )

    await update.message.reply_text(
        "❌ Broadcast cancelled."
    )


# =====================================
# RECEIVE BROADCAST
# =====================================

async def receive_broadcast(update, context):

    if not await is_admin(update):
        return

    admin = update.effective_user.id

    if admin not in awaiting_broadcast:
        return

    awaiting_broadcast.discard(admin)

    with connect() as db:

        users = db.execute(
            "SELECT user_id FROM subscribers WHERE started=1"
        ).fetchall()

    user_ids = [row[0] for row in users]

    total = len(user_ids)
    success = 0
    failed = 0

    status = await update.message.reply_text(
        f"🚀 Broadcast Started!\n\nTotal: {total}"
    )

    start_time = asyncio.get_running_loop().time()

    for index, user_id in enumerate(user_ids, start=1):

        try:

            await context.bot.copy_message(
                chat_id=user_id,
                from_chat_id=update.effective_chat.id,
                message_id=update.message.message_id
            )

            success += 1

        except RetryAfter as e:

            await asyncio.sleep(
                float(e.retry_after) + 1
            )

            try:

                await context.bot.copy_message(
                    chat_id=user_id,
                    from_chat_id=update.effective_chat.id,
                    message_id=update.message.message_id
                )

                success += 1

            except TelegramError as error:

                logger.warning(
                    "Retry failed for %s: %s",
                    user_id,
                    error
                )

                failed += 1

        except TelegramError as e:

            logger.warning(
                "Broadcast failed for %s: %s",
                user_id,
                e
            )

            failed += 1

        if index % 25 == 0:

            try:

                await status.edit_text(

                    "📢 BROADCASTING...\n\n"

                    f"Progress: {index}/{total}\n"
                    f"Success: {success}\n"
                    f"Failed: {failed}"

                )

            except TelegramError:
                pass

        await asyncio.sleep(0.05)

    duration = round(
        asyncio.get_running_loop().time() - start_time,
        2
    )

    with connect() as db:

        db.execute("""
        INSERT INTO history
        (date, total, success, failed, duration)
        VALUES (?, ?, ?, ?, ?)
        """, (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            total,
            success,
            failed,
            duration
        ))

    rate = round(
        success / total * 100, 2
    ) if total else 0

    await status.edit_text(

        "✅ BROADCAST COMPLETED\n\n"

        f"👥 Total Attempted: {total}\n"
        f"✅ Successfully Sent: {success}\n"
        f"❌ Failed: {failed}\n"
        f"📈 Success Rate: {rate}%\n"
        f"⏱ Duration: {duration} seconds"

    )


# =====================================
# BROADCAST HISTORY
# =====================================

async def history(update, context):

    if not await is_admin(update):
        return

    with connect() as db:

        rows = db.execute("""
        SELECT id, date, total, success, failed, duration
        FROM history
        ORDER BY id DESC LIMIT 10
        """).fetchall()

    if not rows:

        await update.message.reply_text(
            "No broadcast history found."
        )

        return

    result = "📚 BROADCAST HISTORY\n\n"

    for row in rows:

        result += (

            f"ID: {row[0]}\n"
            f"Date: {row[1]}\n"
            f"Total: {row[2]}\n"
            f"Sent: {row[3]} | Failed: {row[4]}\n"
            f"Duration: {row[5]} sec\n\n"

        )

    await update.message.reply_text(result)


# =====================================
# OTHER USER MESSAGES
# =====================================

async def user_message(update, context):

    user = update.effective_user

    if not user or user.id == ADMIN_ID:
        return

    save_user(user, started=1)

    await show_menu(update, context)


# =====================================
# ERROR HANDLER
# =====================================

async def error_handler(update, context):

    logger.error(
        "Telegram update error: %s",
        context.error
    )


# =====================================
# MAIN
# =====================================

def main():

    if not TOKEN:
        raise ValueError(
            "BOT_TOKEN missing in .env"
        )

    if not ADMIN_ID or not CHANNEL_ID:
        raise ValueError(
            "ADMIN_ID or CHANNEL_ID missing in .env"
        )

    init_db()

    image_path = get_image_path()

    if image_path:

        logger.info(
            "WELCOME IMAGE FOUND: %s",
            image_path
        )

    else:

        logger.error(
            "WELCOME IMAGE NOT FOUND in: %s",
            BASE_DIR
        )

    app = Application.builder().token(TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CommandHandler("stats", stats)
    )

    app.add_handler(
        CommandHandler("broadcast", broadcast)
    )

    app.add_handler(
        CommandHandler("cancel", cancel)
    )

    app.add_handler(
        CommandHandler("history", history)
    )

    app.add_handler(
        ChatJoinRequestHandler(join_request)
    )

    # ADMIN BROADCAST

    app.add_handler(
        MessageHandler(
            filters.ALL & ~filters.COMMAND,
            receive_broadcast
        ),
        group=0
    )

    # USER MESSAGES

    app.add_handler(
        MessageHandler(
            filters.ALL & ~filters.COMMAND,
            user_message
        ),
        group=1
    )

    app.add_error_handler(error_handler)

    print("Commission Zone Bot Started Successfully!")

    app.run_polling(
        allowed_updates=[
            "message",
            "chat_join_request"
        ]
    )


if __name__ == "__main__":
    main()
