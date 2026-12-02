"""Pages for asking the model for a workout and saving it as a routine (FR-33, FR-34, FR-35).

Needs a login (NFR-3). Nothing is saved until the user clicks "Save as routine".
"""
import json

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.ai_suggestions import bp
from app.ai_suggestions.service import (SuggestionError, clean_plan, library_exercises,
                                        missing_required, profile_details, suggest_workout)
from app.extensions import db
from app.models import WorkoutTemplate, WorkoutTemplateExercise

FAILED_MESSAGE = ("We couldn't generate a suggestion right now. Please try again in a moment. "
                  "Everything else in LiftLog still works.")


def render_page(plan=None, exercises=None):
    names = {e.id: e for e in (exercises or [])}
    rows = [{**item, "exercise": names[item["exercise_id"]]} for item in plan or []]
    return render_template(
        "ai_suggestions/suggest.html",
        details=profile_details(current_user), missing=missing_required(current_user),
        rows=rows, plan_json=json.dumps(plan) if plan else "",
    )


@bp.route("/", methods=["GET", "POST"])
@login_required
def suggest():
    """FR-33: show which details will be sent (NFR-6); on POST, ask the model and show the result."""
    if request.method == "POST" and not missing_required(current_user):
        try:
            plan = suggest_workout(current_user)
        except SuggestionError:
            flash(FAILED_MESSAGE, "error")  # FR-35
            return render_page()
        return render_page(plan, library_exercises())
    return render_page()


@bp.route("/save", methods=["POST"])
@login_required
def save():
    """FR-34: save the suggestion as a private routine owned by the user, then open it for editing.

    The plan comes back from the page, so it is checked again exactly like the
    model's own answer: library exercises only, numbers inside the limits.
    """
    try:
        exercises = library_exercises()
        plan = clean_plan({"exercises": json.loads(request.form.get("plan", ""))}, exercises)
    except (SuggestionError, ValueError, TypeError):
        flash("That suggestion could not be saved. Please ask for a new one.", "error")
        return redirect(url_for("ai_suggestions.suggest"))

    template = WorkoutTemplate(
        user_id=current_user.id,
        name=f"Suggested: {current_user.goal_type}",
        description="Suggested for you based on your profile. Edit it any way you like.",
        difficulty=current_user.experience_level or "Beginner",
    )
    for position, item in enumerate(plan, start=1):
        template.items.append(WorkoutTemplateExercise(
            exercise_id=item["exercise_id"], order_index=position, target_sets=item["target_sets"],
            rep_range_min=item["rep_min"], rep_range_max=item["rep_max"],
        ))
    db.session.add(template)
    db.session.commit()
    flash("Saved to your routines. You can edit it like any other routine.", "success")
    return redirect(url_for("workout_templates.detail", template_id=template.id))
