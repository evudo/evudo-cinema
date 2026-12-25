import html
import json
import logging
import os
import re
import signal
import sys
import threading
import time
from pathlib import Path

import telebot
from telebot.apihelper import ApiTelegramException
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup

# ==========================================
# Logging
# ==========================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# ==========================================
# Configuration
# ==========================================
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN missing! Add it in environment variables / GitHub Secrets.")

# EVUDO Vault Private Channel ID (t.me/c/3901198550/...)
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "-1003901198550"))

WEB_URL = os.getenv("WEB_URL", "https://evudo.github.io/evudo-cinema/").strip()

# Auto-delete sent files after 24 hours (Telegram allows bot delete up to 48h)
AUTO_DELETE_SECONDS = int(os.getenv("AUTO_DELETE_SECONDS", str(24 * 60 * 60)))
DELETE_QUEUE_FILE = Path(os.getenv("DELETE_QUEUE_FILE", "pending_deletes.json"))

# Optional allowlist for generic movie_<id> payloads (set e.g. {75, 81, 84} to restrict)
ALLOWED_MOVIE_IDS = None

# Himanthara HD message ID mapping: Ep 1 -> 32, Ep 2 -> 33 ... Ep 16 -> 47
HIM_EP_MIN = 1
HIM_EP_MAX = 16
HIM_MSG_OFFSET = 31

# Threaded mode prevents one slow copy_message from freezing the bot for other users
bot = telebot.TeleBot(BOT_TOKEN, threaded=True, num_threads=4)

# ==========================================
# Persistent 24h Auto-Delete Queue
# ==========================================
_delete_lock = threading.Lock()
_stop_event = threading.Event()


def _load_delete_queue():
    if not DELETE_QUEUE_FILE.exists():
        return []
    try:
        data = json.loads(DELETE_QUEUE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception as e:
        logger.error("Failed to read %s: %s", DELETE_QUEUE_FILE, e)
        return []


def _save_delete_queue(items):
    try:
        tmp = DELETE_QUEUE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(items), encoding="utf-8")
        tmp.replace(DELETE_QUEUE_FILE)
    except Exception as e:
        logger.error("Failed to save %s: %s", DELETE_QUEUE_FILE, e)


def schedule_auto_delete(chat_id, message_ids, delay=AUTO_DELETE_SECONDS):
    if delay <= 0:
        return
    delete_at = time.time() + delay
    with _delete_lock:
        items = _load_delete_queue()
        for mid in message_ids:
            if mid:
                items.append({"chat_id": chat_id, "message_id": mid, "delete_at": delete_at})
        _save_delete_queue(items)


def _auto_delete_worker():
    while not _stop_event.wait(30):
        now = time.time()
        with _delete_lock:
            items = _load_delete_queue()
            if not items:
                continue
            due = [it for it in items if it.get("delete_at", 0) <= now]
            remaining = [it for it in items if it.get("delete_at", 0) > now]
            if due:
                _save_delete_queue(remaining)

        for it in due:
            try:
                bot.delete_message(it["chat_id"], it["message_id"])
                logger.info("Auto-deleted msg %s in chat %s", it["message_id"], it["chat_id"])
            except ApiTelegramException as e:
                desc = (e.description or "").lower()
                # Already deleted / too old / user blocked -> ignore cleanly
                if not any(k in desc for k in ("not found", "can't be deleted", "blocked", "chat not found")):
                    logger.warning("Auto-delete API error for msg %s: %s", it["message_id"], e.description)
            except Exception as e:
                logger.warning("Auto-delete error for msg %s: %s", it["message_id"], e)


# ==========================================
# Keyboards & Helpers
# ==========================================
def build_start_markup():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎭 Himanthara HD (Ep 1–16)", callback_data="menu_himanthara")],
        [InlineKeyboardButton("👑 The Remarried Empress", callback_data="empress_105")],
        [InlineKeyboardButton("🌐 වෙබ් අඩවියට යන්න", url=WEB_URL)],
    ])


START_TEXT = (
    "👋 ආයුබෝවන්! <b>EVUDO Cinema</b> වෙත සාදරයෙන් පිළිගනිමු.\n\n"
    "🔍 ඔයාට අවශ්‍ය ඩ්‍රාමා/චිත්‍රපටය පහත මෙනුවෙන් තෝරන්න."
)


def safe_send_message(chat_id, text, **kwargs):
    try:
        return bot.send_message(chat_id, text, **kwargs)
    except ApiTelegramException as e:
        desc = (e.description or "").lower()
        if "blocked" in desc or "deactivated" in desc or "chat not found" in desc:
            logger.info("Cannot message chat %s: %s", chat_id, e.description)
            return None
        logger.error("send_message error for chat %s: %s", chat_id, e.description)
        return None
    except Exception as e:
        logger.error("Unexpected send_message error for chat %s: %s", chat_id, e)
        return None


def safe_edit_message(chat_id, message_id, text, reply_markup=None, parse_mode=None):
    try:
        return bot.edit_message_text(
            text,
            chat_id=chat_id,
            message_id=message_id,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
        )
    except ApiTelegramException as e:
        desc = (e.description or "").lower()
        if "message is not modified" in desc:
            return None
        if any(k in desc for k in ("message to edit not found", "message can't be edited", "there is no text")):
            return safe_send_message(chat_id, text, reply_markup=reply_markup, parse_mode=parse_mode)
        logger.error("edit_message_text error: %s", e.description)
        return None
    except Exception as e:
        logger.error("Unexpected edit_message_text error: %s", e)
        return None


# ==========================================
# File ID Mapping (Himanthara HD Only: Ep 1-16)
# Ep 1 -> 32, Ep 2 -> 33 ... Ep 16 -> 47 (ep + 31)
# ==========================================
_HIM_RE = re.compile(r"^(?:himanthara|him)_ep_?(\d{1,2})(?:_hd)?$")
_MOVIE_RE = re.compile(r"^movie_(\d+)$")


def get_file_info(payload):
    if not payload or not isinstance(payload, str):
        return None, None
    payload = payload.strip()

    m_him = _HIM_RE.match(payload)
    if m_him:
        ep_num = int(m_him.group(1))
        if HIM_EP_MIN <= ep_num <= HIM_EP_MAX:
            return ep_num + HIM_MSG_OFFSET, f"Himanthara EP {ep_num:02d} (HD)"
        return None, None

    if payload == "empress_105":
        return 105, "The Remarried Empress"

    m_mov = _MOVIE_RE.match(payload)
    if m_mov:
        msg_id = int(m_mov.group(1))
        if msg_id <= 0:
            return None, None
        if ALLOWED_MOVIE_IDS is not None and msg_id not in ALLOWED_MOVIE_IDS:
            return None, None
        return msg_id, f"Movie {msg_id}"

    return None, None


def _copy_with_retry(chat_id, file_id, max_retries=2):
    for attempt in range(max_retries + 1):
        try:
            return bot.copy_message(
                chat_id=chat_id,
                from_chat_id=CHANNEL_ID,
                message_id=file_id,
            )
        except ApiTelegramException as e:
            if e.error_code == 429 and attempt < max_retries:
                retry_after = 3
                if isinstance(e.result_json, dict):
                    retry_after = int(e.result_json.get("parameters", {}).get("retry_after", 3))
                wait_s = min(max(retry_after, 1), 15)
                logger.warning("Rate limited (429). Retrying copy_message in %ss...", wait_s)
                time.sleep(wait_s)
                continue
            raise


def send_movie_file(chat_id, payload):
    file_id, file_name = get_file_info(payload)
    if not file_id:
        safe_send_message(chat_id, "❌ ඔයා ඉල්ලපු ෆයිල් එක හමු නොවුණි.")
        return

    safe_name = html.escape(file_name)
    try:
        copied = _copy_with_retry(chat_id, file_id)
        notice = safe_send_message(
            chat_id,
            f"🎉 <b>{safe_name}</b> ෆයිල් එක උඩ එවලා තියෙනවා!\n\n"
            f"⚠️ පැය 24කින් මැකී යනු ඇත.\n"
            f"🌐 <a href='{html.escape(WEB_URL, quote=True)}'>EVUDO Cinema</a>",
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        copied_mid = getattr(copied, "message_id", None)
        notice_mid = getattr(notice, "message_id", None)
        schedule_auto_delete(chat_id, [copied_mid, notice_mid])
        logger.info("Copied msg %s to %s", file_id, chat_id)
    except ApiTelegramException as e:
        err = e.description or str(e)
        low = err.lower()
        logger.error("copy_message API error (msg=%s, chat=%s): %s", file_id, chat_id, err)
        if any(k in low for k in ("blocked", "deactivated")):
            return
        if any(k in low for k in ("not enough rights", "chat not found", "bot is not a member", "kicked")):
            safe_send_message(
                chat_id,
                "❌ <b>Bot එකට Channel එකේ අවසර නැහැ!</b>\n\n"
                "1. EVUDO Vault චැනල් එකට ගිහින් Bot ව Admin කරන්න.\n"
                "2. 'Post messages' අවසරය දෙන්න.\n"
                "3. ආයෙත් උත්සාහ කරන්න.",
                parse_mode="HTML",
            )
        elif any(k in low for k in ("message to copy not found", "message_id_invalid", "not found")):
            safe_send_message(
                chat_id,
                f"❌ <b>{safe_name}</b> ෆයිල් එක චැනල් එකෙන් හමු නොවුණි. (Message ID: {file_id})",
                parse_mode="HTML",
            )
        elif e.error_code == 429:
            safe_send_message(chat_id, "⏳ දැනට ගොඩක් requests එනවා. තත්පර කිහිපයකින් ආයෙත් උත්සාහ කරන්න.")
        else:
            safe_send_message(chat_id, "❌ ෆයිල් එක එවන්න බැරි වුණා. ටිකකින් ආයෙත් උත්සාහ කරන්න.")
    except Exception as e:
        logger.error("Unexpected copy_message error (msg=%s, chat=%s): %s", file_id, chat_id, e)
        safe_send_message(chat_id, "❌ ෆයිල් එක එවන්න බැරි වුණා. ටිකකින් ආයෙත් උත්සාහ කරන්න.")


# ==========================================
# /start
# ==========================================
@bot.message_handler(commands=["start"])
def handle_start(message):
    text = message.text or ""
    parts = text.split(maxsplit=1)
    payload = parts[1].strip() if len(parts) > 1 else None

    if payload:
        send_movie_file(message.chat.id, payload)
        return

    safe_send_message(
        message.chat.id,
        START_TEXT,
        reply_markup=build_start_markup(),
        parse_mode="HTML",
    )


# ==========================================
# Callbacks
# ==========================================
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    if not call.message or not call.data:
        return

    data = call.data.strip()
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    if data == "back_start":
        safe_edit_message(
            chat_id,
            msg_id,
            START_TEXT,
            reply_markup=build_start_markup(),
            parse_mode="HTML",
        )

    elif data == "menu_himanthara":
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("📺 Episodes 1 – 10", callback_data="him_range_1")],
            [InlineKeyboardButton("📺 Episodes 11 – 16", callback_data="him_range_2")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_start")],
        ])
        safe_edit_message(
            chat_id,
            msg_id,
            "🎬 හිමන්තරා ඩ්‍රාමා (HD) කාණ්ඩය තෝරන්න:",
            reply_markup=markup,
        )

    elif data.startswith("him_range_"):
        raw_num = data.rsplit("_", 1)[-1]
        if raw_num not in ("1", "2"):
            return
        start_ep, end_ep = (1, 10) if raw_num == "1" else (11, 16)
        keyboard, row = [], []
        for i in range(start_ep, end_ep + 1):
            row.append(InlineKeyboardButton(f"Ep {i:02d}", callback_data=f"himanthara_ep{i}_hd"))
            if len(row) == 5:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="menu_himanthara")])
        safe_edit_message(
            chat_id,
            msg_id,
            f"Episodes {start_ep} – {end_ep} (HD) තෝරන්න:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif data.startswith(("himanthara_ep", "him_ep_")):
        send_movie_file(chat_id, data)

    elif data == "empress_105":
        send_movie_file(chat_id, "empress_105")


# ==========================================
# Graceful Shutdown & Run
# ==========================================
def stop_bot(signum, frame):
    logger.info("Received signal %s, shutting down...", signum)
    _stop_event.set()
    try:
        bot.stop_polling()
    except Exception:
        pass


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop_bot)
    signal.signal(signal.SIGINT, stop_bot)

    try:
        bot.remove_webhook()
    except Exception as e:
        logger.warning("remove_webhook: %s", e)

    cleaner = threading.Thread(target=_auto_delete_worker, daemon=True)
    cleaner.start()

    logger.info("EVUDO Cinema Bot started...")
    try:
        bot.infinity_polling(timeout=20, long_polling_timeout=25, logger_level=logging.ERROR)
    except ApiTelegramException as e:
        if e.error_code == 409:
            logger.error("409 Conflict: Another bot instance is already running with the same BOT_TOKEN!")
        else:
            logger.error("Polling stopped with API error: %s", e)
        sys.exit(1)
    except Exception as e:
        logger.error("Polling stopped unexpectedly: %s", e)
        sys.exit(1)
