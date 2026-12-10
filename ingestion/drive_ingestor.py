# ingestion/drive_ingestor.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import io
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from memory.retriever import Retriever
from ingestion.doc_ingestor import DocIngestor
import config

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/drive.readonly'
]

def detect_owner(fname: str) -> str:
    fname_lower = fname.lower()
    if 'rahul' in fname_lower:
        return "rahul"
    elif 'navya' in fname_lower:
        return "navya"
    elif 'ramesh' in fname_lower:
        return "ramesh"
    elif any(x in fname_lower for x in ['kusuma', 'kumari']):
        return "kusuma"
    elif any(x in fname_lower for x in ['vinay', 'ayush', 'fayaz', 'shakeel']):
        return "other"
    elif 'community' in fname_lower:
        return "rahul"
    else:
        return "family"

class DriveIngestor:
    def __init__(self):
        self.retriever = Retriever()
        self.ingestor  = DocIngestor()
        self.service   = self._authenticate()

    def _authenticate(self):
        creds      = None
        token_path = config.GMAIL_TOKEN
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow  = InstalledAppFlow.from_client_secrets_file(
                    config.GMAIL_CREDENTIALS, SCOPES)
                creds = flow.run_local_server(port=8080, open_browser=True)
            with open(token_path, 'w') as t:
                t.write(creds.to_json())
        return build('drive', 'v3', credentials=creds)

    def sync(self, max_files: int = 50):
        results = self.service.files().list(
            pageSize=max_files,
            fields="files(id, name, mimeType)",
            q="mimeType='application/pdf' or mimeType='text/plain'"
        ).execute()
        files = results.get('files', [])

        for file in files:
            fname  = file['name']
            fid    = file['id']
            fpath  = os.path.join(config.DOCUMENTS_DIR, fname)
            owner  = detect_owner(fname)

            print(f"Downloading: {fname} [{owner}]")
            request = self.service.files().get_media(fileId=fid)
            with io.FileIO(fpath, 'wb') as f:
                downloader = MediaIoBaseDownload(f, request)
                done = False
                while not done:
                    _, done = downloader.next_chunk()

            self.ingestor.ingest_file(fpath, drive_file_id=fid, owner=owner)
            print(f"✅ Synced: {fname}")

if __name__ == "__main__":
    d = DriveIngestor()
    d.sync()