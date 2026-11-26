import telebot
import random
import json
import os
import threading
from telebot.apihelper import ApiException
from telebot import types

TOKEN = "9086673046:AAHyQzcmIsFRM3Wwp6wqZwWmkzjVQ9600dw"
bot = telebot.TeleBot(TOKEN)

STATS_FILE = "stats.json"

# ---------- Работа со счётчиком (сохранение на диск) ----------

def load_stats():
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_stats(stats):
    with open(STATS_FILE, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False)

stats = load_stats()

def bump(chat_id):
    chat_id = str(chat_id)
    stats[chat_id] = stats.get(chat_id, 0) + 1
    save_stats(stats)
    return stats[chat_id]

# ---------- Кнопки-меню ----------

def main_menu():
    keyboard = types.InlineKeyboardMarkup()
    keyboard.row(
        types.InlineKeyboardButton("🎲 Кубик", callback_data="dice"),
        types.InlineKeyboardButton("📊 Статистика", callback_data="stats")
    )
    keyboard.row(
        types.InlineKeyboardButton("⏰ Напоминание", callback_data="remind_hint"),
        types.InlineKeyboardButton("ℹ️ Справка", callback_data="help")
    )
    return keyboard

@bot.callback_query_handler(func=lambda call: True)
def on_button(call):
    if call.data == "dice":
        value = random.randint(1, 6)
        bot.send_message(call.message.chat.id, f"🎲 Бросаю кубик… Выпало: {value}")
    elif call.data == "stats":
        count = stats.get(str(call.message.chat.id), 0)
        bot.send_message(call.message.chat.id, f"📊 Ты написал мне {count} сообщений.")
    elif call.data == "remind_hint":
        bot.send_message(call.message.chat.id,
            "⏰ Поставить напоминание так:\n/напомнить 00:05 Пора пить чай\n(часы:минуты и текст)")
    elif call.data == "help":
        bot.send_message(call.message.chat.id, HELP_TEXT)
    bot.answer_callback_query(call.id)

HELP_TEXT = (
    "Я умею:\n"
    "/start — поздороваться (и показать меню)\n"
    "/help — справка\n"
    "/кубик — один бросок\n"
    "/кубик 5 — пять бросков\n"
    "/статистика — твой счётчик\n"
    "/сброс — обнулить счётчик\n"
    "/напомнить 00:05 Текст — напоминание\n"
    "А ещё переворачиваю любой текст задом наперёд."
)

# ---------- Команды ----------

@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        f"Привет, {message.from_user.first_name}! Я твой первый бот 🤖\n"
        "Выбери действие кнопкой или напиши мне что-нибудь — я переверну текст задом наперёд.",
        reply_markup=main_menu()
    )

@bot.message_handler(commands=["help"])
def help_cmd(message):
    bot.send_message(message.chat.id, HELP_TEXT)

@bot.message_handler(commands=["кубик"])
def roll_dice(message):
    value = random.randint(1, 6)
    bot.send_message(message.chat.id, f"🎲 Бросаю кубик… Выпало: {value}")

@bot.message_handler(commands=["статистика"])
def stats_cmd(message):
    count = stats.get(str(message.chat.id), 0)
    bot.send_message(message.chat.id, f"📊 Ты написал мне {count} сообщений.")

@bot.message_handler(commands=["сброс"])
def reset_stats(message):
    global stats
    stats = {}
    save_stats(stats)
    bot.send_message(message.chat.id, "✅ Статистика сброшена!")

# ---------- Напоминания ----------

@bot.message_handler(commands=["напомнить"])
def remind(message):
    parts = message.text.split(maxsplit=2)
    # Формат: /напомнить 00:05 Текст напоминания
    if len(parts) < 3:
        bot.send_message(message.chat.id,
            "Формат: /напомнить ЧАСЫ:МИНУТЫ Текст напоминания\nПример: /напомнить 00:10 Пора делать ДЗ")
        return

    time_str, reminder_text = parts[1], parts[2]
    try:
        h, m = map(int, time_str.split(":"))
        if h < 0 or m < 0:
            raise ValueError("Отрицательное время не допускается")
        seconds = h * 3600 + m * 60
        if seconds > 86400:  # больше суток — слишком много
            bot.send_message(message.chat.id, "Слишком долгое напоминание! Максимум 24 часа.")
            return
    except Exception:
        bot.send_message(message.chat.id, "Неверный формат времени. Пример: 00:05 (часы:минуты)")
        return

    def send_reminder():
        try:
            bot.send_message(message.chat.id, f"⏰ Напоминание: {reminder_text}")
        except ApiException as e:
            # Сюда попадём, если чат удалён или бот заблокирован
            print(f"[Напоминание] Не удалось отправить сообщение: {e}")

    timer = threading.Timer(seconds, send_reminder)
    timer.start()
    bot.send_message(message.chat.id, f"✅ Запомнил! Напомню через {time_str}.")

# ---------- Обычный текст ----------

@bot.message_handler(content_types=["text"])
def echo(message):
    count = bump(message.chat.id)

    text = message.text
    text_lower = text.lower()

    if text_lower == "/help":
        help_cmd(message)
        return

    if text_lower in ["помоги", "помощь", "что ты умеешь", "хелп", "помогите"]:
        bot.send_message(message.chat.id,
            "Похоже, тебе нужна помощь 🙂 Напиши /help или нажми кнопку в меню!")
        return

    if text_lower.startswith("/кубик"):
        parts = text.split()
        if len(parts) == 1:
            bot.send_message(message.chat.id,
                "Хочешь несколько бросков? Напиши, например: /кубик 5")
            return
        if len(parts) == 2 and parts[1].isdigit():
            n = int(parts[1])
            if n > 20:
                bot.send_message(message.chat.id,
                    "Ой, слишком много бросков! Давай не больше 20 🎲")
                return
            results = [str(random.randint(1, 6)) for _ in range(n)]
            bot.send_message(message.chat.id,
                f"🎲 Выпало: {', '.join(results)} (сумма: {sum(map(int, results))})")
            return
        bot.send_message(message.chat.id,
            "Напиши число бросков после команды, например: /кубик 3")
        return

    bot.send_message(message.chat.id, text[::-1])

    if count % 5 == 0:
        bot.send_message(message.chat.id,
            f"🎉 Ты уже написал мне {count} сообщений!")

print("Бот запущен...")
bot.infinity_polling()
