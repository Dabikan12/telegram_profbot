import google.generativeai as genai
import json
from config import GEMINI_API_KEY

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')


def get_prompt_template() -> str:
    return f"""
    Твоє завдання - бути надзвичайно уважним аналітиком для створення клопотань.
    Проаналізуй запит користувача і поверни результат ЛИШЕ у форматі JSON.

    Критичні правила аналізу:
    1.  **Тип клопотання:** Спочатку визнач, це одноразове (конкретна дата) чи довгострокове (семестр).
    2.  **Поля:** Витягни всі необхідні поля. Для одноразових: "auditorium_number", "building_info", "event_name", "event_date", "start_time", "end_time", "responsible_persons", "institute". Для довгострокових замість дати/часу використовуй "period_and_time_description".
    3.  **Відповідальні особи (НАЙВАЖЛИВІШЕ):**
        а) Особа може мати складну посаду, що містить слово 'та' (напр., "Голова Колегії та профбюро...").
        б) Чітко визнач, де закінчується посада і починається Ім'я Прізвище. Зазвичай вони розділені тире "-".
        в) Весь текст до тире - це посада. Весь текст після - це ім'я.
        г) Сформуй ОДИН рядок для кожної особи. Не розбивай одну людину на дві.
        д) Якщо не можеш чітко знайти повну посаду ТА повне ім'я, встанови для "responsible_persons" значення `null`.

    ПРИКЛАД ПРАВИЛЬНОЇ ОБРОБКИ:
    Запит: "відповідальні за проведення: Голова Колегії та профбюро студентів ІКТА - Ірина Грицай"
    Правильний результат: "responsible_persons": ["Голова Колегії та профбюро студентів ІКТА - Ірина Грицай"]
    НЕПРАВИЛЬНИЙ результат: "responsible_persons": ["Голова Колегії Ірина Грицай", "профбюро студентів ІКТА Ірина Грицай"]

    4.  **Валідація:** Якщо якесь обов'язкове поле відсутнє, встанови для нього `null`.

    Тепер оброби цей запит. Поверни ЛИШЕ фінальний JSON.
    """


def get_structured_data_from_ai(user_text: str) -> dict:
    prompt = get_prompt_template() + f"\n\nЗапит користувача: \"{user_text}\""

    try:
        response = model.generate_content(prompt)
        cleaned_response = response.text.strip().replace("```json", "").replace("```", "").strip()
        print(f"Відповідь від AI перед парсингом: '{cleaned_response}'")
        if not cleaned_response:
            print("Помилка: AI повернув порожню відповідь.")
            return {}
        return json.loads(cleaned_response)
    except (json.JSONDecodeError, Exception) as e:
        print(f"Помилка при обробці відповіді від AI: {e}")
        return {}