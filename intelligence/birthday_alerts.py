# intelligence/birthday_alerts.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import asyncio
from datetime import datetime, timedelta
from telegram import Bot
import config

class BirthdayAlerts:
    def __init__(self):
        self.bot      = Bot(token=config.TELEGRAM_BOT_TOKEN)
        self.contacts = self._load_contacts()

    def _load_contacts(self):
        with open(config.CONTACTS_FILE, 'r') as f:
            data = json.load(f)
        return data['contacts']

    async def send_telegram(self, message: str):
        await self.bot.send_message(
            chat_id=config.TELEGRAM_CHAT_ID,
            text=message
        )
        print(f"✅ Sent: {message[:60]}")

    async def check_birthdays(self):
        today    = datetime.now()
        tomorrow = today + timedelta(days=1)

        for contact in self.contacts:
            birthday = contact.get('birthday', '')
            name     = contact.get('name', '')
            if not birthday:
                continue

            try:
                bday = datetime.strptime(birthday, "%Y-%m-%d")
                bday_this_year = bday.replace(year=today.year)

                # on birthday
                if bday_this_year.month == today.month and \
                   bday_this_year.day == today.day:
                    await self.send_telegram(
                        f"🎉 Today is {name}'s birthday! Don't forget to wish them!"
                    )

                # 1 day before
                elif bday_this_year.month == tomorrow.month and \
                     bday_this_year.day == tomorrow.day:
                    await self.send_telegram(
                        f"🎂 Tomorrow is {name}'s birthday! Wish them on time!"
                    )

            except:
                continue

    def run(self):
        asyncio.run(self.check_birthdays())

if __name__ == "__main__":
    b = BirthdayAlerts()
    b.run()
    print("✅ Birthday check complete!")