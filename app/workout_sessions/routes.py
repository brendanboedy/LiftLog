"""Workout session pages (FR-22 to FR-31).

A session is either in progress (the user is working out and logging sets)
or completed (part of their history). A user has at most one in-progress
session at a time. Completed sessions can be viewed and deleted, not changed.

Sessions are private: every page needs a login (NFR-3) and someone else's
session answers "404 Not Found". Pages that change data only accept POST.
"""
from datetime import date

from flask import Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Exercise, SetEntry, WorkoutSession, WorkoutSessionExercise, WorkoutTemplate
from app.progress.records import record_sets
from app.workout_sessions import bp
from app.workout_sessions.export import history_csv
from app.workout_sessions.forms import FinishForm, SessionExerciseForm, SetForm
from app.workout_sessions.suggestions import suggestions_for

EMPTY_SESSION_NAME = "Quick workout"


# ---------- helpers ----------

def own_session_or_404(session_id):
    workout = db.session.get(WorkoutSession, session_id)
    if workout is None or not workout.is_owned_by(current_user):
        abort(404)
    return workout


def in_progress_session_or_404(session_id):
    """Like own_session_or_404, but a finished workout can't be changed (400 Bad Request)."""
    workout = own_session_or_404(session_id)
    if workout.completed:
        abort(400)
    return workout


def session_item_or_404(workout, item_id):
    item = db.session.get(WorkoutSessionExercise, item_id)
    if item is None or item.session_id != workout.id:
        abort(404)
    return item


def set_entry_or_404(workout, set_id):
    entry = db.session.get(SetEntry, set_id)
    if entry is None or entry.session_exercise.session_id != workout.id:
        abort(404)
    return entry


def exercise_choices():
    """Exercises the user can see, minus archived ones (FR-13)."""
    exercises = db.session.execute(
        Exercise.visible_to(current_user)
        .where(Exercise.is_archived.is_(False))
        .order_by(Exercise.name)
    ).scalars()
    return [("", "Choose an exercise...")] + [
        (exercise.id, f"{exercise.name} ({exercise.muscle_group}, {exercise.equipment_type})")
        for exercise in exercises
    ]


def make_exercise_form():
    form = SessionExerciseForm()
    form.exercise_id.choices = exercise_choices()
    return form


def set_prefix(item):
    """Each exercise on the workout page has its own "add a set" form. A prefix
    (set12-weight, set12-reps...) keeps their boxes apart."""
    return f"set{item.id}"


def blank_set_form(item, previous=None):
    """An "add a set" form, filled in with the last set's numbers to save typing."""
    # formdata=None: start empty instead of reading what was just submitted
    form = SetForm(formdata=None, prefix=set_prefix(item))
    if item.sets:
        form.weight.data = item.sets[-1].weight
        form.reps.data = item.sets[-1].reps
    elif previous is not None:
        form.weight.data = previous.weight
        form.reps.data = previous.reps
    return form


def last_sets(user, exercise_ids):
    """The most recent set `user` logged for each exercise, in a completed workout.

    Returns {exercise_id: SetEntry}. Used for the "Last time: 135 lb x 8" hint and
    to pre-fill the weight and reps boxes. Only the user's own finished workouts count.

    One small query per exercise in today's workout, each returning a single row,
    so the page doesn't get slower as the user's history grows.
    """
    previous = {}
    for exercise_id in exercise_ids:
        entry = db.session.execute(
            db.select(SetEntry)
            .join(WorkoutSessionExercise).join(WorkoutSession)
            .where(WorkoutSession.user_id == user.id,
                   WorkoutSession.completed.is_(True),
                   WorkoutSessionExercise.exercise_id == exercise_id)
            # Newest workout first; within it, the last exercise slot and the last set.
            .order_by(WorkoutSession.date_performed.desc(), WorkoutSession.id.desc(),
                      WorkoutSessionExercise.order_index.desc(), SetEntry.set_number.desc())
            .limit(1)
        ).scalar_one_or_none()
        if entry is not None:
            previous[exercise_id] = entry
    return previous


def render_workout(workout, set_forms=None, exercise_form=None, status=200):
    """The in-progress workout page. set_forms can replace one exercise's form to show its errors."""
    previous_sets = last_sets(current_user, {item.exercise_id for item in workout.items})
    forms = {item.id: blank_set_form(item, previous_sets.get(item.exercise_id)) for item in workout.items}
    forms.update(set_forms or {})
    return render_template(
        "workout_sessions/active.html",
        workout=workout,
        set_forms=forms,
        previous_sets=previous_sets,
        suggestions=suggestions_for(current_user, workout.items),
        records=record_sets(current_user, workout),
        exercise_form=exercise_form or make_exercise_form(),
    ), status


def back_to(workout):
    return redirect(url_for("workout_sessions.detail", session_id=workout.id))


def add_to_session(workout, exercise_id, template_item=None):
    item = WorkoutSessionExercise(exercise_id=exercise_id, order_index=len(workout.items) + 1)
    if template_item is not None:
        item.target_sets = template_item.target_sets
        item.rep_range_min = template_item.rep_range_min
        item.rep_range_max = template_item.rep_range_max
    workout.items.append(item)


# ---------- history and starting ----------

@bp.route("/")
@login_required
def history():
    """FR-29: completed sessions, most recent first.

    The page shows each workout's exercise and set counts. selectinload fetches
    the exercises and sets of every listed workout in one extra query each,
    instead of one query per workout (and per exercise) while the page renders.
    """
    workouts = db.session.execute(
        db.select(WorkoutSession)
        .where(WorkoutSession.user_id == current_user.id, WorkoutSession.completed.is_(True))
        .order_by(WorkoutSession.date_performed.desc(), WorkoutSession.id.desc())
        .options(selectinload(WorkoutSession.items).selectinload(WorkoutSessionExercise.sets))
    ).scalars().all()
    return render_template(
        "workout_sessions/history.html",
        workouts=workouts,
        active=WorkoutSession.active_for(current_user),
    )


@bp.route("/export.csv")
@login_required
def export_csv():
    """FR-40: download every set from the user's completed workouts as a CSV file.

    "attachment" makes the browser save the file instead of showing it, and the
    file name has today's date so repeated downloads don't overwrite each other.
    """
    filename = f"liftlog-workouts-{date.today().isoformat()}.csv"
    return Response(
        history_csv(current_user),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@bp.route("/start", methods=["POST"])
@login_required
def start():
    """FR-22: start from one of the user's templates or a predefined one (copying
    its exercises), or FR-23: start an empty workout when no template is chosen."""
    active = WorkoutSession.active_for(current_user)
    if active is not None:
        flash("Finish or cancel this workout before starting another one.", "info")
        return back_to(active)

    template_id = request.form.get("template_id", "")
    if template_id:
        template = db.session.get(WorkoutTemplate, int(template_id)) if template_id.isdigit() else None
        if template is None or not template.is_startable_by(current_user):
            abort(404)
        workout = WorkoutSession(user_id=current_user.id, template_id=template.id, name=template.name)
        for template_item in template.items:
            add_to_session(workout, template_item.exercise_id, template_item)
    else:
        workout = WorkoutSession(user_id=current_user.id, name=EMPTY_SESSION_NAME)

    db.session.add(workout)
    db.session.commit()
    flash(f"Started {workout.name}. Log each set as you go.", "success")
    return back_to(workout)


@bp.route("/<int:session_id>")
@login_required
def detail(session_id):
    """In progress: the workout page (FR-24). Completed: what was done (FR-30)."""
    workout = own_session_or_404(session_id)
    if workout.completed:
        return render_template("workout_sessions/detail.html", workout=workout,
                               records=record_sets(current_user, workout))
    return render_workout(workout)


# ---------- exercises in the session (FR-23, FR-26) ----------

@bp.route("/<int:session_id>/exercises", methods=["POST"])
@login_required
def add_exercise(session_id):
    """Add an exercise to this workout only - the template is not changed (FR-26)."""
    workout = in_progress_session_or_404(session_id)
    form = make_exercise_form()
    if form.validate_on_submit():
        add_to_session(workout, form.exercise_id.data)
        db.session.commit()
        flash("Exercise added.", "success")
        return back_to(workout)
    return render_workout(workout, exercise_form=form)


@bp.route("/<int:session_id>/exercises/<int:item_id>/remove", methods=["POST"])
@login_required
def remove_exercise(session_id, item_id):
    """Take an exercise (and any sets logged for it) out of this workout (FR-26)."""
    workout = in_progress_session_or_404(session_id)
    item = session_item_or_404(workout, item_id)
    name = item.exercise.name
    workout.items.remove(item)
    workout.renumber()
    db.session.commit()
    flash(f"Removed {name} from this workout.", "info")
    return back_to(workout)


@bp.route("/<int:session_id>/exercises/<int:item_id>/move", methods=["POST"])
@login_required
def move_exercise(session_id, item_id):
    """Move an exercise one place up or down in this workout only (FR-26).

    Swaps it with its neighbour. Its sets stay with it, and the template the
    workout was started from is not changed.
    """
    workout = in_progress_session_or_404(session_id)
    item = session_item_or_404(workout, item_id)
    items = sorted(workout.items, key=lambda row: row.order_index)
    position = items.index(item)
    direction = request.form.get("direction")
    if direction == "up":
        other = position - 1
    elif direction == "down":
        other = position + 1
    else:
        abort(400)
    if 0 <= other < len(items):  # moving the first one up (or last one down) does nothing
        items[position], items[other] = items[other], items[position]
        for number, row in enumerate(items, start=1):
            row.order_index = number
        db.session.commit()
    return back_to(workout)


# ---------- sets (FR-24, FR-25) ----------

@bp.route("/<int:session_id>/exercises/<int:item_id>/sets", methods=["POST"])
@login_required
def add_set(session_id, item_id):
    """FR-24: record a set for an exercise in the active session."""
    workout = in_progress_session_or_404(session_id)
    item = session_item_or_404(workout, item_id)
    form = SetForm(prefix=set_prefix(item))
    if form.validate_on_submit():
        item.sets.append(SetEntry(
            set_number=len(item.sets) + 1,
            weight=form.weight.data,
            reps=form.reps.data,
            notes=form.notes.data or None,
        ))
        db.session.commit()
        return back_to(workout)
    return render_workout(workout, set_forms={item.id: form})


@bp.route("/<int:session_id>/sets/<int:set_id>/edit", methods=["GET", "POST"])
@login_required
def edit_set(session_id, set_id):
    """FR-25: fix a set's weight, reps or notes."""
    workout = in_progress_session_or_404(session_id)
    entry = set_entry_or_404(workout, set_id)
    form = SetForm(obj=entry)
    form.submit.label.text = "Save set"
    if form.validate_on_submit():
        entry.weight = form.weight.data
        entry.reps = form.reps.data
        entry.notes = form.notes.data or None
        db.session.commit()
        flash("Set updated.", "success")
        return back_to(workout)
    return render_template("workout_sessions/edit_set.html", form=form, workout=workout, entry=entry)


@bp.route("/<int:session_id>/sets/<int:set_id>/delete", methods=["POST"])
@login_required
def delete_set(session_id, set_id):
    """FR-25: delete a set. The sets after it move up a number."""
    workout = in_progress_session_or_404(session_id)
    entry = set_entry_or_404(workout, set_id)
    item = entry.session_exercise
    item.sets.remove(entry)
    item.renumber_sets()
    db.session.commit()
    flash("Set deleted.", "info")
    return back_to(workout)


# ---------- finishing, cancelling, deleting ----------

@bp.route("/<int:session_id>/finish", methods=["GET", "POST"])
@login_required
def finish(session_id):
    """FR-27: mark the workout completed with its date, duration, energy and notes."""
    workout = in_progress_session_or_404(session_id)
    form = FinishForm()
    if request.method == "GET":
        form.duration_minutes.data = workout.minutes_so_far()  # a suggestion the user can change
    if form.validate_on_submit():
        workout.date_performed = form.date_performed.data
        workout.duration_minutes = form.duration_minutes.data
        workout.energy_rating = form.energy_rating.data
        workout.notes = form.notes.data or None
        workout.completed = True
        db.session.commit()
        flash("Workout saved. Nice work!", "success")
        return back_to(workout)
    return render_template("workout_sessions/finish.html", form=form, workout=workout)


@bp.route("/<int:session_id>/delete", methods=["GET", "POST"])
@login_required
def delete(session_id):
    """GET asks "are you sure?", POST deletes.

    In progress: this is cancelling the workout (FR-28).
    Completed: this removes it from the history (FR-31).
    Either way its exercises and sets are deleted too; the template is not touched.
    """
    workout = own_session_or_404(session_id)
    if request.method == "POST":
        was_completed = workout.completed
        db.session.delete(workout)
        db.session.commit()
        flash("Workout deleted." if was_completed else "Workout cancelled.", "info")
        return redirect(url_for("workout_sessions.history"))
    return render_template("workout_sessions/confirm_delete.html", workout=workout)
