"""Suggest what to lift next for each exercise in a workout (FR-33).

The rule is "double progression": work inside the rep range, and once every
set at your heaviest weight reaches the top of the range, add weight and start
back at the bottom. The user's goal and experience level (profile, FR-4) only
change the default rep range and the size of the weight jump. Nothing is saved:
the suggestion is worked out from the user's last completed workout each time.
"""
from collections import namedtuple

from app.extensions import db
from app.models import SetEntry, WorkoutSession, WorkoutSessionExercise

Suggestion = namedtuple("Suggestion", "weight reps reason")

# Used when a workout exercise has no plan from a routine.
DEFAULT_REP_RANGE = (8, 12)
GOAL_REP_RANGES = {
    "Get stronger": (3, 6),
    "Build muscle": (8, 12),
    "Lose fat": (10, 15),
    "Improve endurance": (12, 20),
    "General fitness": (8, 12),
}
LOWER_BODY = {"Quadriceps", "Hamstrings", "Glutes", "Calves"}
SMALL_LOAD_EQUIPMENT = {"Dumbbell", "Kettlebell", "Resistance Band"}


def weight_text(weight):
    return f"{weight:g}"


def round_to_plate(weight):
    """Round to the nearest 2.5 lb, the smallest jump most gyms can make."""
    return round(weight / 2.5) * 2.5


def weight_jump(exercise, experience_level=None):
    """How many lb to add when the user is ready: 2.5, 5 or 10."""
    if exercise.movement_type == "Isolation" or exercise.equipment_type in SMALL_LOAD_EQUIPMENT:
        jump = 2.5
    elif exercise.muscle_group in LOWER_BODY and exercise.equipment_type in {"Barbell", "Machine"}:
        jump = 10
    else:
        jump = 5
    if experience_level == "Advanced":
        jump = max(2.5, round_to_plate(jump / 2))
    return jump


def suggest(sets, rep_min, rep_max, jump):
    """The next target from last time's `sets` (a list of (weight, reps)), or None if there are none.

    Only the sets at the heaviest weight count: lighter warm-up sets would
    otherwise hide that the user was ready to move up.
    """
    if not sets:
        return None
    top = max(weight for weight, _ in sets)
    reps_at_top = [reps for weight, reps in sets if weight == top]
    worst = min(reps_at_top)
    if top == 0:
        # Bodyweight: only reps can go up.
        target = worst + 1
        return Suggestion(0, target, f"Last time: {worst} reps at the lowest set. Try {target}.")
    last = f"{weight_text(top)} lb"
    if worst >= rep_max:
        weight = round_to_plate(top + jump)
        return Suggestion(weight, rep_min,
                          f"Every set at {last} reached {rep_max} reps. Add weight and aim for {rep_min}.")
    if worst < rep_min:
        return Suggestion(top, rep_min,
                          f"A set at {last} fell below {rep_min} reps. Stay at this weight and aim for {rep_min}.")
    target = min(rep_max, worst + 1)
    return Suggestion(top, target, f"Last time your lowest set at {last} was {worst} reps. Aim for {target}.")


def last_session_sets(user, exercise_id):
    """[(weight, reps), ...] for `exercise_id` in the user's most recent completed workout that had it."""
    latest = (
        db.select(WorkoutSession.id)
        .join(WorkoutSessionExercise, WorkoutSessionExercise.session_id == WorkoutSession.id)
        .join(SetEntry, SetEntry.session_exercise_id == WorkoutSessionExercise.id)
        .where(WorkoutSession.user_id == user.id, WorkoutSession.completed.is_(True),
               WorkoutSessionExercise.exercise_id == exercise_id)
        .order_by(WorkoutSession.date_performed.desc(), WorkoutSession.id.desc())
        .limit(1)
        .scalar_subquery()
    )
    rows = db.session.execute(
        db.select(SetEntry.weight, SetEntry.reps)
        .join(WorkoutSessionExercise, WorkoutSessionExercise.id == SetEntry.session_exercise_id)
        .where(WorkoutSessionExercise.session_id == latest,
               WorkoutSessionExercise.exercise_id == exercise_id)
    ).all()
    return [(weight, reps) for weight, reps in rows]


def rep_range_for(item, user):
    """The plan's rep range if the exercise came from a routine, else a default from the user's goal."""
    if item.rep_range_min is not None and item.rep_range_max is not None:
        return item.rep_range_min, item.rep_range_max
    return GOAL_REP_RANGES.get(user.goal_type, DEFAULT_REP_RANGE)


def suggestions_for(user, items):
    """{session exercise id: Suggestion} for the items that have history. One small query each."""
    result = {}
    for item in items:
        rep_min, rep_max = rep_range_for(item, user)
        suggestion = suggest(last_session_sets(user, item.exercise_id), rep_min, rep_max,
                             weight_jump(item.exercise, user.experience_level))
        if suggestion is not None:
            result[item.id] = suggestion
    return result
