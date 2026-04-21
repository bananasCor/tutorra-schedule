"""
Tutorra Python Schedule Service
================================
This is a standalone FastAPI microservice that provides schedule data
to the Tutorra backend via HTTP.

Deploy separately on Render (Python web service) or any other host.

Install:
    pip install fastapi uvicorn python-jose

Run:
    uvicorn main:app --host 0.0.0.0 --port 8000
"""

from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from datetime import date, timedelta
from typing import Optional
import os

app = FastAPI(title="Tutorra Schedule Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

# Shared secret with Node.js backend
SERVICE_SECRET = os.environ.get("SERVICE_SECRET", "your-shared-secret")

def verify_token(authorization: str = Header(None)):
    if not authorization or authorization != f"Bearer {SERVICE_SECRET}":
        raise HTTPException(status_code=401, detail="Unauthorized")


# ── Mock schedule data ────────────────────────────────────────────────────────
SUBJECTS = [
    {"subject": "Математический анализ", "teacher": "Иванов А.А.", "type": "Лекция"},
    {"subject": "Физика", "teacher": "Смирнов В.Г.", "type": "Семинар"},
    {"subject": "История Казахстана", "teacher": "Сейткали М.Н.", "type": "Лекция"},
    {"subject": "Информатика", "teacher": "Петрова Б.В.", "type": "Лаб. работа"},
    {"subject": "Алгебра", "teacher": "Назаров С.К.", "type": "Семинар"},
]

TIME_SLOTS = [
    ("08:00", "09:30"),
    ("09:45", "11:15"),
    ("11:30", "13:00"),
    ("14:00", "15:30"),
]

def build_week_schedule(group: str = ""):
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    days = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница"]
    schedule = []

    for i, day_name in enumerate(days):
        day_date = monday + timedelta(days=i)
        lessons = []

        if i < 5:  # Mon-Fri
            import random
            random.seed(hash(f"{group}{day_name}"))
            slots = random.sample(TIME_SLOTS, k=random.randint(2, 3))
            subjects = random.sample(SUBJECTS, k=len(slots))

            for slot, subj in zip(sorted(slots), subjects):
                rooms = ["101", "205", "310", "Каб. 12", "Лаб. 3"]
                lessons.append({
                    "id": f"{i}-{slot[0]}",
                    "time_start": slot[0],
                    "time_end": slot[1],
                    "subject": subj["subject"],
                    "teacher": subj["teacher"],
                    "type": subj["type"],
                    "room": random.choice(rooms),
                })

        schedule.append({
            "day": day_name,
            "date": day_date.isoformat(),
            "lessons": lessons,
        })

    return schedule


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "tutorra-schedule"}


@app.get("/schedule")
def get_schedule(
    user_id: Optional[str] = None,
    group: Optional[str] = "",
    week: Optional[str] = "current",
    authorization: Optional[str] = Header(None),
):
    """
    Returns full week schedule.
    Called by Node.js backend at /api/schedule
    """
    verify_token(authorization)
    schedule = build_week_schedule(group or "")
    return {"schedule": schedule, "group": group, "week": week, "source": "python-service"}


@app.get("/schedule/today")
def get_today(
    user_id: Optional[str] = None,
    authorization: Optional[str] = Header(None),
):
    """Returns today's lessons only."""
    verify_token(authorization)
    schedule = build_week_schedule()
    today_idx = date.today().weekday()  # 0=Mon

    if today_idx >= len(schedule):
        return {"lessons": [], "source": "python-service"}

    return {"lessons": schedule[today_idx]["lessons"], "source": "python-service"}


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
