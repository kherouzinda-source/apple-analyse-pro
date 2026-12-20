
import os
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters
from telegram.error import NetworkError, TimedOut

TOKEN = os.getenv("BOT_TOKEN")
DB = "apple_analyzer.db"

def init_db():
    with sqlite3.connect(DB) as db:
        db.execute("CREATE TABLE IF NOT EXISTS rounds (id INTEGER PRIMARY KEY AUTOINCREMENT, result TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")

def menu():
    keyboard = [
        [InlineKeyboardButton("🍎 تسجيل جولة", callback_data="add")],
        [InlineKeyboardButton("📊 سجل النتائج", callback_data="history")],
        [InlineKeyboardButton("🎯 الإحصائيات", callback_data="stats")],
        [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["waiting"] = False
    await update.message.reply_text("🍎 مرحباً بك في Apple Analyzer\nاختر الخدمة:", reply_markup=menu())

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    import time
    started = time.monotonic()
    print("وقت وصول التحديث:", update.callback_query.message.date)
    print("زر وصل:", query.data)

    try:
        await query.answer()
        print("وقت الإجابة:", round(time.monotonic() - started, 3), "ثانية")
    except Exception as e:
        print("Callback answer:", e)
        return

    action = query.data

    if action == "home":
        context.user_data["waiting"] = False
        msg = "🍎 القائمة الرئيسية:"
        markup = menu()

    elif action == "add":
        context.user_data["waiting"] = True
        msg = "أرسل نتيجة الجولة الآن، مثلاً: فوز أو خسارة."
        markup = None

    elif action == "history":
        with sqlite3.connect(DB) as db:
            rows = db.execute(
                "SELECT id, result, created_at FROM rounds ORDER BY id DESC LIMIT 10"
            ).fetchall()
        if rows:
            msg = "📊 آخر الجولات:\\n" + "\\n".join(
                f"#{r[0]} - {r[1]} - {r[2]}" for r in rows
            )
        else:
            msg = "لا توجد جولات مسجلة."
        markup = menu()

    elif action == "stats":
        with sqlite3.connect(DB) as db:
            total = db.execute("SELECT COUNT(*) FROM rounds").fetchone()[0]
        msg = f"🎯 مجموع الجولات المسجلة: {total}"
        markup = menu()

    else:
        return

    try:
        print("بدأ تعديل الرسالة")
        await query.edit_message_text(msg, reply_markup=markup)
        print("تم تعديل الرسالة بنجاح")
    except Exception as e:
        if "Message is not modified" not in str(e):
            print("Edit message error:", e)


async def save_result(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("waiting"):
        return
    result = update.message.text.strip()
    if not result:
        await update.message.reply_text("أرسل نتيجة صحيحة.")
        return
    with sqlite3.connect(DB) as db:
        db.execute("INSERT INTO rounds (result) VALUES (?)", (result,))
    context.user_data["waiting"] = False
    await update.message.reply_text("✅ تم حفظ الجولة بنجاح.", reply_markup=menu())


async def error_handler(update, context):
    error = context.error
    if isinstance(error, (NetworkError, TimedOut)):
        import traceback
        traceback.print_exception(type(error), error, error.__traceback__)
    else:
        print("Bot error:", repr(error))


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير موجود")
    init_db()
    app = Application.builder().token(TOKEN).connect_timeout(10).read_timeout(15).write_timeout(10).pool_timeout(10).get_updates_connect_timeout(20).get_updates_read_timeout(30).get_updates_write_timeout(20).get_updates_pool_timeout(20).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, save_result))
    app.add_error_handler(error_handler)
    print("Apple Analyzer يعمل...")
    app.run_polling(poll_interval=0.5, timeout=5, bootstrap_retries=-1, drop_pending_updates=True)

if __name__ == "__main__":
    main()

