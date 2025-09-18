import asyncio
import logging
import os
from threading import Thread
from flask import Flask
from gunicorn.app.base import BaseApplication
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from bot_handlers import register_handlers

# Налаштування логування
logging.basicConfig(level=logging.INFO)

# --- ПОЧАТОК ЛОГІКИ GUNICORN ---

# Створюємо Flask-додаток
app = Flask(__name__)


@app.route('/')
def hello_world():
    return 'Альоу! Бот працює, все чітко. 🤙'


# Створюємо власний клас для запуску Gunicorn
class StandaloneApplication(BaseApplication):
    def __init__(self, app, options=None):
        self.options = options or {}
        self.application = app
        super().__init__()

    def load_config(self):
        config = {key: value for key, value in self.options.items()
                  if key in self.cfg.settings and value is not None}
        for key, value in config.items():
            self.cfg.set(key.lower(), value)

    def load(self):
        return self.application


def run_gunicorn():
    # Render надає порт через змінну середовища PORT
    port = os.environ.get('PORT', '10000')
    options = {
        'bind': f'0.0.0.0:{port}',
        'workers': 1,
    }
    StandaloneApplication(app, options).run()


# --- КІНЕЦЬ ЛОГІКИ GUNICORN ---

async def main():
    """Основна функція для запуску бота в головному потоці."""
    if not BOT_TOKEN:
        logging.critical("Не знайдено токен бота. Перевір змінні середовища.")
        return

    # Запускаємо Gunicorn у фоновому потоці
    gunicorn_thread = Thread(target=run_gunicorn)
    gunicorn_thread.daemon = True
    gunicorn_thread.start()
    logging.info("Веб-сервер Gunicorn запущено у фоновому потоці.")

    bot = Bot(token=BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    register_handlers(dp)

    logging.info("Бот починає роботу в режимі polling...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот зупинений.")