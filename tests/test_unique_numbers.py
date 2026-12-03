"""Tests for the database's uniqueness rules on positions and set numbers (NFR-11).

The first group checks that the database itself refuses a duplicate, even
when the app is bypassed. The second group checks that moving and removing
exercises and deleting sets still work now that duplicates are refused,
including when the rows were added in a different order from their positions.
"""
import pytest
from sqlalchemy.exc import IntegrityError

from app.exercises.seed import seed_exercises
from app.extensions import db
from app.models import (
    Exercise,
    SetEntry,
    WorkoutSession,
    WorkoutSessionExercise,
    WorkoutTemplate,
    WorkoutTemplateExercise,
)

EXERCISES = ("Barbell Bench Press", "Triceps Pushdown", "Plank")


# ---------- helpers ----------

def sign_up(client, username="olivia", password="strongpass1"):
    client.post("/auth/register", data={
        "username": username, "password": password, "confirm_password": password,
    })


def exercise_id(name):
    return db.session.execute(db.select(Exercise.id).where(Exercise.name == name)).scalar_one()


def make_template(client, exercises=EXERCISES):
    """Create a template with the exercises in order and return it, read fresh."""
    client.post("/templates/new", data={"name": "Push Day", "difficulty": "Beginner", "description": ""})
    template = db.session.execute(db.select(WorkoutTemplate)).scalar_one()
    for name in exercises:
        client.post(f"/templates/{template.id}/exercises", data={
            "exercise_id": exercise_id(name), "target_sets": 3, "rep_range_min": 8, "rep_range_max": 12,
        })
    return fresh(WorkoutTemplate, template.id)


def make_workout(client, exercises=EXERCISES):
    """Start an empty workout with the exercises in order and return it, read fresh."""
    client.post("/sessions/start")
    workout = db.session.execute(db.select(WorkoutSession)).scalar_one()
    for name in exercises:
        client.post(f"/sessions/{workout.id}/exercises", data={"exercise_id": exercise_id(name)})
    return fresh(WorkoutSession, workout.id)


def log_set(client, workout, item, weight, reps=8):
    prefix = f"set{item.id}-"
    client.post(f"/sessions/{workout.id}/exercises/{item.id}/sets", data={
        prefix + "weight": weight, prefix + "reps": reps, prefix + "notes": "",
    })


def fresh(model, row_id):
    db.session.expire_all()
    return db.session.get(model, row_id)


def positions_and_names(owner):
    return [(item.order_index, item.exercise.name) for item in owner.items]


@pytest.fixture(autouse=True)
def seeded(app):
    seed_exercises()


@pytest.fixture
def logged_in(client):
    sign_up(client)
    return client


# ---------- the database refuses duplicates ----------

def test_database_refuses_two_exercises_in_the_same_template_position(logged_in):
    template = make_template(logged_in, exercises=["Plank"])
    db.session.add(WorkoutTemplateExercise(
        template_id=template.id, exercise_id=exercise_id("Plank"), order_index=1,
        target_sets=3, rep_range_min=8, rep_range_max=12,
    ))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_database_refuses_two_exercises_in_the_same_session_position(logged_in):
    workout = make_workout(logged_in, exercises=["Plank"])
    db.session.add(WorkoutSessionExercise(
        session_id=workout.id, exercise_id=exercise_id("Plank"), order_index=1,
    ))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_database_refuses_two_sets_with_the_same_number(logged_in):
    workout = make_workout(logged_in, exercises=["Barbell Bench Press"])
    item = workout.items[0]
    log_set(logged_in, workout, item, weight=135)
    db.session.add(SetEntry(session_exercise_id=item.id, set_number=1, weight=140, reps=5))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_same_position_is_fine_in_different_templates(logged_in):
    """The rule is per template, not across the whole table."""
    make_template(logged_in, exercises=["Plank"])
    logged_in.post("/templates/new", data={"name": "Leg Day", "difficulty": "Beginner", "description": ""})
    other = db.session.execute(
        db.select(WorkoutTemplate).where(WorkoutTemplate.name == "Leg Day")
    ).scalar_one()
    logged_in.post(f"/templates/{other.id}/exercises", data={
        "exercise_id": exercise_id("Plank"), "target_sets": 3, "rep_range_min": 8, "rep_range_max": 12,
    })
    assert [item.order_index for item in fresh(WorkoutTemplate, other.id).items] == [1]


# ---------- reordering still works with the rules in place ----------

def test_template_move_then_remove_first_keeps_numbers_in_order(logged_in):
    """After a move, the rows' ids no longer match their positions; removing must still renumber cleanly."""
    template = make_template(logged_in)
    plank = template.items[2]
    logged_in.post(f"/templates/{template.id}/exercises/{plank.id}/move", data={"direction": "up"})
    logged_in.post(f"/templates/{template.id}/exercises/{plank.id}/move", data={"direction": "up"})
    template = fresh(WorkoutTemplate, template.id)
    assert positions_and_names(template) == [
        (1, "Plank"), (2, "Barbell Bench Press"), (3, "Triceps Pushdown"),
    ]

    logged_in.post(f"/templates/{template.id}/exercises/{template.items[0].id}/remove")
    template = fresh(WorkoutTemplate, template.id)
    assert positions_and_names(template) == [(1, "Barbell Bench Press"), (2, "Triceps Pushdown")]


def test_session_move_then_remove_first_keeps_numbers_in_order(logged_in):
    workout = make_workout(logged_in)
    plank = workout.items[2]
    logged_in.post(f"/sessions/{workout.id}/exercises/{plank.id}/move", data={"direction": "up"})
    logged_in.post(f"/sessions/{workout.id}/exercises/{plank.id}/move", data={"direction": "up"})
    workout = fresh(WorkoutSession, workout.id)
    assert positions_and_names(workout) == [
        (1, "Plank"), (2, "Barbell Bench Press"), (3, "Triceps Pushdown"),
    ]

    logged_in.post(f"/sessions/{workout.id}/exercises/{workout.items[0].id}/remove")
    workout = fresh(WorkoutSession, workout.id)
    assert positions_and_names(workout) == [(1, "Barbell Bench Press"), (2, "Triceps Pushdown")]


def test_deleting_the_first_set_renumbers_the_rest(logged_in):
    workout = make_workout(logged_in, exercises=["Barbell Bench Press"])
    item = workout.items[0]
    for weight in (135, 145, 155):
        log_set(logged_in, workout, item, weight=weight)
    first = fresh(WorkoutSessionExercise, item.id).sets[0]

    logged_in.post(f"/sessions/{workout.id}/sets/{first.id}/delete")
    sets = fresh(WorkoutSessionExercise, item.id).sets
    assert [(entry.set_number, entry.weight) for entry in sets] == [(1, 145), (2, 155)]

    # The next set gets the next free number.
    log_set(logged_in, workout, item, weight=165)
    sets = fresh(WorkoutSessionExercise, item.id).sets
    assert [(entry.set_number, entry.weight) for entry in sets] == [(1, 145), (2, 155), (3, 165)]
