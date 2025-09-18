import logging
import os
import asyncio
from threading import Thread
from flask import Flask
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from bot_handlers import register_handlers

logging.basicConfig(level=logging.INFO)

# --- Flask App ---
app = Flask(__name__)

@app.route("/")
def health_check():
    return "Альоу! Бот працює, все чітко. 🤙"

@app.route("/ping")
def ping():
    return "pong ✅"


# --- Aiogram setup ---
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

register_handlers(dp)


async def start_bot():
    """Асинхронний запуск бота"""
    logging.info("▶ Запуск бота...")
    await dp.start_polling(bot)


def run_aiogram():
    """Запуск aiogram у окремому потоці"""
    asyncio.run(start_bot())


if __name__ == "__main__":
    if not BOT_TOKEN:
        logging.critical("❌ Не знайдено токен бота. Перевір змінні середовища.")
    else:
        # запускаємо бота у фоні
        Thread(target=run_aiogram, daemon=True).start()

        # запускаємо Flask сервер
        port = int(os.environ.get("PORT", 5000))
        logging.info(f"✅ Flask сервер запущено на порті {port}.")
        app.run(host="0.0.0.0", port=port)
