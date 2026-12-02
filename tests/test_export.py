"""Tests for downloading workout history as a CSV file (FR-40, NFR-2, NFR-3)."""
import csv
import io
from datetime import date, timedelta

import pytest

from app.exercises.seed import seed_exercises
from app.extensions import db
from app.models import Exercise, WorkoutSession
from app.workout_sessions.export import COLUMNS, safe_text


# ---------- helpers ----------

def sign_up(client, username="olivia", password="strongpass1"):
    client.post("/auth/register", data={
        "username": username, "password": password, "confirm_password": password,
    })


def log_out(client):
    client.post("/auth/logout")


def exercise_id(name):
    return db.session.execute(db.select(Exercise.id).where(Exercise.name == name)).scalar_one()


def latest_session():
    db.session.expire_all()
    return db.session.execute(
        db.select(WorkoutSession).order_by(WorkoutSession.id.desc()).limit(1)
    ).scalar_one()


def do_workout(client, sets_by_exercise, days_ago=0, finish=True, notes="", set_notes=""):
    """Start an empty workout, log sets and (by default) finish it.

    sets_by_exercise is {"Barbell Bench Press": [(weight, reps), ...], ...}.
    """
    client.post("/sessions/start")
    workout = latest_session()
    for exercise_name, sets in sets_by_exercise.items():
        client.post(f"/sessions/{workout.id}/exercises", data={"exercise_id": exercise_id(exercise_name)})
        item = latest_session().items[-1]
        for weight, reps in sets:
            prefix = f"set{item.id}-"
            client.post(f"/sessions/{workout.id}/exercises/{item.id}/sets", data={
                prefix + "weight": weight, prefix + "reps": reps, prefix + "notes": set_notes,
            })
    if finish:
        when = (date.today() - timedelta(days=days_ago)).isoformat()
        client.post(f"/sessions/{workout.id}/finish", data={
            "date_performed": when, "duration_minutes": 40, "energy_rating": 3, "notes": notes,
        })
    return workout.id


def download(client):
    """Download the CSV and return (response, rows as dicts)."""
    response = client.get("/sessions/export.csv")
    text = response.data.decode("utf-8-sig")  # utf-8-sig also removes the Excel marker
    return response, list(csv.DictReader(io.StringIO(text)))


def day(days_ago):
    return (date.today() - timedelta(days=days_ago)).isoformat()


BENCH = "Barbell Bench Press"
SQUAT = "Barbell Back Squat"


@pytest.fixture(autouse=True)
def seeded(app):
    seed_exercises()


# ---------- login (NFR-3) ----------

def test_download_needs_login(client):
    response = client.get("/sessions/export.csv")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


# ---------- the file ----------

def test_download_is_a_csv_file_with_a_dated_name(client):
    sign_up(client)
    response, _ = download(client)
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    disposition = response.headers["Content-Disposition"]
    assert disposition.startswith("attachment;")
    assert f"liftlog-workouts-{date.today().isoformat()}.csv" in disposition


def test_file_starts_with_the_excel_utf8_marker_and_the_header(client):
    sign_up(client)
    response = client.get("/sessions/export.csv")
    text = response.data.decode("utf-8")
    assert text.startswith("﻿")
    assert text[1:].splitlines()[0] == ",".join(COLUMNS)


def test_empty_history_gives_just_the_header(client):
    sign_up(client)
    _, rows = download(client)
    assert rows == []


def test_one_row_per_set_oldest_workout_first(client):
    sign_up(client)
    do_workout(client, {BENCH: [(145, 8), (22.5, 12)]}, days_ago=1)
    do_workout(client, {SQUAT: [(185, 5)], BENCH: [(135, 8)]}, days_ago=7, notes="Felt strong")
    _, rows = download(client)

    assert [(r["date"], r["exercise"], r["set_number"], r["weight_lb"], r["reps"]) for r in rows] == [
        (day(7), SQUAT, "1", "185", "5"),
        (day(7), BENCH, "1", "135", "8"),
        (day(1), BENCH, "1", "145", "8"),
        (day(1), BENCH, "2", "22.5", "12"),
    ]
    first = rows[0]
    assert first["workout"] == "Quick workout"
    assert first["muscle_group"] == db.session.get(Exercise, exercise_id(SQUAT)).muscle_group
    assert first["duration_minutes"] == "40"
    assert first["energy_rating"] == "3"
    assert first["workout_notes"] == "Felt strong"


def test_unfinished_workout_is_left_out(client):
    sign_up(client)
    do_workout(client, {BENCH: [(135, 8)]}, days_ago=2)
    do_workout(client, {BENCH: [(185, 3)]}, finish=False)
    _, rows = download(client)
    assert [r["weight_lb"] for r in rows] == ["135"]


def test_archived_exercise_is_still_included(client):
    """FR-13: archiving an exercise keeps its history."""
    sign_up(client)
    client.post("/exercises/new", data={
        "name": "My Lift", "muscle_group": "Chest", "equipment_type": "Barbell",
        "movement_type": "Compound", "difficulty": "Beginner", "instructions": "",
    })
    do_workout(client, {"My Lift": [(100, 5)]})
    client.post(f"/exercises/{exercise_id('My Lift')}/archive")
    assert db.session.get(Exercise, exercise_id("My Lift")).is_archived
    _, rows = download(client)
    assert [r["exercise"] for r in rows] == ["My Lift"]


# ---------- privacy (NFR-2) ----------

def test_other_users_workouts_are_never_included(client):
    sign_up(client, "gabe")
    do_workout(client, {BENCH: [(225, 3)]}, notes="gabe's secret")
    log_out(client)

    sign_up(client, "olivia")
    do_workout(client, {BENCH: [(135, 8)]})
    response, rows = download(client)
    assert [r["weight_lb"] for r in rows] == ["135"]
    assert b"gabe's secret" not in response.data


# ---------- spreadsheet safety ----------

@pytest.mark.parametrize("typed, saved", [
    ("=HYPERLINK(\"http://evil.example\")", "'=HYPERLINK(\"http://evil.example\")"),
    ("+1+1", "'+1+1"),
    ("-2+3", "'-2+3"),
    ("@SUM(A1)", "'@SUM(A1)"),
    ("Good set", "Good set"),
    ("", ""),
    (None, ""),
])
def test_safe_text(typed, saved):
    assert safe_text(typed) == saved


def test_typed_text_that_looks_like_a_formula_is_neutralised_in_the_file(client):
    sign_up(client)
    do_workout(client, {BENCH: [(135, 8)]}, notes="=1+1", set_notes="@cmd")
    _, rows = download(client)
    assert rows[0]["workout_notes"] == "'=1+1"
    assert rows[0]["set_notes"] == "'@cmd"


# ---------- the button on the history page ----------

def test_history_page_shows_the_download_button_when_there_are_workouts(client):
    sign_up(client)
    assert b"/sessions/export.csv" not in client.get("/sessions/").data
    do_workout(client, {BENCH: [(135, 8)]})
    assert b"/sessions/export.csv" in client.get("/sessions/").data
