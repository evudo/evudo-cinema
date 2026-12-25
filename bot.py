import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
import re
import signal
import sys
import time
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN missing! Add it in GitHub Secrets.")

# ✅ EVUDO Vault Private Channel ID
CHANNEL_ID = -1003901198550
WEB_URL = "https://evudo.github.io/evudo-cinema/"

bot = telebot.TeleBot(BOT_TOKEN, threaded=False)

# ✅ ඔයා එවපු Links අනුව නිශ්චිත Mapping එක:
# Ep 1 = t.me/c/3901198550/32 ... Ep 16 = t.me/c/3901198550/47
HIM_MSG_IDS = {
    1: 32,  2: 33,  3: 34,  4: 35,
    5: 36,  6: 37,  7: 38,  8: 39,
    9: 40, 10: 41, 11: 42, 12: 43,
    13: 44, 14: 45, 15: 46, 16: 47
}


def get_file_info(payload):
    if not payload:
        return None, None
    payload = payload.strip().lower()

    # himanthara_ep1_hd / himanthara_ep01_hd / himanthara_ep16_hd
    m = re.match(r'^himanthara_ep0?(\d{1,2})(?:_hd)?$', payload)
    if m:
        ep = int(m.group(1))
        if ep in HIM_MSG_IDS:
            return HIM_MSG_IDS[ep], f"Himanthara EP {ep:02d} (HD)"

    if payload == "empress_105":
        return 105, "The Remarried Empress"

    return None, None


def send_movie_file(chat_id, payload):
    logging.info(f"Request: chat_id={chat_id} | payload={payload}")
    msg_id, title = get_file_info(payload)

    if not msg_id:
        bot.send_message(chat_id, "❌ ඔයා ඉල්ලපු Episode එක හමු නොවුණි.")
        return

    try:
        bot.copy_message(
            chat_id=chat_id,
            from_chat_id=CHANNEL_ID,
            message_id=msg_id
        )
        bot.send_message(
            chat_id,
            f"🎉 <b>{title}</b> ෆයිල් එක උඩ එවලා තියෙනවා!\n"
            f"⚠️ පැය 24කින් මැකී යනු ඇත.",
            parse_mode='HTML'
        )
        logging.info(f"SUCCESS copy msg_id={msg_id}")

    except Exception as e:
        err = str(e)
        low = err.lower()
        logging.error(f"copy_message failed: {err}")

        if "too big" in low or "file is too big" in low or "message can't be copied" in low:
            direct_url = f"https://t.me/c/3901198550/{msg_id}"
            bot.send_message(
                chat_id,
                f"⚠️ <b>{title}</b> ෆයිල් එක <b>50MB</b> ට වැඩියි නිසා Bot එකට එවන්න බැහැ.\n\n"
                f"👇 කෙලින්ම Telegram එකෙන් බලන්න:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("▶️ Open Episode in Telegram", url=direct_url)]
                ]),
                parse_mode='HTML'
            )
        elif ("not enough rights" in low or "chat not found" in low or
              "bot is not a member" in low or "message to copy not found" in low):
            bot.send_message(
                chat_id,
                "❌ <b>Bot එකට EVUDO Vault එකේ අවසර නැහැ!</b>\n\n"
                "1. EVUDO Vault චැනල් එකේ Admins වලට යන්න.\n"
                "2. <b>@EvudoCinema_bot</b> ව Admin කරන්න.\n"
                "3. Post messages + Read messages අවසර දෙන්න.",
                parse_mode='HTML'
            )
        else:
            bot.send_message(chat_id, f"❌ Error: {err}")


def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎭 Himanthara HD (Ep 1–16)", callback_data="menu_himanthara")],
        [InlineKeyboardButton("👑 The Remarried Empress", callback_data="empress_105")],
        [InlineKeyboardButton("🌐 වෙබ් අඩවියට යන්න", url=WEB_URL)]
    ])


@bot.message_handler(commands=['check'])
def handle_check(message):
    lines = []
    try:
        me = bot.get_me()
        lines.append(f"🤖 Bot: @{me.username} (ID: {me.id})")
    except Exception as e:
        lines.append(f"❌ get_me: {e}")
    try:
        chat = bot.get_chat(CHANNEL_ID)
        lines.append(f"📢 Channel: {chat.title} ({chat.id})")
    except Exception as e:
        lines.append(f"❌ get_chat: {e}")
    try:
        me = bot.get_me()
        member = bot.get_chat_member(CHANNEL_ID, me.id)
        lines.append(f"🔑 Admin Status: {member.status}")
    except Exception as e:
        lines.append(f"❌ get_chat_member: {e}")
    bot.send_message(message.chat.id, "\n".join(lines))


@bot.message_handler(commands=['start'])
def handle_start(message):
    parts = message.text.split(" ", 1)
    payload = parts[1].strip() if len(parts) > 1 else None

    if payload:
        send_movie_file(message.chat.id, payload)
        return

    bot.send_message(
        message.chat.id,
        "👋 ආයුබෝවන්! <b>EVUDO Cinema Bot</b>.\n\nEpisode එකක් තෝරන්න:",
        reply_markup=main_menu(),
        parse_mode='HTML'
    )


@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass
    if not call.message:
        return

    data = call.data
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    if data == "back_start":
        bot.edit_message_text(
            "👋 ආයුබෝවන්! <b>EVUDO Cinema Bot</b>.\n\nEpisode එකක් තෝරන්න:",
            chat_id=chat_id, message_id=msg_id,
            reply_markup=main_menu(), parse_mode='HTML'
        )
    elif data == "menu_himanthara":
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("📺 Episodes 1 – 10", callback_data="him_range_1")],
            [InlineKeyboardButton("📺 Episodes 11 – 16", callback_data="him_range_2")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_start")]
        ])
        bot.edit_message_text(
            "🎬 හිමන්තරා HD (Ep 1–16):",
            chat_id=chat_id, message_id=msg_id, reply_markup=markup
        )
    elif data.startswith("him_range_"):
        num = int(data.split("_")[-1])
        start_ep, end_ep = (1, 10) if num == 1 else (11, 16)
        keyboard, row = [], []
        for i in range(start_ep, end_ep + 1):
            row.append(InlineKeyboardButton(f"Ep {i:02d}", callback_data=f"himanthara_ep{i}_hd"))
            if len(row) == 5:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="menu_himanthara")])
        bot.edit_message_text(
            f"Episodes {start_ep} – {end_ep}:",
            chat_id=chat_id, message_id=msg_id,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    elif data.startswith("himanthara_ep") or data == "empress_105":
        send_movie_file(chat_id, data)


def stop_bot(*args):
    try:
        bot.stop_polling()
    except Exception:
        pass
    sys.exit(0)


if __name__ == '__main__':
    try:
        bot.remove_webhook()
    except Exception as e:
        logging.error(f"remove_webhook: {e}")
    signal.signal(signal.SIGTERM, stop_bot)
    signal.signal(signal.SIGINT, stop_bot)
    while True:
        try:
            bot.infinity_polling(timeout=25, long_polling_timeout=25)
        except Exception as e:
            logging.error(f"Polling crashed: {e}. Restarting...")
            time.sleep(5)
