# intelligence/habit_tracker.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import asyncio
from datetime import datetime, timedelta
from telegram import Bot
import config

HABITS_FILE = os.path.join(config.DATA_DIR, "habits.json")

ACHIEVEMENTS = {
    20 : "🏆 20 Day Streak! Amazing consistency Rahul!",
    50 : "🔥 50 Day Streak! You're unstoppable!",
    70 : "⭐ 70 Day Streak! Incredible dedication!",
    100: "👑 100 Day Streak! LEGENDARY Rahul!"
}

class HabitTracker:
    def __init__(self):
        self.bot   = Bot(token=config.TELEGRAM_BOT_TOKEN)
        self.habits = self._load()

    def _load(self) -> dict:
        if os.path.exists(HABITS_FILE):
            with open(HABITS_FILE, 'r') as f:
                return json.load(f)
        return {"habits": {}}

    def _save(self):
        with open(HABITS_FILE, 'w') as f:
            json.dump(self.habits, f, indent=2)

    def add_habit(self, name: str, remind_times: list) -> dict:
        habit = {
            "name"        : name,
            "remind_times": remind_times,
            "streak"      : 0,
            "best_streak" : 0,
            "last_done"   : None,
            "created"     : datetime.now().isoformat(),
            "history"     : []
        }
        self.habits["habits"][name] = habit
        self._save()
        return habit

    def mark_done(self, name: str) -> dict:
        if name not in self.habits["habits"]:
            return None

        habit   = self.habits["habits"][name]
        today   = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        if habit["last_done"] == today:
            return {"message": "Already marked done today!", "streak": habit["streak"]}

        # update streak
        if habit["last_done"] == yesterday:
            habit["streak"] += 1
        else:
            habit["streak"] = 1

        habit["best_streak"] = max(habit["streak"], habit["best_streak"])
        habit["last_done"]   = today
        habit["history"].append(today)
        self._save()

        # check achievement
        achievement = ACHIEVEMENTS.get(habit["streak"], None)
        return {
            "streak"     : habit["streak"],
            "best_streak": habit["best_streak"],
            "achievement": achievement
        }

    def get_streaks_summary(self) -> str:
        if not self.habits["habits"]:
            return "No habits tracked yet."
        lines = ["🎯 Habit Streaks:"]
        for name, habit in self.habits["habits"].items():
            streak = habit["streak"]
            best   = habit["best_streak"]
            last   = habit.get("last_done", "never")
            today  = datetime.now().strftime("%Y-%m-%d")
            status = "✅" if last == today else "⬜"
            lines.append(
                f"{status} {name}: {streak} days "
                f"(best: {best})"
            )
        return "\n".join(lines)

    async def send_reminders(self):
        now   = datetime.now().strftime("%H:%M")
        today = datetime.now().strftime("%Y-%m-%d")

        for name, habit in self.habits["habits"].items():
            # check if already done today
            if habit.get("last_done") == today:
                continue

            # check reminder times
            for remind_time in habit.get("remind_times", []):
                if now == remind_time:
                    await self.bot.send_message(
                        chat_id  = config.TELEGRAM_CHAT_ID,
                        text     = f"⏰ Habit Reminder!\n\n"
                                   f"📌 {name}\n"
                                   f"🔥 Current streak: {habit['streak']} days\n\n"
                                   f"Reply 'done {name}' when completed!"
                    )
                    break

    def run_reminders(self):
        asyncio.run(self.send_reminders())

if __name__ == "__main__":
    h = HabitTracker()
    print(h.get_streaks_summary())