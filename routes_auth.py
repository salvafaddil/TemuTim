
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from flask_login import (
    current_user,
    login_required,
    login_user,
    logout_user,
)

from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, ValidationError

from extensions import db
from models import User


bp = Blueprint("auth", __name__)


def is_ui_email(email):
    if "@" not in email:
        return False

    local_part, domain = email.rsplit("@", 1)

    if not local_part:
        return False

    allowed_domains = current_app.config["ALLOWED_EMAIL_DOMAINS"]

    return any(
        domain == d or domain.endswith("." + d)
        for d in allowed_domains
    )


def is_safe_next_url(target):
    return bool(target) and target.startswith("/") and not target.startswith("//")


class RegisterForm(FlaskForm):
    name = StringField(
        "Name",
        validators=[DataRequired(message="Name is required.")]
    )

    email = StringField(
        "UI Email",
        validators=[DataRequired(message="Email is required.")]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired(message="Password is required.")]
    )

    submit = SubmitField("Register")

    def validate_email(self, field):
        email = field.data.strip().lower()

        if not is_ui_email(email):
            raise ValidationError(
                "Please use an email ending in ui.ac.id."
            )

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            raise ValidationError(
                "This email is already registered."
            )


class LoginForm(FlaskForm):
    email = StringField(
        "UI Email",
        validators=[DataRequired(message="Email is required.")]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired(message="Password is required.")]
    )

    submit = SubmitField("Login")


@bp.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("posts.browse_posts"))

    form = RegisterForm()

    if form.validate_on_submit():

        user = User(
            name=form.name.data.strip(),
            email=form.email.data.strip().lower(),
        )

        user.set_password(form.password.data)

        db.session.add(user)
        db.session.commit()

        flash("Account created! Please log in.", "success")

        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("posts.browse_posts"))

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(form.password.data):

            login_user(user)

            flash(f"Welcome back, {user.name}!", "success")

            next_page = request.args.get("next")

            if is_safe_next_url(next_page):
                return redirect(next_page)

            return redirect(url_for("posts.browse_posts"))

        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html", form=form)


@bp.route("/logout")
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "info")

    return redirect("/")
