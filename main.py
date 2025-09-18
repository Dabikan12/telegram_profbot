import asyncio
import logging
import os
from threading import Thread
from flask import Flask
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from bot_handlers import register_handlers

# Налаштування логування
logging.basicConfig(level=logging.INFO)

# Створюємо Flask-додаток, який знайде Gunicorn
app = Flask(__name__)


@app.route('/')
def hello_world():
    return 'Альоу! Бот працює, все чітко. 🤙'


async def main_bot_task():
    """Основна асинхронна задача для запуску бота."""
    if not BOT_TOKEN:
        logging.critical("Не знайдено токен бота. Перевір змінні середовища.")
        return

    bot = Bot(token=BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    register_handlers(dp)

    logging.info("Бот починає роботу в режимі polling...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


def run_bot():
    """Функція, яка запускає асинхронний цикл в окремому потоці."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(main_bot_task())


# --- ГОЛОВНА ЗМІНА: ЗАПУСКАЄМО БОТА ОДРАЗУ ---
# Цей код виконається, як тільки Gunicorn імпортує цей файл.
logging.info("Створюю та запускаю потік для бота...")
bot_thread = Thread(target=run_bot)
bot_thread.daemon = True  # Робимо потік демоном, щоб він завершувався разом з основним процесом
bot_thread.start()
logging.info("Потік для бота успішно запущено.")
# --- КІНЕЦЬ ЗМІНИ ---

# Цей блок тепер потрібен ЛИШЕ для локального тестування командою 'python main.py'
# Gunicorn його ігнорує.
if __name__ == '__main__':
    logging.info("Запускаю Flask-сервер для локального тестування...")
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)