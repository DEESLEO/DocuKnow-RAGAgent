# google_client.py
import os
from typing import List, Tuple
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive",
]

def get_google_services():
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

    docs_service = build("docs", "v1", credentials=creds)
    drive_service = build("drive", "v3", credentials=creds)
    return docs_service, drive_service

def list_docs_in_folder(folder_id: str) -> List[Tuple[str, str]]:
    _, drive = get_google_services()
    query = f"'{folder_id}' in parents and mimeType='application/vnd.google-apps.document' and trashed=false"
    results = drive.files().list(q=query, fields="files(id, name)").execute()
    files = results.get("files", [])
    return [(f["id"], f["name"]) for f in files]

def get_doc_content(doc_id: str) -> str:
    docs, _ = get_google_services()
    doc = docs.documents().get(documentId=doc_id).execute()
    content = []
    for element in doc.get("body", {}).get("content", []):
        paragraph = element.get("paragraph")
        if not paragraph:
            continue
        for elem in paragraph.get("elements", []):
            text_run = elem.get("textRun")
            if text_run and "content" in text_run:
                content.append(text_run["content"])
    return "".join(content)

def create_doc(title: str, content: str) -> str:
    docs, drive = get_google_services()
    doc = docs.documents().create(body={"title": title}).execute()
    doc_id = doc.get("documentId")
    # Insert content
    requests = [{
        "insertText": {
            "location": {"index": 1},
            "text": content
        }
    }]
    docs.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()
    # Move to folder
    folder_id = os.getenv("GOOGLE_DRIVE_FOLDER_ID")
    if folder_id:
        drive.files().update(
            fileId=doc_id,
            addParents=folder_id,
            fields="id, parents"
        ).execute()
    return doc_id

def append_to_doc(doc_id: str, content: str):
    docs, _ = get_google_services()
    requests = [{
        "insertText": {
            "endOfSegmentLocation": {},
            "text": "\n" + content
        }
    }]
    docs.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()

def delete_doc(doc_id: str):
    _, drive = get_google_services()
    drive.files().update(fileId=doc_id, body={"trashed": True}).execute()
