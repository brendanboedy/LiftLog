"""Profile pages. Both only ever touch the logged-in user's own account (NFR-2, NFR-3)."""
from flask import flash, redirect, render_template, url_for
from flask_login import current_user, login_required, logout_user

from app.extensions import db
from app.models import Exercise, User
from app.profile import bp
from app.profile.forms import ChangePasswordForm, DeleteAccountForm, ProfileForm


@bp.route("/", methods=["GET", "POST"])
@login_required
def edit():
    """FR-4: view and update the profile. The form starts filled in with the saved values."""
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.goal_type = form.goal_type.data or None
        current_user.experience_level = form.experience_level.data or None
        current_user.body_weight = form.body_weight.data
        current_user.age = form.age.data
        current_user.gender = form.gender.data or None
        if form.theme.data:
            current_user.theme = form.theme.data
        db.session.commit()
        flash("Profile saved.", "success")
        return redirect(url_for("profile.edit"))
    return render_template("profile/edit.html", form=form)


@bp.route("/password", methods=["GET", "POST"])
@login_required
def change_password():
    """FR-5: change the password after re-entering the current one."""
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            form.current_password.errors.append("Your current password is incorrect.")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("Your password was changed.", "success")
            return redirect(url_for("profile.edit"))
    return render_template("profile/password.html", form=form)


@bp.route("/delete", methods=["GET", "POST"])
@login_required
def delete_account():
    """FR-6: permanently delete the account and everything it owns.

    The password must be entered again. Deleting the user also deletes their
    workouts (with their exercises and sets) and routines (with their exercises)
    through the model cascades, so each row is deleted exactly once. Custom
    exercises are removed here by hand so they are gone even on a database that
    doesn't enforce foreign keys (SQLite).
    """
    form = DeleteAccountForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.password.data):
            form.password.errors.append("That password is incorrect.")
        else:
            user = db.session.get(User, current_user.id)
            user_id = user.id
            logout_user()
            db.session.delete(user)
            # Workouts and routines are deleted first, so nothing still uses
            # the custom exercises when they are removed.
            db.session.flush()
            db.session.execute(db.delete(Exercise).where(Exercise.created_by == user_id))
            db.session.commit()
            flash("Your account and all of its data were deleted.", "info")
            return redirect(url_for("main.index"))
    return render_template("profile/delete.html", form=form)
