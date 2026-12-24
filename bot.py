import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os

# 🚨 Token එක GitHub Secrets වලින් ගන්නවා (කෝඩ් එකේ ලියන්න එපා!)
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN missing! Add it in GitHub Secrets.")

CHANNEL_ID = -1003901198550   # ඔයාගේ Storage Channel ID එක

bot = telebot.TeleBot(BOT_TOKEN)

# ==========================================
# ෆයිල් ID එක හොයාගන්නා ෆන්ක්ෂන් එක (කලින් විදිහටම)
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
                return (ep_num + 31), f"Himanthara EP {ep_num} (HD)"
    except Exception as e:
        print(f"Error: {e}")
    return None, None

def send_movie_file(chat_id, payload):
    file_id, file_name = get_file_info(payload)
    if file_id:
        try:
            bot.copy_message(chat_id=chat_id, from_chat_id=CHANNEL_ID, message_id=file_id)
            bot.send_message(chat_id, f"🎉 <b>{file_name}</b> ෆයිල් එක උඩ එවලා තියෙනවා!\n\n⚠️ පැය 24කින් මැකී යනු ඇත.", parse_mode='HTML')
        except Exception as e:
            bot.send_message(chat_id, f"❌ ෆයිල් එක එවන්න බෑ. බොට් චැනල් එකේ Admin ද කියලා බලන්න.\n(Error: {e})")
    else:
        bot.send_message(chat_id, "❌ ඔයා ඉල්ලපු ෆයිල් එක හම්බුනේ නෑ.")

# ==========================================
# /start කමාන්ඩ් එක (වෙබ් එකෙන් එන ලින්ක්ස් අල්ලනවා)
# ==========================================
@bot.message_handler(commands=['start'])
def handle_start(message):
    payload = message.text.split(" ")[1] if len(message.text.split(" ")) > 1 else None

    if payload:
        # වෙබ් එකෙන් එනවා නම් කෙලින්ම ෆයිල් එක යවනවා (No ad, No timer)
        send_movie_file(message.chat.id, payload)
    else:
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎬 Sinhala Dubbed", callback_data="menu_sinhala")],
            [InlineKeyboardButton("📺 K-Dramas", callback_data="menu_kdramas")],
            [InlineKeyboardButton("🎭 Himanthara", callback_data="menu_himanthara")]
        ])
        bot.send_message(message.chat.id, "👋 ආයුබෝවන්! <b>EVUDO Cinema</b> වෙත සාදරයෙන් පිළිගනිමු.\n\n🔍 ඔයාට අවශ්‍ය චිත්‍රපටය පහත මෙනුවෙන් තෝරන්න.", reply_markup=markup, parse_mode='HTML')

# ==========================================
# බොත්තම් ඔබද්දි වැඩ කරන කොටස (Monetag ඇඩ් අයින් කරලා)
# ==========================================
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    data = call.data
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    if data == "back_start":
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎬 Sinhala Dubbed", callback_data="menu_sinhala")],
            [InlineKeyboardButton("📺 K-Dramas", callback_data="menu_kdramas")],
            [InlineKeyboardButton("🎭 Himanthara", callback_data="menu_himanthara")]
        ])
        bot.edit_message_text("👋 ආයුබෝවන්! <b>EVUDO Cinema</b> වෙත සාදරයෙන් පිළිගනිමු.\n\n🔍 ඔයාට අවශ්‍ය චිත්‍රපටය පහත මෙනුවෙන් තෝරන්න.", chat_id=chat_id, message_id=msg_id, reply_markup=markup, parse_mode='HTML')

    elif data == "menu_sinhala":
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎬 Wimpy Kid 01", callback_data="movie_51")],
            [InlineKeyboardButton("🎬 Wimpy Kid 02", callback_data="movie_52")],
            [InlineKeyboardButton("🎬 Wimpy Kid 03", callback_data="movie_53")],
            [InlineKeyboardButton("🎬 Wimpy Kid 04", callback_data="movie_54")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_start")]
        ])
        bot.edit_message_text("🎬 සිංහල හඩකැවූ චිත්‍රපට තෝරන්න:", chat_id=chat_id, message_id=msg_id, reply_markup=markup)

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
            [InlineKeyboardButton("📺 Episodes 21 - 28", callback_data="him_range_3")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_start")]
        ])
        bot.edit_message_text("🎬 හිමන්තරා ඩ්‍රාමා එකේ කාණ්ඩය තෝරන්න:", chat_id=chat_id, message_id=msg_id, reply_markup=markup)

    elif data.startswith("him_range_"):
        range_num = int(data.split("_")[-1])
        start_ep = (range_num - 1) * 10 + 1
        end_ep = range_num * 10 if range_num < 3 else 28
        keyboard = []
        row = []
        for i in range(start_ep, end_ep + 1):
            row.append(InlineKeyboardButton(f"Ep {i}", callback_data=f"him_ep_{i}"))
            if len(row) == 4:
                keyboard.append(row)
                row = []
        if row: keyboard.append(row)
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="menu_himanthara")])
        bot.edit_message_text(f"Episodes {start_ep} - {end_ep} තෝරන්න:", chat_id=chat_id, message_id=msg_id, reply_markup=InlineKeyboardMarkup(keyboard))

    elif data.startswith("movie_") or data == "empress_105":
        # කෙලින්ම ෆයිල් එක යවනවා (No Ad Unlock)
        send_movie_file(chat_id, data)

    elif data.startswith("him_ep_"):
        ep = data.split("_")[-1]
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("📥 Download 480p", callback_data=f"dl_480_him_ep_{ep}")],
            [InlineKeyboardButton("🔥 Download HD", callback_data=f"dl_hd_him_ep_{ep}")],
            [InlineKeyboardButton("⬅️ Back", callback_data="menu_himanthara")]
        ])
        bot.edit_message_text(f"🎬 <b>Himanthara Episode {ep}</b>\n\nඔයාට අවශ්‍ය Quality එක තෝරන්න:", chat_id=chat_id, message_id=msg_id, reply_markup=markup, parse_mode='HTML')

    elif data.startswith("dl_480_") or data.startswith("dl_hd_"):
        quality = data.split("_")[1]
        original_data = data.replace(f"dl_{quality}_", "")
        if original_data.startswith("him_ep_"):
            ep = original_data.split("_")[-1]
            payload = f"himanthara_ep{ep}_{'480p' if quality == '480' else 'hd'}"
        else:
            payload = original_data
        send_movie_file(chat_id, payload)

# ==========================================
# BOT එක START කිරීම
# ==========================================
if __name__ == '__main__':
    print("Bot is running on GitHub Actions...")
    # timeout එක තියෙන්නේ GitHub job එක kill වෙනකම් හොඳට poll කරන්න
    bot.infinity_polling(timeout=25, long_polling_timeout=25)
