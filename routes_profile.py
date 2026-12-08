from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from wtforms import IntegerField, SelectField, SelectMultipleField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, NumberRange, Optional

from extensions import db
from models import FACULTIES, RequestStatus, Skill, User

bp = Blueprint("profile", __name__)


def are_teammates(user_a, user_b):
    """Return True if both users are the same person or share a team."""
    if user_a.id == user_b.id:
        return True

    my_posts = set(user_a.posts)
    for join_req in user_a.join_requests:
        if join_req.status == RequestStatus.accepted:
            my_posts.add(join_req.post)

    for post in my_posts:
        if user_b in post.team_members():
            return True

    return False


class EditProfileForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(message="Name is required.")])
    faculty = SelectField(
        "Faculty",
        choices=[("", "-- Select Faculty --")] + [(f, f) for f in FACULTIES],
        validators=[DataRequired(message="Faculty is required.")],
    )
    study_program = StringField("Study Program", validators=[DataRequired(message="Study program is required.")])
    class_year = IntegerField(
        "Class Year",
        validators=[
            DataRequired(message="Class year is required."),
            NumberRange(min=1000, max=9999, message="Enter a four-digit year."),
        ],
    )
    bio = TextAreaField("Bio", validators=[Optional()])
    skills = SelectMultipleField("Skills", coerce=int, validators=[Optional()])
    competition_experience = TextAreaField("Competition Experience", validators=[Optional()])
    contact = StringField("Contact", validators=[DataRequired(message="Contact is required.")])
    submit = SubmitField("Save Profile")


@bp.route("/profile/<int:id>")
@login_required
def view_profile(id):
    user = db.get_or_404(User, id)
    is_owner = current_user.id == user.id
    show_contact = are_teammates(current_user, user)
    return render_template(
        "profile/view.html",
        user=user,
        is_owner=is_owner,
        show_contact=show_contact,
    )


@bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    form = EditProfileForm()
    all_skills = Skill.query.order_by(Skill.name).all()
    form.skills.choices = [(skill.id, skill.name) for skill in all_skills]

    if request.method == "GET":
        form.name.data = current_user.name
        form.faculty.data = current_user.faculty or ""
        form.study_program.data = current_user.study_program or ""
        form.class_year.data = current_user.class_year
        form.bio.data = current_user.bio or ""
        form.skills.data = [skill.id for skill in current_user.skills]
        form.competition_experience.data = current_user.competition_experience or ""
        form.contact.data = current_user.contact or ""

    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        current_user.faculty = form.faculty.data
        current_user.study_program = form.study_program.data.strip()
        current_user.class_year = form.class_year.data
        current_user.bio = form.bio.data.strip() if form.bio.data else None
        current_user.competition_experience = (
            form.competition_experience.data.strip() if form.competition_experience.data else None
        )
        current_user.contact = form.contact.data.strip()

        if form.skills.data:
            current_user.skills = Skill.query.filter(Skill.id.in_(form.skills.data)).all()
        else:
            current_user.skills = []

        db.session.commit()
        flash("Profile updated!", "success")
        return redirect(url_for("profile.view_profile", id=current_user.id))

    return render_template("profile/edit.html", form=form)