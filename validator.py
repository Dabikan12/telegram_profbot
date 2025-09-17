from datetime import datetime, date
import re


def validate_petition_data(data: dict, petition_type: str) -> (bool, str):
    if not data:
        return False, "Не вдалося розпізнати твій запит. Спробуй перефразувати його, будь ласка."

    required_fields = {
        "onetime": ["auditorium_number", "building_info", "event_name", "event_date", "start_time", "end_time",
                    "responsible_persons", "institute"],
        "longterm": ["auditorium_number", "building_info", "event_name", "period_and_time_description",
                     "responsible_persons", "institute"]
    }

    missing_fields = [field for field in required_fields.get(petition_type, []) if not data.get(field)]

    if missing_fields:
        # Створюємо дружнє повідомлення про те, яких полів не вистачає
        error_map = {
            "auditorium_number": "номер аудиторії",
            "building_info": "корпус",
            "event_name": "назву заходу",
            "event_date": "дату",
            "start_time": "час початку",
            "end_time": "час закінчення",
            "responsible_persons": "відповідальних осіб (з посадою)",
            "institute": "інститут (напр., ІКТА)",
            "period_and_time_description": "період проведення"
        }
        missing_friendly = [error_map.get(f, f) for f in missing_fields]
        return False, f"Я не зміг знайти в твоєму запиті: **{', '.join(missing_friendly)}**. Спробуй додати цю інфу."

    if petition_type == "onetime":
        date_str = data.get("event_date", "")
        if not re.search(r'\b(20\d{2})\b', date_str):
            current_year = datetime.now().year
            data["event_date"] = f"{date_str.strip()} {current_year}"
            print(f"Автоматично додано рік: {data['event_date']}")

    return True, None