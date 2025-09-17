from docx import Document
import os
import re
from datetime import datetime


def process_building_name(building_info: str) -> str:
    if not building_info: return ""
    if building_info.lower().strip() == 'головний':
        return 'головного навчального корпусу'
    else:
        return f'навчального корпусу №{building_info}'


def process_responsible_persons(persons: list) -> str:
    if not persons:
        return "[відповідальні не вказані]"

    formatted_persons = []
    for person_data in persons:
        # --- ПОЧАТОК ЗМІН: НАДІЙНА ОБРОБКА ДАНИХ ---
        person_str = ""
        # Перевіряємо, чи є елемент списку рядком (ідеальний випадок)
        if isinstance(person_data, str):
            person_str = person_data
        # Якщо AI повернув словник, намагаємося його "зібрати" в рядок
        elif isinstance(person_data, dict):
            # Збираємо всі значення зі словника в один рядок
            person_str = " - ".join(filter(None, [str(v) for v in person_data.values()]))

        if not person_str:
            continue
        # --- КІНЕЦЬ ЗМІН ---

        sanitized_str = re.sub(r'[|-]+', ' ', person_str)
        clean_str = ' '.join(sanitized_str.split())
        parts = clean_str.split()

        if len(parts) > 2:
            title = " ".join(parts[:-2])
            name = " ".join(parts[-2:])
            formatted_persons.append(f"{title} - {name}")
        else:
            formatted_persons.append(clean_str)

    return ", ".join(formatted_persons)


def create_petition(template_name: str, data: dict) -> str:
    template_path = os.path.join('templates', template_name)
    doc = Document(template_path)

    if 'event_date' in data and data['event_date']:
        clean_date = data['event_date'].strip()
        if clean_date.endswith(' року'):
            clean_date = clean_date[:-5].strip()
        elif clean_date.endswith('року'):
            clean_date = clean_date[:-4].strip()
        data['event_date'] = clean_date

    replacements = {
        '{{НОМЕР_АУДИТОРІЇ}}': data.get('auditorium_number', '[не вказано]'),
        '{{НАЗВА_КОРПУСУ}}': process_building_name(data.get('building_info', '')),
        '{{НАЗВА_ЗАХОДУ}}': data.get('event_name', '[не вказано]'),
        '{{ВІДПОВІДАЛЬНІ}}': process_responsible_persons(data.get('responsible_persons', [])),
        '{{ДАТА}}': data.get('event_date', ''),
        '{{ЧАС_ПОЧАТКУ}}': data.get('start_time', ''),
        '{{ЧАС_КІНЦЯ}}': data.get('end_time', ''),
        '{{ПЕРІОД_ТА_ЧАС}}': data.get('period_and_time_description', '')
    }

    for paragraph in doc.paragraphs:
        for key, value in replacements.items():
            if key in paragraph.text:
                for run in paragraph.runs:
                    if key in run.text:
                        run.text = run.text.replace(key, value)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for key, value in replacements.items():
                        if key in paragraph.text:
                            for run in paragraph.runs:
                                if key in run.text:
                                    run.text = run.text.replace(key, value)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f'Klopotannya_{timestamp}.docx'
    output_path = os.path.join('generated_petitions', output_filename)

    os.makedirs('generated_petitions', exist_ok=True)
    doc.save(output_path)
    return output_path