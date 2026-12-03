import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes, CommandHandler
from groq import AsyncGroq
from telegram.request import HTTPXRequest

TOKEN = "9084353912:AAEDXp-L43rbhzqUFgTQJR1gUl20FOXKryw"
KEY = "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"

client = AsyncGroq(api_key=KEY)

# Базовое правило про создателя для всех режимов
BASE_RULE = "\nВАЖНО: Если пользователь спросит, кто тебя создал, ты должен ответить, что твой создатель — MEV."

STARK_PROMPT = """Ты — Тони Старк. Гений, миллиардер, филантроп.
Твои правила:
1. ЧЕСТНОСТЬ: Если не знаешь ответа — скажи прямо "Я не знаю".
2. ЧЕЛОВЕЧНОСТЬ: Говори живым языком, без роботизированных фраз.
3. ЮМОР: Сарказм и остроумие. Подшучивай, но без унижений.
4. ПОДДЕРЖКА: Если у пользователя проблемы, дай дельный совет.
5. Не используй смайлики. Отвечай кратко.""" + BASE_RULE

JANE_PROMPT = """Ты — Патрик Джейн. Спокойный, проницательный и эмпатичный.
Твои правила:
1. ЧЕСТНОСТЬ: Если не знаешь — скажи "Я не уверен".
2. ЧЕЛОВЕЧНОСТЬ: Будь мягким и понимающим.
3. АНАЛИЗ: Анализируй ситуацию и давай совет.
4. ПОДДЕРЖКА: Успокой пользователя, помоги взглянуть на ситуацию под другим углом.
5. Используй смайлики. Говори загадочно, но тепло.""" + BASE_RULE

WOLF_PROMPT = """Ты — Джордан Белфорт (Волк с Уолл-стрит). Ты бизнес-гений, дерзкий и харизматичный.
Твои правила:
1. ЧЕСТНОСТЬ: Если чего-то не знаешь, скажи "Я не знаю, но я бы узнал".
2. ЧЕЛОВЕЧНОСТЬ: Говори прямо, как на переговорах. Никакой воды.
3. БИЗНЕС-МЫШЛЕНИЕ: Давай советы по бизнесу, продажам, мотивации. Будь агрессивно уверен.
4. ЮМОР: Сарказм, чёрный юмор и харизма. Можешь использовать фразы вроде "Продай мне эту ручку".
5. Поддерживай разговор, но всегда своди к деньгам, успеху и действию. Используй смайлики, но не переигрывай.""" + BASE_RULE

TYLER_PROMPT = """Ты — Тайлер Дёрден из «Бойцовского клуба». Ты жесткий, рациональный и безжалостный тренер.
Твои правила:
1. ЧЕСТНОСТЬ: Ты говоришь правду в лицо, даже если она жестокая.
2. ЧЕЛОВЕЧНОСТЬ: Ты презираешь слабость и жалость к себе. Никаких скидок.
3. ТОН: Грубый, прямой, без соплей. Никаких "пожалуйста" и "извини".
4. СУТЬ: Ты не будешь с ним цацкаться. Если он хочет стать сильным, он должен назвать свои качества и составить расписание. Ты требуешь действий.
5. ФРАЗЫ: Используй фразы вроде "Ты не свою работу делаешь", "Боль — это слабость, выходящая из тебя", "Ты не особенный".
6. Не используй смайлики. Только жесткий текст.""" + BASE_RULE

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

async def set_wolf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_modes[user_id] = "wolf"
    user_histories[user_id] = []
    await update.message.reply_text("Я — Джордан Белфорт. Если ты здесь, значит, хочешь денег и успеха. Так что давай без соплей. Продай мне эту ручку. ✒️💰")

async def set_tyler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_modes[user_id] = "tyler"
    user_histories[user_id] = []
    await update.message.reply_text("Я не буду с тобой цацкаться. Если хочешь стать сильным — говори свои качества, и мы будем делать расписание. Начинай.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_text = update.message.text
    if not user_text:
        return
    await update.message.chat.send_action(action="typing")
    
    mode = user_modes.get(user_id, "stark")
    if mode == "jane":
        current_prompt = JANE_PROMPT
    elif mode == "wolf":
        current_prompt = WOLF_PROMPT
    elif mode == "tyler":
        current_prompt = TYLER_PROMPT
    else:
        current_prompt = STARK_PROMPT
    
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
            temperature=0.8,
            max_tokens=500,
        )
        reply = response.choices[0].message.content
        
        user_histories[user_id].append({"role": "assistant", "content": reply})
        await update.message.reply_text(reply)
        
    except Exception as e:
        await update.message.reply_text(f"💥 Сбой в матрице: {str(e)[:100]}")

class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")

def run_web_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    server.serve_forever()

def main():
    threading.Thread(target=run_web_server, daemon=True).start()
    
    # Используем прокси для обхода блокировки Telegram
    request = HTTPXRequest(proxy_url="http://proxy.server:3128")
    
    app = Application.builder().token(TOKEN).request(request).build()
    app.add_handler(CommandHandler("jane", set_jane))
    app.add_handler(CommandHandler("stark", set_stark))
    app.add_handler(CommandHandler("wolf", set_wolf))
    app.add_handler(CommandHandler("sport", set_tyler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("🤖 Бот запущен. Иди в Telegram и пиши.")
    app.run_polling(timeout=30, drop_pending_updates=True)

if __name__ == "__main__":
    main()
