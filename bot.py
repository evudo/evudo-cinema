import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
import signal
import sys

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN missing! Add it in GitHub Secrets.")

CHANNEL_ID = -1003901198550
WEB_URL = "https://evudo.github.io/evudo-cinema/"
BOT_URL = "https://t.me/EvudoCinema_bot"

bot = telebot.TeleBot(BOT_TOKEN, threaded=False)

def get_file_info(payload):
    try:
        if payload.startswith("movie_"):
            msg_id = int(payload.split("_")[1])
            return msg_id, f"Diary of a Wimpy Kid {msg_id - 50:02d}"
        elif payload == "empress_105":
            return 105, "The Remarried Empress"
        elif payload.startswith("himanthara_ep"):
            parts = payload.split("_")
            ep_num = int(parts[1].replace("ep", ""))
            quality = parts[2]
            if quality == "480p":
                return (ep_num + 2), f"Himanthara EP {ep_num} (480p)"
            elif quality == "hd":
                return (ep_num + 31), f"Himanthara EP {ep_num} (HD)"
    except Exception as e:
        print(f"Error: {e}")
    return None, None

def send_movie_file(chat_id, payload):
    file_id, file_name = get_file_info(payload)
    if file_id:
        try:
            bot.copy_message(chat_id=chat_id, from_chat_id=CHANNEL_ID, message_id=file_id)
            bot.send_message(
                chat_id,
                f"🎉 <b>{file_name}</b> ෆයිල් එක උඩ එවලා තියෙනවා!\n\n⚠️ පැය 24කින් මැකී යනු ඇත.",
                parse_mode='HTML'
            )
        except Exception as e:
            bot.send_message(
                chat_id,
                f"❌ ෆයිල් එක එවන්න බෑ. බොට් චැනල් එකේ Admin ද කියලා බලන්න.\n(Error: {e})"
            )
    else:
        bot.send_message(chat_id, "❌ ඔයා ඉල්ලපු ෆයිල් එක හම්බුනේ නෑ.")

@bot.message_handler(commands=['start'])
def handle_start(message):
    payload = message.text.split(" ")[1] if len(message.text.split(" ")) > 1 else None

    if payload:
        # වෙබ් එකෙන් ?start=payload එක්ක එනකොට කෙලින්ම ෆයිල් එක යවනවා
        send_movie_file(message.chat.id, payload)
    else:
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🌐 වෙබ් අඩවියට ගොස් Download කරන්න", url=WEB_URL)],
            [InlineKeyboardButton("📢 Telegram Channel", url="https://t.me/evudocinema")]
        ])
        bot.send_message(
            message.chat.id,
            "👋 ආයුබෝවන්! <b>EVUDO Cinema</b> වෙත සාදරයෙන් පිළිගනිමු.\n\n"
            "🎬 චිත්‍රපට සහ ටෙලි නාට්‍ය බාගත කිරීමට පහත බොත්තමෙන් අපේ වෙබ් අඩවියට යන්න.",
            reply_markup=markup,
            parse_mode='HTML'
        )

@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    chat_id = call.message.chat.id
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 වෙබ් අඩවියට යන්න", url=WEB_URL)]
    ])
    bot.send_message(
        chat_id,
        "🎬 ෆිල්ම් එක බාගන්න කරුණාකර අපේ වෙබ් අඩවියට ගොස් Download බොත්තම ඔබන්න.",
        reply_markup=markup,
        parse_mode='HTML'
    )

def stop_bot(*args):
    print("Stopping bot...")
    bot.stop_polling()
    sys.exit(0)

if __name__ == '__main__':
    print("Bot is running on GitHub Actions...")
    try:
        bot.remove_webhook()
    except Exception as e:
        print("remove_webhook error:", e)
    signal.signal(signal.SIGTERM, stop_bot)
    signal.signal(signal.SIGINT, stop_bot)
    bot.infinity_polling(timeout=25, long_polling_timeout=25)
