# intelligence/daily_summary_engine.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import asyncio
from datetime import datetime, timedelta
from telegram import Bot
from memory.chroma_store import ChromaStore
from memory.retriever import Retriever
from llm.ollama_client import OllamaClient
import config

class DailySummaryEngine:
    def __init__(self):
        self.store     = ChromaStore()
        self.retriever = Retriever()
        self.llm       = OllamaClient()
        self.bot       = Bot(token=config.TELEGRAM_BOT_TOKEN)
        self.contacts  = self._load_contacts()

    def _load_contacts(self):
        with open(config.CONTACTS_FILE, 'r') as f:
            data = json.load(f)
        return data['contacts']

    def _get_upcoming_birthdays(self):
        today    = datetime.now()
        upcoming = []
        for contact in self.contacts:
            birthday = contact.get('birthday', '')
            name     = contact.get('name', '')
            if not birthday:
                continue
            try:
                bday           = datetime.strptime(birthday, "%Y-%m-%d")
                bday_this_year = bday.replace(year=today.year)
                days_left      = (bday_this_year - today).days
                if 0 <= days_left <= 7:
                    upcoming.append(f"{name} — {days_left} days")
            except:
                continue
        return upcoming

    def _get_recent_emails(self):
        results = self.store.collection.get(
            where={"type": "email"}
        )
        if not results['documents']:
            return []

        combined = list(zip(
            results['documents'],
            results['metadatas']
        ))

        emails = []
        for doc, meta in combined:
            lines        = doc.split('\n')
            subject_line = next((l for l in lines if 'Subject:' in l), '')
            date_line    = next((l for l in lines if 'Date:' in l), '')
            account_line = next((l for l in lines if 'Account:' in l), '')

            subj    = subject_line.replace('Subject:', '').strip()
            date    = date_line.replace('Date:', '').strip()[:25]
            account = account_line.replace('Account:', '').strip()
            url     = meta.get('url', '')

            if not account:
                account = meta.get('account', 'personal')

            if subj:
                if url:
                    link = f'\n     🔗 <a href="{url}">Open in Gmail</a>'
                else:
                    link = ""
                emails.append(
                    f"<b>{subj}</b>\n     📅 {date}\n     📬 {account}{link}"
                )

        return emails[:15]

    def _get_pending_tasks(self):
        results = self.store.collection.get(
            where={"type": "task"}
        )
        if not results['documents']:
            return []
        return [doc[:80] for doc in results['documents'][:5]]

    async def send_summary(self):
        today     = datetime.now().strftime("%A, %d %B %Y")
        birthdays = self._get_upcoming_birthdays()
        emails    = self._get_recent_emails()
        tasks     = self._get_pending_tasks()

        message = f"🌅 <b>Good morning Rahul!</b>\n📅 {today}\n\n"
        # add habit streaks
        from intelligence.habit_tracker import HabitTracker
        streaks = HabitTracker().get_streaks_summary()
        message += f"{streaks}\n\n"

        if birthdays:
            message += "🎂 <b>Upcoming birthdays:</b>\n"
            for b in birthdays:
                message += f"  • {b}\n"
            message += "\n"

        if emails:
            await self.bot.send_message(
                chat_id    = config.TELEGRAM_CHAT_ID,
                text       = f"📧 <b>Emails ({len(emails)}):</b>",
                parse_mode = 'HTML'
            )
            for e in emails:
                await self.bot.send_message(
                    chat_id    = config.TELEGRAM_CHAT_ID,
                    text       = f"  • {e}",
                    parse_mode = 'HTML'
                )

        if tasks:
            message += "✅ <b>Pending tasks:</b>\n"
            for t in tasks:
                message += f"  • {t}\n"
            message += "\n"

        if not birthdays and not emails and not tasks:
            message += "Nothing urgent today. Have a great day! 🚀"

        await self.bot.send_message(
            chat_id    = config.TELEGRAM_CHAT_ID,
            text       = message,
            parse_mode = 'HTML'
        )
        print("✅ Daily summary sent!")

    def run(self):
        from ingestion.gmail_reader import GmailReader
        GmailReader().fetch_all_accounts(max_emails=50)
        asyncio.run(self.send_summary())

if __name__ == "__main__":
    d = DailySummaryEngine()
    d.run()