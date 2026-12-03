"""Tests for deleting an account (FR-6, NFR-2, NFR-3)."""
import warnings

import pytest
from sqlalchemy.exc import SAWarning

from app.exercises.seed import seed_exercises
from app.extensions import db
from app.models import (Exercise, SetEntry, User, WorkoutSession, WorkoutSessionExercise,
                        WorkoutTemplate, WorkoutTemplateExercise)
from tests.test_workout_sessions import (exercise_id, finish, latest_session, log_set,
                                         make_template, sign_up, start)


@pytest.fixture(autouse=True)
def seeded(app):
    seed_exercises()


def count(model):
    return db.session.execute(db.select(db.func.count(model.id))).scalar()


def delete_account(client, password="strongpass1"):
    return client.post("/profile/delete", data={"password": password}, follow_redirects=True)


def test_delete_page_needs_login(client):
    response = client.get("/profile/delete")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_delete_page_has_a_link_from_the_profile(client):
    sign_up(client)
    assert b"/profile/delete" in client.get("/profile/").data


def test_wrong_password_keeps_the_account(client):
    sign_up(client)
    response = delete_account(client, password="wrongpass99")
    assert b"That password is incorrect." in response.data
    assert User.find_by_username("olivia") is not None


def test_missing_password_keeps_the_account(client):
    sign_up(client)
    client.post("/profile/delete", data={})
    assert User.find_by_username("olivia") is not None


def test_delete_removes_account_and_logs_out(client):
    sign_up(client)
    response = delete_account(client)
    assert b"Your account and all of its data were deleted." in response.data
    assert User.find_by_username("olivia") is None
    assert client.get("/dashboard").status_code == 302


def test_deleted_user_cannot_log_in_again(client):
    sign_up(client)
    delete_account(client)
    response = client.post("/auth/login", data={"username": "olivia", "password": "strongpass1"})
    assert b"Incorrect username or password." in response.data


def test_delete_removes_everything_the_user_owns(client):
    sign_up(client)
    client.post("/exercises/new", data={
        "name": "My Curl", "muscle_group": "Biceps", "equipment_type": "Dumbbell",
        "movement_type": "Isolation", "difficulty": "Beginner", "instructions": "",
    })
    template = make_template(client)
    start(client, template)
    workout = latest_session()
    log_set(client, workout, workout.items[0])
    finish(client, workout)
    assert count(SetEntry) == 1

    delete_account(client)
    assert count(WorkoutSession) == 0
    assert count(SetEntry) == 0
    assert db.session.execute(
        db.select(WorkoutTemplate).where(WorkoutTemplate.user_id.is_not(None))
    ).first() is None
    assert db.session.execute(db.select(Exercise).where(Exercise.name == "My Curl")).first() is None


def test_delete_leaves_other_users_and_shared_data_alone(client):
    sign_up(client, "olivia")
    make_template(client, "Olivia Push")
    client.post("/auth/logout")
    sign_up(client, "brendan")
    make_template(client, "Brendan Push")
    start(client, db.session.execute(
        db.select(WorkoutTemplate).where(WorkoutTemplate.name == "Brendan Push")).scalar_one())
    predefined_exercises = count(Exercise)

    delete_account(client)
    assert User.find_by_username("brendan") is None
    assert User.find_by_username("olivia") is not None
    names = db.session.execute(db.select(WorkoutTemplate.name)).scalars().all()
    assert "Olivia Push" in names and "Brendan Push" not in names
    assert count(Exercise) == predefined_exercises
    assert exercise_id("Barbell Bench Press")


def test_delete_deletes_each_row_once(client):
    """Every row is deleted exactly once: SQLAlchemy warns when it tries to delete a row that is already gone."""
    sign_up(client)
    template = make_template(client)
    start(client, template)
    workout = latest_session()
    log_set(client, workout, workout.items[0])
    finish(client, workout)

    with warnings.catch_warnings():
        warnings.simplefilter("error", SAWarning)  # turn any SQLAlchemy warning into a failure
        delete_account(client)

    assert User.find_by_username("olivia") is None
    assert count(WorkoutSessionExercise) == 0
    assert count(WorkoutTemplateExercise) == db.session.execute(
        db.select(db.func.count(WorkoutTemplateExercise.id))
        .join(WorkoutTemplate)
        .where(WorkoutTemplate.user_id.is_(None))
    ).scalar()  # only the predefined routines' exercises are left
