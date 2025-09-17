import os.path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from config import GDRIVE_FOLDER_ID, GOOGLE_SHEET_ID

# --- ПОЧАТОК ЗМІН: Додаємо права для роботи з Google Sheets ---
SCOPES = ["https://www.googleapis.com/auth/drive", "https://www.googleapis.com/auth/spreadsheets"]


# --- КІНЕЦЬ ЗМІН ---

def get_creds():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return creds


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