import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
import signal
import sys

# 🚨 Token එක GitHub Secrets වලින් ගන්නවා
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN missing! Add it in GitHub Secrets.")

CHANNEL_ID = -1003901198550
WEB_URL = "https://evudo.github.io/evudo-cinema/"

bot = telebot.TeleBot(BOT_TOKEN, threaded=False)

# ==========================================
# ෆයිල් ID එක හොයාගන්නා ෆන්ක්ෂන් එක
# ==========================================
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
                # 👇 Himanthara HD Ep 16 = 16 + 31 = 47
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
        bot.send_message(chat_id, "❌ ඔයා ඉල්ලපු ෆයිල් එක හමු නොවුණි.")

# ==========================================
# /start කමාන්ඩ් එක
# ==========================================
@bot.message_handler(commands=['start'])
def handle_start(message):
    payload = message.text.split(" ")[1] if len(message.text.split(" ")) > 1 else None

    if payload:
        # වෙබ් එකෙන් ?start=payload එක්ක එනකොට කෙලින්ම ෆයිල් එක යවනවා
        send_movie_file(message.chat.id, payload)
    else:
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎬 Sinhala Dubbed", callback_data="menu_sinhala")],
            [InlineKeyboardButton("📺 K-Dramas", callback_data="menu_kdramas")],
            [InlineKeyboardButton("🎭 Himanthara (Pinned)", callback_data="menu_himanthara")],
            [InlineKeyboardButton("🌐 වෙබ් අඩවියට යන්න", url=WEB_URL)]
        ])
        bot.send_message(
            message.chat.id,
            "👋 ආයුබෝවන්! <b>EVUDO Cinema</b> වෙත සාදරයෙන් පිළිගනිමු.\n\n"
            "🔍 ඔයාට අවශ්‍ය චිත්‍රපටය පහත මෙනුවෙන් තෝරන්න.",
            reply_markup=markup,
            parse_mode='HTML'
        )

# ==========================================
# බොත්තම් ඔබද්දි වැඩ කරන කොටස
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
            [InlineKeyboardButton("🎬 Sinhala Dubbed", callback_data="menu_sinhala")],
            [InlineKeyboardButton("📺 K-Dramas", callback_data="menu_kdramas")],
            [InlineKeyboardButton("🎭 Himanthara (Pinned)", callback_data="menu_himanthara")],
            [InlineKeyboardButton("🌐 වෙබ් අඩවියට යන්න", url=WEB_URL)]
        ])
        bot.edit_message_text(
            "👋 ආයුබෝවන්! <b>EVUDO Cinema</b> වෙත සාදරයෙන් පිළිගනිමු.\n\n"
            "🔍 ඔයාට අවශ්‍ය චිත්‍රපටය පහත මෙනුවෙන් තෝරන්න.",
            chat_id=chat_id, message_id=msg_id, reply_markup=markup, parse_mode='HTML'
        )

    elif data == "menu_sinhala":
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎬 Wimpy Kid 01", callback_data="movie_51")],
            [InlineKeyboardButton("🎬 Wimpy Kid 02", callback_data="movie_52")],
            [InlineKeyboardButton("🎬 Wimpy Kid 03", callback_data="movie_53")],
            [InlineKeyboardButton("🎬 Wimpy Kid 04", callback_data="movie_54")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_start")]
        ])
        bot.edit_message_text("🎬 සිංහල හඬකැවූ චිත්‍රපට තෝරන්න:", chat_id=chat_id, message_id=msg_id, reply_markup=markup)

    elif data == "menu_kdramas":
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎬 The Remarried Empress", callback_data="empress_105")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_start")]
        ])
        bot.edit_message_text("📺 කොරියන් ඩ්‍රාමා තෝරන්න:", chat_id=chat_id, message_id=msg_id, reply_markup=markup)

    elif data == "menu_himanthara":
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("📺 Episodes 1 - 10", callback_data="him_range_1")],
            [InlineKeyboardButton("📺 Episodes 11 - 20", callback_data="him_range_2")],
            [InlineKeyboardButton("📺 Episodes 21 - 30", callback_data="him_range_3")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_start")]
        ])
        bot.edit_message_text("🎬 හිමන්තරා ඩ්‍රාමා එකේ කාණ්ඩය තෝරන්න:", chat_id=chat_id, message_id=msg_id, reply_markup=markup)

    elif data.startswith("him_range_"):
        range_num = int(data.split("_")[-1])
        start_ep = (range_num - 1) * 10 + 1
        end_ep = range_num * 10
        keyboard = []
        row = []
        for i in range(start_ep, end_ep + 1):
            row.append(InlineKeyboardButton(f"Ep {i}", callback_data=f"him_ep_{i}"))
            if len(row) == 4:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="menu_himanthara")])
        bot.edit_message_text(
            f"Episodes {start_ep} - {end_ep} තෝරන්න:",
            chat_id=chat_id, message_id=msg_id, reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data.startswith("movie_") or data == "empress_105":
        # Menu එකෙන් එබුවම කෙලින්ම ෆයිල් එක නොයවා වෙබ් එකට යවනවා (Ads බලන්න)
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🌐 වෙබ් අඩවියට ගොස් Download කරන්න", url=WEB_URL)],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_start")]
        ])
        bot.edit_message_text(
            "⚠️ <b>ෆිල්ම් එක බාගන්න නම් අපේ වෙබ් අඩවියට යන්න!</b>\n\n"
            "1️⃣ වෙබ් අඩවියට ගොස් ෆිල්ම් එක තෝරන්න.\n"
            "2️⃣ Download බොත්තම ඔබන්න.\n"
            "3️⃣ එවිට නැවත මෙතනට පැමිණ ෆයිල් එක ලැබෙනවා.",
            chat_id=chat_id, message_id=msg_id, reply_markup=markup, parse_mode='HTML'
        )

    elif data.startswith("him_ep_"):
        ep = data.split("_")[-1]
        ep_num = int(ep)
        keyboard = []
        # 480p හැම එකටම
        keyboard.append([InlineKeyboardButton("📥 Download 480p (වෙබ් එක හරහා)", url=WEB_URL)])
        # HD එක Ep 16 දක්වා විතරයි
        if ep_num <= 16:
            keyboard.append([InlineKeyboardButton("🔥 Download HD (Ep 1-16) (වෙබ් එක හරහා)", url=WEB_URL)])
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="menu_himanthara")])
        bot.edit_message_text(
            f"🎬 <b>Himanthara Episode {ep}</b>\n\n"
            "ෆයිල් එක බාගන්න පහත බොත්තමෙන් වෙබ් අඩවියට ගොස් Download කරන්න.",
            chat_id=chat_id, message_id=msg_id,
            reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML'
        )

# ==========================================
# BOT එක START කිරීම
# ==========================================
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
