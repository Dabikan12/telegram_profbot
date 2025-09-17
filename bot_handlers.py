import os
import random
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

from ai_processor import get_structured_data_from_ai
from docx_processor import create_petition
from google_services import upload_petition_to_drive, append_row_to_google_sheet
from validator import validate_petition_data
from config import GOOGLE_SHEET_ID
from bot_content import ZEROV_SONNETS


class PetitionCreation(StatesGroup):
    choosing_template_type = State()
    waiting_for_details = State()


type_selection_keyboard = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Клопотання на одноразову аудиторію")],
                                                        [KeyboardButton(
                                                            text="Клопотання на аудиторію протягом семестру")], ],
                                              resize_keyboard=True, one_time_keyboard=True)
PETITION_TYPES = {"Клопотання на одноразову аудиторію": {"template": "template_onetime.docx", "type": "onetime"},
                  "Клопотання на аудиторію протягом семестру": {"template": "template_long.docx", "type": "longterm"}}


async def start_handler(message: Message, state: FSMContext):
    start_message = ("Альоу, братику! 😎\n\n"
                     "Я тут, щоб допомогти тобі з клопотаннями. Просто тицьни на одну з кнопок нижче, і погнали.\n\n"
                     "А якщо раптом стане сумно або захочеться подумати про вічне, просто напиши мені команду `/sonnet`, "
                     "і я закину тобі мудрість від Миколи Зерова. Давай, на зв'язку! 🤙")
    await message.answer(start_message, reply_markup=type_selection_keyboard)
    await state.set_state(PetitionCreation.choosing_template_type)


async def send_sonnet_handler(message: Message):
    sonnet = random.choice(ZEROV_SONNETS)
    await message.answer(f"Тримай мудрість від Миколи Зерова 📜\n{sonnet}")


async def template_type_chosen_handler(message: Message, state: FSMContext):
    choice = message.text
    if choice not in PETITION_TYPES:
        await message.answer("Так, стоп. Треба вибрати один з варіантів на кнопках, не вигадуй :)",
                             reply_markup=type_selection_keyboard)
        return
    petition_info = PETITION_TYPES[choice]
    await state.update_data(template_name=petition_info["template"], petition_type=petition_info["type"],
                            user_choice_text=choice)
    prompt_message = "Тепер закидай всю інфу одним повідомленням. Ось тобі приклад, щоб було легше:\n\n"
    if petition_info["type"] == "onetime":
        prompt_message += ("**Приклад запиту:**\n"
                           "`Потрібна 215 аудиторія у 18 корпусі на 25 жовтня 2025 року з 10:00 до 12:30 для проведення Конференції студентів ІКТА. Відповідальні: Голова Колегії студентів та профбюро ІКТА - Ірина Грицай.`\n\n"
                           "**Що головне вказати:**\n"
                           "• **Обов'язково** інститут (ІКТА, ІНЕМ і т.д.)\n"
                           "• **Обов'язково** посаду для відповідальних\n"
                           "• Номер аудиторії, корпус, дату і час\n"
                           "• Назву заходу")
    else:
        prompt_message += ("**Приклад запиту:**\n"
                           "`Хочу забронкувати 401 аудиторію в головному корпусі для засідань ІГСН щочетверга протягом весняного семестру з 17:00 до 19:00. Відповідальні: Голова Колегії студентів та профбюро ІГСН - Іваненко Дарія.`\n\n"
                           "**Що головне вказати:**\n"
                           "• **Обов'язково** інститут (ІГСН, ІАРД і т.д.)\n"
                           "• **Обов'язково** посаду для відповідальних\n"
                           "• Номер аудиторії, корпус, день, час та семестр\n"
                           "• Назву заходу")
    await message.answer(prompt_message, reply_markup=types.ReplyKeyboardRemove(), parse_mode="Markdown")
    await state.set_state(PetitionCreation.waiting_for_details)


async def process_details_handler(message: Message, state: FSMContext):
    user_data = await state.get_data()
    template_name = user_data.get("template_name")
    petition_type = user_data.get("petition_type")
    user_choice_text = user_data.get("user_choice_text")

    processing_msg = await message.answer("Так-с, зараз розберусь, що ти тут написав... Хвилинку ⏳")

    structured_data = get_structured_data_from_ai(message.text)

    is_valid, error_message = validate_petition_data(structured_data, petition_type)

    if not is_valid:
        await processing_msg.edit_text(
            f"❗ Ой, братику, тут помилка: **{error_message}**\n\nДавай, спробуй ще раз, виправ цей момент.",
            parse_mode="Markdown")
        await state.clear()
        return

    file_path = None
    try:
        await processing_msg.edit_text("Все чітко, дані зрозумів. Починаю магію створення документа... 🪄")
        file_path = create_petition(template_name, structured_data)

        await processing_msg.edit_text("Закидаю твій файлик на Google Drive... ☁️")
        drive_link = upload_petition_to_drive(file_path)

        if drive_link:
            sheet_link = f"https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}/edit"

            final_message = (
                f"Тримай, братику! 😎\n\n"
                f"Твоє клопотання готове і чекає на тебе. Сподіваюсь, все пройде як по маслу!\n\n"
                f"📄 **[Твоє клопотання тут]({drive_link})**\n\n"
                f"📊 **[Переглянути статус клопотання]({sheet_link})**\n\n"
                f"Якщо що, я на зв'язку! 🤙"
            )

            await processing_msg.edit_text(
                final_message,
                parse_mode="Markdown",
                disable_web_page_preview=True
            )

            # --- ПОЧАТОК ЗМІН: Оновлюємо порядок даних для запису ---
            data_to_log = [
                structured_data.get("institute", "N/A"),
                user_choice_text,
                structured_data.get("auditorium_number", "N/A"),
                drive_link
            ]
            # --- КІНЕЦЬ ЗМІН ---
            append_row_to_google_sheet(data_to_log)

        else:
            await processing_msg.edit_text(
                "Братан, якась помилка. Не можу завантажити файл на Google Drive. Перевір налаштування.")

    except Exception as e:
        await processing_msg.edit_text(f"Критична помилка, братику. Щось зовсім зламалось: {e}")
    finally:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            print(f"Тимчасовий файл {file_path} було видалено.")

    await state.clear()


def register_handlers(dp: Dispatcher):
    dp.message.register(start_handler, CommandStart())
    dp.message.register(send_sonnet_handler, Command("sonnet"))
    dp.message.register(template_type_chosen_handler, PetitionCreation.choosing_template_type)
    dp.message.register(process_details_handler, PetitionCreation.waiting_for_details)