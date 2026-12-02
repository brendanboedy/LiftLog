"""Tests for the suggested next set on the workout page (FR-37)."""
from types import SimpleNamespace

import pytest

from app.exercises.seed import seed_exercises
from app.workout_sessions.suggestions import round_to_plate, suggest, weight_jump
from tests.test_workout_sessions import (exercise_id, finish, latest_session, log_set,
                                         make_template, sign_up, start)


# ---------- the rule ----------

def test_no_history_gives_no_suggestion():
    assert suggest([], 8, 12, 5) is None


def test_hitting_the_top_of_the_range_adds_weight():
    result = suggest([(135, 12), (135, 12), (135, 12)], 8, 12, 5)
    assert (result.weight, result.reps) == (140, 8)


def test_one_set_short_of_the_top_keeps_the_weight():
    result = suggest([(135, 12), (135, 12), (135, 10)], 8, 12, 5)
    assert (result.weight, result.reps) == (135, 11)


def test_below_the_bottom_of_the_range_stays_and_aims_for_the_bottom():
    result = suggest([(135, 8), (135, 6)], 8, 12, 5)
    assert (result.weight, result.reps) == (135, 8)


def test_warm_up_sets_are_ignored():
    result = suggest([(45, 15), (135, 12), (135, 12)], 8, 12, 5)
    assert (result.weight, result.reps) == (140, 8)


def test_bodyweight_only_adds_reps():
    result = suggest([(0, 10), (0, 12)], 8, 12, 5)
    assert (result.weight, result.reps) == (0, 11)


def test_new_weight_is_a_multiple_of_2_5():
    assert round_to_plate(137.4) == 137.5
    assert suggest([(132.5, 12)], 8, 12, 2.5).weight == 135


# ---------- how big a jump ----------

def exercise(movement="Compound", equipment="Barbell", muscle="Chest"):
    return SimpleNamespace(movement_type=movement, equipment_type=equipment, muscle_group=muscle)


@pytest.mark.parametrize("ex, level, expected", [
    (exercise(), None, 5),
    (exercise(movement="Isolation", equipment="Cable", muscle="Triceps"), None, 2.5),
    (exercise(equipment="Dumbbell"), None, 2.5),
    (exercise(muscle="Quadriceps"), None, 10),
    (exercise(muscle="Quadriceps", equipment="Dumbbell"), None, 2.5),
    (exercise(muscle="Quadriceps"), "Advanced", 5),
    (exercise(), "Advanced", 2.5),
    (exercise(movement="Isolation"), "Advanced", 2.5),
])
def test_weight_jump(ex, level, expected):
    assert weight_jump(ex, level) == expected


# ---------- on the workout page ----------

@pytest.fixture(autouse=True)
def seeded(app):
    seed_exercises()


def do_workout(client, template, weight, reps, sets=3):
    start(client, template)
    workout = latest_session()
    for item in workout.items:
        for _ in range(sets):
            log_set(client, workout, item, weight=weight, reps=reps)
    finish(client, workout)


def test_first_workout_has_no_suggestion(client):
    sign_up(client)
    start(client, make_template(client))
    assert b"Suggested:" not in client.get(f"/sessions/{latest_session().id}").data


def test_page_suggests_more_weight_after_a_strong_workout(client):
    sign_up(client)
    template = make_template(client, exercises=[("Barbell Bench Press", 3, 8, 12)])
    do_workout(client, template, weight=135, reps=12)
    start(client, template)
    page = client.get(f"/sessions/{latest_session().id}").data.decode()
    assert "Suggested: 140 lb × 8 reps" in page


def test_page_suggests_one_more_rep_after_a_normal_workout(client):
    sign_up(client)
    template = make_template(client, exercises=[("Barbell Bench Press", 3, 8, 12)])
    do_workout(client, template, weight=135, reps=9)
    start(client, template)
    page = client.get(f"/sessions/{latest_session().id}").data.decode()
    assert "Suggested: 135 lb × 10 reps" in page


def test_unfinished_workout_is_not_used(client):
    sign_up(client)
    template = make_template(client, exercises=[("Barbell Bench Press", 3, 8, 12)])
    start(client, template)
    workout = latest_session()
    log_set(client, workout, workout.items[0], weight=135, reps=12)
    page = client.get(f"/sessions/{workout.id}").data.decode()
    assert "Suggested:" not in page


def test_suggestion_uses_only_the_users_own_history(client):
    sign_up(client, "olivia")
    template = make_template(client, exercises=[("Barbell Bench Press", 3, 8, 12)])
    do_workout(client, template, weight=135, reps=12)
    client.post("/auth/logout")
    sign_up(client, "brendan")
    start(client)
    workout = latest_session()
    client.post(f"/sessions/{workout.id}/exercises",
                data={"exercise_id": exercise_id("Barbell Bench Press")})
    assert b"Suggested:" not in client.get(f"/sessions/{workout.id}").data


def test_without_a_plan_the_goal_sets_the_rep_range(client):
    sign_up(client)
    client.post("/profile/", data={"goal_type": "Get stronger"})
    template = make_template(client, exercises=[("Barbell Bench Press", 3, 8, 12)])
    do_workout(client, template, weight=200, reps=6)
    start(client)
    workout = latest_session()
    client.post(f"/sessions/{workout.id}/exercises",
                data={"exercise_id": exercise_id("Barbell Bench Press")})
    page = client.get(f"/sessions/{workout.id}").data.decode()
    assert "Suggested: 205 lb × 3 reps" in page
