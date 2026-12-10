# automation/email_scheduler.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import schedule
import time
import asyncio
from ingestion.gmail_reader import GmailReader
from ingestion.drive_ingestor import DriveIngestor
from intelligence.reminder_engine import ReminderEngine
from intelligence.birthday_alerts import BirthdayAlerts
from intelligence.habit_tracker import HabitTracker

def fetch_emails():
    print("📧 Fetching emails...")
    GmailReader().fetch_all_accounts(max_emails=50)
    print("✅ Emails updated!")

def sync_drive():
    print("💾 Syncing Drive...")
    DriveIngestor().sync()
    print("✅ Drive synced!")

def check_reminders():
    asyncio.run(ReminderEngine().check_and_fire())

def check_birthdays():
    BirthdayAlerts().run()

def check_habits():
    HabitTracker().run_reminders()

def morning_summary():
    from intelligence.daily_summary_engine import DailySummaryEngine
    DailySummaryEngine().run()

schedule.every(6).hours.do(fetch_emails)
schedule.every(6).hours.do(sync_drive)
schedule.every(1).minutes.do(check_reminders)
schedule.every(1).minutes.do(check_habits)
schedule.every().day.at("08:00").do(morning_summary)
schedule.every().day.at("08:00").do(check_birthdays)

fetch_emails()
sync_drive()

print("\n🚀 Scheduler running:")
print("📧 Emails    — every 6hrs")
print("💾 Drive     — every 6hrs")
print("⏰ Reminders — every 1min")
print("🎯 Habits    — every 1min")
print("🌅 Summary   — 8AM daily")
print("🎂 Birthdays — 8AM daily")
print("Ctrl+C to stop\n")

while True:
    schedule.run_pending()
    time.sleep(30)