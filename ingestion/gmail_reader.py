# ingestion/gmail_reader.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import base64
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from memory.retriever import Retriever
import config

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/drive.readonly'
]

class GmailReader:
    def __init__(self):
        self.retriever = Retriever()

    def _authenticate(self, token_path: str):
        creds = None
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(
                token_path, SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    config.GMAIL_CREDENTIALS, SCOPES)
                creds = flow.run_local_server(port=8080, open_browser=True)
            with open(token_path, 'w') as t:
                t.write(creds.to_json())
        return build('gmail', 'v1', credentials=creds)

    def _get_body(self, payload):
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data', '')
                    return base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
        elif 'body' in payload:
            data = payload['body'].get('data', '')
            if data:
                return base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
        return ""

    def fetch_and_store(self, token_path: str, account_label: str, max_emails: int = 50):
        print(f"\n📧 Fetching emails from {account_label}...")
        service  = self._authenticate(token_path)
        results  = service.users().messages().list(
            userId='me', maxResults=max_emails).execute()
        messages = results.get('messages', [])

        new_count = 0
        for msg in messages:
            msg_id = f"gmail_{account_label}_{msg['id']}"
            try:
                existing = self.retriever.store.collection.get(ids=[msg_id])
                if existing['ids']:
                    continue
            except:
                pass

            data     = service.users().messages().get(
                userId='me', id=msg['id'], format='full').execute()
            headers  = {h['name']: h['value']
                       for h in data['payload']['headers']}
            subject   = headers.get('Subject', 'No Subject')
            sender    = headers.get('From', 'Unknown')
            date      = headers.get('Date', '')
            body      = self._get_body(data['payload'])[:1000]
            gmail_url = f"https://mail.google.com/mail/u/0/#inbox/{msg['id']}"

            text = f"Email from: {sender}\nSubject: {subject}\nDate: {date}\nAccount: {account_label}\nBody: {body}"
            meta = {
                "source"  : "gmail",
                "type"    : "email",
                "subject" : subject,
                "sender"  : sender,
                "date"    : date,
                "account" : account_label,
                "url"     : gmail_url,
                "user_id" : "rahul"
            }
            self.retriever.add_to_memory(
                chunks   =[text],
                metadatas=[meta],
                ids      =[msg_id]
            )
            new_count += 1
            print(f"✅ New: {subject[:50]}")

        print(f"📧 {account_label}: {new_count} new emails stored")

    def fetch_all_accounts(self, max_emails: int = 50):
        self.fetch_and_store(
            token_path    = config.GMAIL_TOKEN,
            account_label = "personal",
            max_emails    = max_emails
        )
        self.fetch_and_store(
            token_path    = config.GMAIL_TOKEN_2,
            account_label = "work",
            max_emails    = max_emails
        )

if __name__ == "__main__":
    g = GmailReader()
    g.fetch_all_accounts()