import asyncio
import logging
import os
from threading import Thread
from flask import Flask
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from bot_handlers import register_handlers

# Створюємо Flask-додаток. Gunicorn буде шукати саме змінну 'app'.
app = Flask(__name__)


@app.route('/')
def hello_world():
    return 'Альоу! Бот працює, все чітко. 🤙'


async def main_bot():
    if not BOT_TOKEN:
        logging.critical("Не знайдено токен бота. Перевір змінні середовища.")
        return

    logging.basicConfig(level=logging.INFO)

    bot = Bot(token=BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    register_handlers(dp)

    try:
        # Важливо: ми більше не запускаємо polling звідси напряму,
        # а робимо це у фоновому потоці.
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


def run_bot_in_thread():
    # Ця функція запускає асинхронний код бота в окремому потоці
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(main_bot())


if __name__ == '__main__':
    # Запускаємо бота в окремому потоці
    bot_thread = Thread(target=run_bot_in_thread)
    bot_thread.start()

    # Запускаємо веб-сервер в основному потоці (для локального тестування)
    # На Render цю частину буде виконувати Gunicorn
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)