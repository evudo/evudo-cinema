import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
import signal
import sys
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN missing! Add it in GitHub Secrets.")

# ✅ EVUDO Vault Private Channel ID (t.me/c/3901198550/...)
CHANNEL_ID = -1003901198550

WEB_URL = "https://evudo.github.io/evudo-cinema/"

bot = telebot.TeleBot(BOT_TOKEN, threaded=False)

# ==========================================
# ෆයිල් ID Mapping (Himanthara HD Only: Ep 1-16)
# Ep 1 -> 32, Ep 2 -> 33 ... Ep 16 -> 47 (ep + 31)
# ==========================================
def get_file_info(payload):
    try:
        if payload.startswith("himanthara_ep"):
            # උදා: himanthara_ep1_hd හෝ himanthara_ep16_hd
            ep_str = payload.replace("himanthara_ep", "").split("_")[0]
            ep_num = int(ep_str)
            if 1 <= ep_num <= 16:
                msg_id = ep_num + 31
                return msg_id, f"Himanthara EP {ep_num:02d} (HD)"
        elif payload == "empress_105":
            return 105, "The Remarried Empress"
        elif payload.startswith("movie_"):
            msg_id = int(payload.split("_")[1])
            return msg_id, f"Movie {msg_id}"
    except Exception as e:
        logging.error(f"Error parsing payload {payload}: {e}")
    return None, None

def send_movie_file(chat_id, payload):
    file_id, file_name = get_file_info(payload)
    if not file_id:
        bot.send_message(chat_id, "❌ ඔයා ඉල්ලපු ෆයිල් එක හමු නොවුණි.")
        return

    try:
        bot.copy_message(chat_id=chat_id, from_chat_id=CHANNEL_ID, message_id=file_id)
        bot.send_message(
            chat_id,
            f"🎉 <b>{file_name}</b> ෆයිල් එක උඩ එවලා තියෙනවා!\n\n"
            f"⚠️ පැය 24කින් මැකී යනු ඇත.\n"
            f"🌐 <a href='{WEB_URL}'>EVUDO Cinema</a>",
            parse_mode='HTML',
            disable_web_page_preview=True
        )
        logging.info(f"Copied msg {file_id} to {chat_id}")
    except Exception as e:
        err = str(e)
        logging.error(f"copy_message error: {err}")
        if "not enough rights" in err.lower() or "chat not found" in err.lower() or "bot is not a member" in err.lower():
            bot.send_message(
                chat_id,
                "❌ <b>Bot එකට Channel එකේ අවසර නැහැ!</b>\n\n"
                "1. EVUDO Vault චැනල් එකට ගිහින් Bot ව Admin කරන්න.\n"
                "2. 'Post messages' සහ 'Read messages' අවසර දෙන්න.\n"
                "3. ආයෙත් උත්සාහ කරන්න.",
                parse_mode='HTML'
            )
        else:
            bot.send_message(chat_id, f"❌ ෆයිල් එක එවන්න බෑ.\n(Error: {err})")

# ==========================================
# /start
# ==========================================
@bot.message_handler(commands=['start'])
def handle_start(message):
    parts = message.text.split(" ")
    payload = parts[1].strip() if len(parts) > 1 else None

    if payload:
        send_movie_file(message.chat.id, payload)
        return

    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎭 Himanthara HD (Ep 1–16)", callback_data="menu_himanthara")],
        [InlineKeyboardButton("👑 The Remarried Empress", callback_data="empress_105")],
        [InlineKeyboardButton("🌐 වෙබ් අඩවියට යන්න", url=WEB_URL)]
    ])
    bot.send_message(
        message.chat.id,
        "👋 ආයුබෝවන්! <b>EVUDO Cinema</b> වෙත සාදරයෙන් පිළිගනිමු.\n\n"
        "🔍 ඔයාට අවශ්‍ය ඩ්‍රාමා/චිත්‍රපටය පහත මෙනුවෙන් තෝරන්න.",
        reply_markup=markup,
        parse_mode='HTML'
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

    data = call.data
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    if data == "back_start":
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎭 Himanthara HD (Ep 1–16)", callback_data="menu_himanthara")],
            [InlineKeyboardButton("👑 The Remarried Empress", callback_data="empress_105")],
            [InlineKeyboardButton("🌐 වෙබ් අඩවියට යන්න", url=WEB_URL)]
        ])
        bot.edit_message_text(
            "👋 ආයුබෝවන්! <b>EVUDO Cinema</b> වෙත සාදරයෙන් පිළිගනිමු.\n\n"
            "🔍 ඔයාට අවශ්‍ය ඩ්‍රාමා/චිත්‍රපටය පහත මෙනුවෙන් තෝරන්න.",
            chat_id=chat_id, message_id=msg_id, reply_markup=markup, parse_mode='HTML'
        )

    elif data == "menu_himanthara":
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("📺 Episodes 1 – 10", callback_data="him_range_1")],
            [InlineKeyboardButton("📺 Episodes 11 – 16", callback_data="him_range_2")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_start")]
        ])
        bot.edit_message_text(
            "🎬 හිමන්තරා ඩ්‍රාමා (HD) කාණ්ඩය තෝරන්න:",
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
            f"Episodes {start_ep} – {end_ep} (HD) තෝරන්න:",
            chat_id=chat_id, message_id=msg_id, reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data.startswith("himanthara_ep"):
        # Episode එකක් එබුවම කෙලින්ම ෆයිල් එක එවනවා
        send_movie_file(chat_id, data)

    elif data == "empress_105":
        send_movie_file(chat_id, "empress_105")

# ==========================================
# Run
# ==========================================
def stop_bot(*args):
    bot.stop_polling()
    sys.exit(0)

if __name__ == '__main__':
    try:
        bot.remove_webhook()
    except Exception as e:
        logging.error(f"remove_webhook: {e}")
    signal.signal(signal.SIGTERM, stop_bot)
    signal.signal(signal.SIGINT, stop_bot)
    bot.infinity_polling(timeout=25, long_polling_timeout=25)
