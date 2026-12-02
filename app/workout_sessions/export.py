"""Download your workout history as a CSV file (FR-40).

One row per logged set in the user's completed workouts, oldest first, so it
opens in Excel or Google Sheets ready to sort, filter or chart. Only the user's
own workouts are included (NFR-2). Unfinished workouts aren't history yet,
so they are left out, like on the history page (FR-29).
"""
import csv
import io

from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import WorkoutSession, WorkoutSessionExercise

COLUMNS = [
    "date", "workout", "exercise", "muscle_group", "set_number", "weight_lb", "reps",
    "set_notes", "duration_minutes", "energy_rating", "workout_notes",
]

# A spreadsheet treats a cell that starts with one of these as a formula, so a
# workout named "=HYPERLINK(...)" could run when the file is opened ("CSV
# injection"). Text cells that start with one get a ' in front, which makes the
# spreadsheet show them as plain text.
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def safe_text(value):
    """Text the user typed, made safe to open in a spreadsheet. None becomes ""."""
    if not value:
        return ""
    return "'" + value if value.startswith(FORMULA_STARTS) else value


def history_rows(user):
    """The rows of the CSV (without the header), as lists in COLUMNS order.

    The workouts, their exercises and their sets are loaded in three queries
    in total, however long the history is (the same approach as the history page).
    """
    workouts = db.session.execute(
        db.select(WorkoutSession)
        .where(WorkoutSession.user_id == user.id, WorkoutSession.completed.is_(True))
        .order_by(WorkoutSession.date_performed, WorkoutSession.id)
        .options(
            selectinload(WorkoutSession.items).selectinload(WorkoutSessionExercise.exercise),
            selectinload(WorkoutSession.items).selectinload(WorkoutSessionExercise.sets),
        )
    ).scalars().all()

    rows = []
    for workout in workouts:
        # items and sets are already kept in order_index / set_number order by the models.
        for item in workout.items:
            for entry in item.sets:
                rows.append([
                    workout.date_performed.isoformat(),
                    safe_text(workout.name),
                    safe_text(item.exercise.name),
                    item.exercise.muscle_group,
                    entry.set_number,
                    entry.weight_text,
                    entry.reps,
                    safe_text(entry.notes),
                    workout.duration_minutes if workout.duration_minutes is not None else "",
                    workout.energy_rating if workout.energy_rating is not None else "",
                    safe_text(workout.notes),
                ])
    return rows


def history_csv(user):
    """The whole file as text: a header row, then one row per set."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    writer.writerows(history_rows(user))
    # The "﻿" mark at the start tells Excel the file is UTF-8, so names
    # with accents (e.g. "Café workout") show correctly.
    return "﻿" + buffer.getvalue()
