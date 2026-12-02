"""Personal records: the heaviest weight and the best estimated one-rep max.

A set is a record when it beats every earlier set the user logged for that
exercise in a completed workout. The very first time someone does an exercise
nothing is flagged, because there is nothing to beat yet. Bodyweight sets
(weight 0) are never flagged. Only the user's own workouts count (NFR-2).
"""
from app.extensions import db
from app.models import SetEntry, WorkoutSession, WorkoutSessionExercise


def estimated_one_rep_max(weight, reps):
    """Epley formula: weight x (1 + reps / 30). One rep is the weight itself."""
    return weight if reps == 1 else weight * (1 + reps / 30)


def record_sets(user, workout):
    """{set id: "weight" or "1rm"} for the sets in `workout` that set a record.

    "weight" means a heavier weight than ever before; "1rm" means a better
    estimated one-rep max (more reps at the same weight, for example).
    For a finished workout only earlier workouts count as history, so an old
    workout keeps the records it had on the day. One query for the history.
    """
    query = (
        db.select(
            WorkoutSessionExercise.exercise_id,
            db.func.max(SetEntry.weight),
            db.func.max(db.case(
                (SetEntry.reps == 1, SetEntry.weight),
                else_=SetEntry.weight * (1 + SetEntry.reps / 30.0),
            )),
        )
        .join(SetEntry, SetEntry.session_exercise_id == WorkoutSessionExercise.id)
        .join(WorkoutSession, WorkoutSession.id == WorkoutSessionExercise.session_id)
        .where(WorkoutSession.user_id == user.id, WorkoutSession.completed.is_(True),
               WorkoutSession.id != workout.id, SetEntry.weight > 0)
        .group_by(WorkoutSessionExercise.exercise_id)
    )
    if workout.completed:
        query = query.where(db.or_(
            WorkoutSession.date_performed < workout.date_performed,
            db.and_(WorkoutSession.date_performed == workout.date_performed,
                    WorkoutSession.id < workout.id),
        ))
    best = {exercise_id: (weight, one_rm) for exercise_id, weight, one_rm in db.session.execute(query)}
    has_history = set(best)

    records = {}
    for item in workout.items:
        for entry in item.sets:
            if entry.weight <= 0:
                continue
            one_rm = estimated_one_rep_max(entry.weight, entry.reps)
            top_weight, top_one_rm = best.get(item.exercise_id, (0, 0))
            if item.exercise_id in has_history:
                if entry.weight > top_weight:
                    records[entry.id] = "weight"
                elif one_rm > top_one_rm:
                    records[entry.id] = "1rm"
            best[item.exercise_id] = (max(top_weight, entry.weight), max(top_one_rm, one_rm))
    return records


def best_records(user, exercise_id):
    """The user's current records for one exercise, or None if they have no weighted sets.

    {"weight": lb, "weight_date": date, "one_rm": lb, "one_rm_date": date}
    """
    rows = db.session.execute(
        db.select(SetEntry.weight, SetEntry.reps, WorkoutSession.date_performed)
        .join(WorkoutSessionExercise, WorkoutSessionExercise.id == SetEntry.session_exercise_id)
        .join(WorkoutSession, WorkoutSession.id == WorkoutSessionExercise.session_id)
        .where(WorkoutSession.user_id == user.id, WorkoutSession.completed.is_(True),
               WorkoutSessionExercise.exercise_id == exercise_id, SetEntry.weight > 0)
        .order_by(WorkoutSession.date_performed, WorkoutSession.id, SetEntry.id)
    ).all()
    if not rows:
        return None
    heaviest = best_one_rm = None
    for weight, reps, performed in rows:
        # >= so a tie moves the date to the newest time the user matched it
        if heaviest is None or weight >= heaviest[0]:
            heaviest = (weight, performed)
        one_rm = estimated_one_rep_max(weight, reps)
        if best_one_rm is None or one_rm >= best_one_rm[0]:
            best_one_rm = (one_rm, performed)
    return {"weight": heaviest[0], "weight_date": heaviest[1],
            "one_rm": best_one_rm[0], "one_rm_date": best_one_rm[1]}
