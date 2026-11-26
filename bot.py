
import os
import random
import sqlite3
import telebot

TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = 7493658579

if not TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN!")

bot = telebot.TeleBot(TOKEN)

# Постоянная база данных
db = sqlite3.connect(
    "codes.db",
    check_same_thread=False
)
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS codes (
    code TEXT PRIMARY KEY,
    content TEXT NOT NULL
)
""")
db.commit()

waiting_for_text = set()
waiting_for_delete = set()


def is_admin(message):
    return message.from_user.id == ADMIN_ID


@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "👋 Добро пожаловать в CodeVault!\n\n"
        "Отправь пятизначный код, чтобы получить текст."
    )


@bot.message_handler(commands=["add"])
def add(message):
    if not is_admin(message):
        bot.reply_to(message, "⛔ Нет доступа.")
        return

    waiting_for_text.add(message.from_user.id)
    waiting_for_delete.discard(message.from_user.id)

    bot.reply_to(
        message,
        "📝 Отправь текст, который нужно сохранить."
    )


@bot.message_handler(commands=["stats"])
def stats(message):
    if not is_admin(message):
        bot.reply_to(message, "⛔ Нет доступа.")
        return

    cursor.execute("SELECT COUNT(*) FROM codes")
    total = cursor.fetchone()[0]

    bot.reply_to(
        message,
        f"📊 Статистика CodeVault\n\n"
        f"Создано кодов: {total}\n"
        f"Свободно кодов: {89999 - total}"
    )


@bot.message_handler(commands=["delete"])
def delete(message):
    if not is_admin(message):
        bot.reply_to(message, "⛔ Нет доступа.")
        return

    waiting_for_text.discard(message.from_user.id)
    waiting_for_delete.add(message.from_user.id)

    bot.reply_to(
        message,
        "🗑 Отправь пятизначный код для удаления."
    )


@bot.message_handler(commands=["cancel"])
def cancel(message):
    waiting_for_text.discard(message.from_user.id)
    waiting_for_delete.discard(message.from_user.id)

    bot.reply_to(message, "Действие отменено.")


@bot.message_handler(commands=["help"])
def help_command(message):
    bot.reply_to(
        message,
        "📖 Команды CodeVault:\n\n"
        "/start — начать\n"
        "/add — создать код (админ)\n"
        "/stats — статистика (админ)\n"
        "/delete — удалить код (админ)\n"
        "/cancel — отменить действие\n"
        "/help — помощь"
    )


@bot.message_handler(content_types=["text"])
def handle_text(message):
    user_id = message.from_user.id
    text = message.text.strip()

    if user_id in waiting_for_text:
        if not is_admin(message):
            return

        if not text:
            bot.reply_to(message, "Текст не должен быть пустым.")
            return

        cursor.execute(
            "SELECT COUNT(*) FROM codes"
        )
        total = cursor.fetchone()[0]

        if total >= 89999:
            bot.reply_to(message, "Все коды уже заняты.")
            return

        code = None

        for _ in range(1000):
            candidate = str(random.randint(10000, 99999))

            cursor.execute(
                "SELECT 1 FROM codes WHERE code = ?",
                (candidate,)
            )

            if cursor.fetchone() is None:
                code = candidate
                break

        if code is None:
            bot.reply_to(message, "Не удалось создать код.")
            return

        cursor.execute(
            "INSERT INTO codes (code, content) VALUES (?, ?)",
            (code, text)
        )
        db.commit()

        waiting_for_text.discard(user_id)

        bot.reply_to(
            message,
            f"✅ Код создан!\n\n"
            f"🔑 Код: {code}\n\n"
            f"📝 Текст:\n{text}"
        )
        return

    if user_id in waiting_for_delete:
        if not is_admin(message):
            return

        if len(text) != 5 or not text.isdigit():
            bot.reply_to(message, "Введи пятизначный код.")
            return

        cursor.execute(
            "DELETE FROM codes WHERE code = ?",
            (text,)
        )
        deleted = cursor.rowcount
        db.commit()

        waiting_for_delete.discard(user_id)

        if deleted:
            bot.reply_to(message, "✅ Код удалён.")
        else:
            bot.reply_to(message, "❌ Код не найден.")
        return

    if len(text) == 5 and text.isdigit():
        cursor.execute(
            "SELECT content FROM codes WHERE code = ?",
            (text,)
        )
        result = cursor.fetchone()

        if result:
            bot.reply_to(message, result[0])
        else:
            bot.reply_to(message, "❌ Код не найден.")
        return

    bot.reply_to(
        message,
        "Не понимаю сообщение. Используй /help."
    )


print("🚀 CodeVault запущен!")
bot.infinity_polling(
    timeout=60,
    long_polling_timeout=30
)
