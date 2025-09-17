import os
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from config import GDRIVE_FOLDER_ID, GOOGLE_SHEET_ID

SCOPES = ["https://www.googleapis.com/auth/drive", "https://www.googleapis.com/auth/spreadsheets"]


def get_creds():
    creds_path = "credentials.json"
    token_path = "token.json"

    # --- ПОЧАТОК ЗМІН: Надійна логіка для деплою ---
    # Спочатку перевіряємо, чи ми на сервері (чи є змінні середовища)
    encoded_creds = os.getenv("GOOGLE_CREDENTIALS_BASE64")
    encoded_token = os.getenv("GOOGLE_TOKEN_BASE64")

    # Якщо ми на сервері, ГАРАНТОВАНО створюємо файли
    if encoded_creds and encoded_token:
        print("Знайдено змінні середовища, створюю файли credentials.json та token.json...")
        with open(creds_path, "wb") as f:
            f.write(base64.b64decode(encoded_creds))
        with open(token_path, "wb") as f:
            f.write(base64.b64decode(encoded_token))
        print("Файли успішно створено.")

    # Тепер, коли файли точно існують (або локально, або створені на сервері),
    # ми можемо безпечно з ними працювати.
    creds = None

    # Перевіряємо, чи існує token.json
    if not os.path.exists(token_path):
        # Цей блок спрацює тільки локально, при першому запуску
        print("Файл token.json не знайдено, запускаю процес авторизації...")
        flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
        creds = flow.run_local_server(port=0)
        with open(token_path, "w") as token:
            token.write(creds.to_json())
    else:
        # Цей блок буде працювати і локально (при повторних запусках), і на сервері
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    # Перевіряємо, чи токен ще дійсний, і оновлюємо, якщо потрібно
    if creds and creds.expired and creds.refresh_token:
        print("Токен застарів, оновлюю його...")
        creds.refresh(Request())
        with open(token_path, "w") as token:
            token.write(creds.to_json())
            print("Токен успішно оновлено.")

    return creds
    # --- КІНЕЦЬ ЗМІН ---


# ... решта файлу залишається без змін ...
def upload_petition_to_drive(file_path: str) -> str:
    try:
        creds = get_creds()
        service = build("drive", "v3", credentials=creds)
        file_metadata = {"name": os.path.basename(file_path), "parents": [GDRIVE_FOLDER_ID]}
        media = MediaFileUpload(file_path,
                                mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        file = service.files().create(body=file_metadata, media_body=media, fields="webViewLink").execute()
        return file.get('webViewLink')
    except HttpError as error:
        print(f"Помилка при завантаженні клопотання: {error}")
        return None


def append_row_to_google_sheet(data_row: list):
    if not GOOGLE_SHEET_ID:
        print("Помилка: ID Google Таблиці не вказано у .env файлі.")
        return
    try:
        creds = get_creds()
        service = build("sheets", "v4", credentials=creds)
        body = {'values': [data_row]}
        service.spreadsheets().values().append(
            spreadsheetId=GOOGLE_SHEET_ID,
            range="A1",
            valueInputOption='USER_ENTERED',
            insertDataOption='INSERT_ROWS',
            body=body
        ).execute()
        print("Успішно додано рядок до Google Таблиці.")
    except HttpError as error:
        print(f"Помилка при додаванні рядка до Google Таблиці: {error}")