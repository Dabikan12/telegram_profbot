import asyncio
import logging
import os
from threading import Thread
from flask import Flask
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from bot_handlers import register_handlers


app = Flask(__name__)


@app.route('/')
def hello_world():
    # Ця сторінка просто каже Render, що наш сервіс живий
    return 'Альоу! Бот працює, все чітко. 🤙'


def run_flask():
    # Render надає порт через змінну середовища PORT
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)


# --- КІНЕЦЬ ЛОГІКИ ДЛЯ RENDER ---


async def main():
    if not BOT_TOKEN:
        logging.critical("Не знайдено токен бота. Перевір змінні середовища.")
        return

    logging.basicConfig(level=logging.INFO)

    bot = Bot(token=BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    register_handlers(dp)

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == '__main__':
    # Запускаємо веб-сервер у фоновому потоці
    flask_thread = Thread(target=run_flask)
    flask_thread.start()

    # Запускаємо бота в основному потоці
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот зупинений.")