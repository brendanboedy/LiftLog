"""Tests for personal records (flagged sets and the records card on the progress page)."""
from datetime import date, timedelta

import pytest

from app.exercises.seed import seed_exercises
from app.progress.records import estimated_one_rep_max
from tests.test_workout_sessions import (exercise_id, finish, latest_session, log_set,
                                         make_template, sign_up, start)

BENCH = [("Barbell Bench Press", 3, 8, 12)]


@pytest.fixture(autouse=True)
def seeded(app):
    seed_exercises()


def do_workout(client, template, sets, days_ago=0):
    """Log `sets` as (weight, reps) for the template's first exercise and finish the workout."""
    start(client, template)
    workout = latest_session()
    for weight, reps in sets:
        log_set(client, workout, workout.items[0], weight=weight, reps=reps)
    finish(client, workout, date_performed=(date.today() - timedelta(days=days_ago)).isoformat())
    return workout.id


def page(client, workout_id):
    return client.get(f"/sessions/{workout_id}").data.decode()


def test_one_rep_max_formula():
    assert estimated_one_rep_max(200, 1) == 200
    assert estimated_one_rep_max(100, 10) == pytest.approx(133.33, abs=0.01)


def test_first_workout_flags_nothing(client):
    sign_up(client)
    template = make_template(client, exercises=BENCH)
    first = do_workout(client, template, [(100, 8), (110, 8)])
    assert "badge-pr" not in page(client, first)


def test_heavier_weight_is_flagged(client):
    sign_up(client)
    template = make_template(client, exercises=BENCH)
    do_workout(client, template, [(100, 8)], days_ago=3)
    second = do_workout(client, template, [(105, 8)], days_ago=1)
    html = page(client, second)
    assert html.count("badge-pr") == 1
    assert "Heaviest weight yet" in html


def test_more_reps_at_the_same_weight_is_an_estimated_1rm_record(client):
    sign_up(client)
    template = make_template(client, exercises=BENCH)
    do_workout(client, template, [(100, 8)], days_ago=3)
    second = do_workout(client, template, [(100, 10)], days_ago=1)
    html = page(client, second)
    assert html.count("badge-pr") == 1
    assert "Best estimated one-rep max yet" in html


def test_matching_or_lower_is_not_a_record(client):
    sign_up(client)
    template = make_template(client, exercises=BENCH)
    do_workout(client, template, [(100, 8)], days_ago=3)
    second = do_workout(client, template, [(100, 8), (95, 8)], days_ago=1)
    assert "badge-pr" not in page(client, second)


def test_an_old_workout_keeps_the_records_it_had_that_day(client):
    sign_up(client)
    template = make_template(client, exercises=BENCH)
    do_workout(client, template, [(100, 8)], days_ago=5)
    second = do_workout(client, template, [(110, 8)], days_ago=3)
    do_workout(client, template, [(120, 8)], days_ago=1)
    assert page(client, second).count("badge-pr") == 1


def test_a_backfilled_earlier_workout_is_measured_against_what_came_before_it(client):
    sign_up(client)
    template = make_template(client, exercises=BENCH)
    do_workout(client, template, [(100, 8)], days_ago=1)
    older = do_workout(client, template, [(90, 8)], days_ago=5)
    assert "badge-pr" not in page(client, older)


def test_two_heavier_sets_in_one_workout_each_beat_the_one_before(client):
    sign_up(client)
    template = make_template(client, exercises=BENCH)
    do_workout(client, template, [(100, 8)], days_ago=3)
    second = do_workout(client, template, [(105, 8), (110, 8), (110, 8)], days_ago=1)
    assert page(client, second).count("badge-pr") == 2


def test_bodyweight_sets_are_never_flagged(client):
    sign_up(client)
    template = make_template(client, exercises=[("Barbell Bench Press", 3, 8, 12)])
    do_workout(client, template, [(0, 5)], days_ago=3)
    second = do_workout(client, template, [(0, 20)], days_ago=1)
    assert "badge-pr" not in page(client, second)


def test_active_workout_flags_a_new_record_as_it_is_logged(client):
    sign_up(client)
    template = make_template(client, exercises=BENCH)
    do_workout(client, template, [(100, 8)], days_ago=3)
    start(client, template)
    workout = latest_session()
    log_set(client, workout, workout.items[0], weight=100, reps=8)
    assert "badge-pr" not in page(client, workout.id)
    log_set(client, workout, workout.items[0], weight=105, reps=8)
    assert page(client, workout.id).count("badge-pr") == 1


def test_records_only_use_the_users_own_history(client):
    sign_up(client, "olivia")
    template = make_template(client, exercises=BENCH)
    do_workout(client, template, [(300, 5)], days_ago=3)
    client.post("/auth/logout")
    sign_up(client, "brendan")
    template = make_template(client, "Brendan Bench", exercises=BENCH)
    do_workout(client, template, [(100, 8)], days_ago=2)
    second = do_workout(client, template, [(105, 8)], days_ago=1)
    assert page(client, second).count("badge-pr") == 1


def test_progress_page_shows_current_records(client):
    sign_up(client)
    template = make_template(client, exercises=BENCH)
    do_workout(client, template, [(100, 8)], days_ago=3)
    do_workout(client, template, [(110, 5)], days_ago=1)
    html = client.get(f"/progress/?exercise_id={exercise_id('Barbell Bench Press')}").data.decode()
    assert "Personal records" in html
    assert "110 lb" in html
    assert (date.today() - timedelta(days=1)).isoformat() in html
    assert "128.3 lb" in html  # 110 x (1 + 5/30) = 128.33


def test_progress_page_without_a_chosen_exercise_has_no_records_card(client):
    sign_up(client)
    assert "Personal records" not in client.get("/progress/").data.decode()
