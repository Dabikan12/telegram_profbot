import asyncio
import logging
import os
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from bot_handlers import register_handlers

# Налаштування логування
logging.basicConfig(level=logging.INFO)


async def web_health_check(request):
    """
    Обробник для перевірок від Render. Просто відповідає, що все добре.
    """
    return web.Response(text="Альоу! Бот працює, все чітко. 🤙")


async def main():
    # Створюємо веб-додаток aiohttp
    app = web.Application()

    # Додаємо обробник для перевірок
    app.router.add_get('/', web_health_check)

    # Ініціалізуємо бота та диспетчер
    bot = Bot(token=BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Реєструємо хендлери
    register_handlers(dp)

    # Запускаємо бота в режимі polling як фонове завдання
    # Це дозволяє веб-серверу та боту працювати одночасно в одному циклі
    async def start_bot(_):
        await dp.start_polling(bot)

    app.on_startup.append(start_bot)

    # Визначаємо порт, який надав Render
    port = int(os.environ.get('PORT', 8080))

    # Запускаємо веб-сервер, який буде тримати сервіс "живим"
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()

    logging.info(f"Сервер запущено на порті {port}. Бот починає роботу.")

    # Цей цикл буде працювати вічно, підтримуючи роботу і сервера, і бота
    await asyncio.Event().wait()


if __name__ == '__main__':
    if not BOT_TOKEN:
        logging.critical("Не знайдено токен бота. Перевір змінні середовища.")
    else:
        try:
            asyncio.run(main())
        except (KeyboardInterrupt, SystemExit):
            logging.info("Бот зупинений.")