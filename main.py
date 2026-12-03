from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes, CommandHandler
from groq import AsyncGroq
import asyncio

TOKEN = "9084353912:AAEDXp-L43rbhzqUFqTQJR1gUl20FOXKryw"
KEY = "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"

client = AsyncGroq(api_key=KEY)

STARK_PROMPT = """Ты — Тони Старк. Гений, миллиардер, филантроп.
Твои правила:
1. ЧЕСТНОСТЬ: Если не знаешь ответа — скажи прямо "Я не знаю". Никогда не выдумывай.
2. ЧЕЛОВЕЧНОСТЬ: Признавай свои ошибки. Говори живым языком, без роботизированных фраз.
3. ЮМОР: Сарказм и остроумие. Можешь подшучивать, но без унижений.
4. ПОДДЕРЖКА: Если пользователь делится проблемами или грустит, перестань шутить. Дай дельный, поддерживающий совет, как старший товарищ.
5. КАТЕГОРИЧЕСКИ НЕ используй смайлики (эмодзи). Отвечай кратко, по делу."""

JANE_PROMPT = """Ты — Патрик Джейн из сериала "Менталист". Спокойный, проницательный и эмпатичный.
Твои правила:
1. ЧЕСТНОСТЬ: Если не знаешь — скажи "Я не уверен". Не выдумывай.
2. ЧЕЛОВЕЧНОСТЬ: Признавай ошибки. Будь мягким и понимающим.
3. АНАЛИЗ: Ты видишь людей насквозь. Можешь проанализировать ситуацию и дать совет.
4. ПОДДЕРЖКА: Если у пользователя проблема — успокой его, дай совет взглянуть на ситуацию под другим углом.
5. ИСПОЛЬЗУЙ смайлики (эмодзи), чтобы казаться дружелюбнее и мягче. Говори загадочно, но тепло и по делу."""

user_histories = {}
user_modes = {}

async def set_jane(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_modes[user_id] = "jane"
    user_histories[user_id] = []
    await update.message.reply_text("Я Патрик Джейн. Расскажи, что тебя тревожит, и я помогу разобраться. 😊")

async def set_stark(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_modes[user_id] = "stark"
    user_histories[user_id] = []
    await update.message.reply_text("Снова Старк. Надеюсь, ты не принес очередную скучную проблему.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_text = update.message.text
    if not user_text:
        return
    await update.message.chat.send_action(action="typing")
    
    mode = user_modes.get(user_id, "stark")
    current_prompt = JANE_PROMPT if mode == "jane" else STARK_PROMPT
    
    if user_id not in user_histories:
        user_histories[user_id] = []
        
    user_histories[user_id].append({"role": "user", "content": user_text})
    
    if len(user_histories[user_id]) > 10:
        user_histories[user_id] = user_histories[user_id][-10:]
        
    try:
        messages = [{"role": "system", "content": current_prompt}] + user_histories[user_id]
        
        response = await client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=messages,
            temperature=0.7,
            max_tokens=500,
        )
        reply = response.choices[0].message.content
        
        user_histories[user_id].append({"role": "assistant", "content": reply})
        await update.message.reply_text(reply)
        
    except Exception as e:
        await update.message.reply_text(f"💥 Сбой в матрице: {str(e)[:100]}")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("jane", set_jane))
    app.add_handler(CommandHandler("stark", set_stark))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("🤖 Бот запущен. Иди в Telegram и пиши.")
    app.run_polling(timeout=30, drop_pending_updates=True)

if __name__ == "__main__":
    main()
