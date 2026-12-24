
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required

from extensions import db, oauth
from models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("index"))

        flash("Invalid email or password.")

    return render_template("login.html")


@auth_bp.route("/register", methods=["POST"])
def register():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not name or not email or not password:
        flash("Please fill in all fields.")
        return redirect(url_for("auth.login"))

    if password != confirm_password:
        flash("Passwords do not match.")
        return redirect(url_for("auth.login"))

    if len(password) < 8:
        flash("Password must contain at least 8 characters.")
        return redirect(url_for("auth.login"))

    if User.query.filter_by(email=email).first():
        flash("An account with this email already exists.")
        return redirect(url_for("auth.login"))

    user = User(name=name, email=email)
    user.set_password(password)

    db.session.add(user)
    db.session.commit()

    login_user(user)
    return redirect(url_for("index"))


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for("auth.login"))


@auth_bp.route("/google")
def google_login():
    return oauth.google.authorize_redirect(
        url_for("auth.google_callback", _external=True)
    )


@auth_bp.route("/google/callback")
def google_callback():
    token = oauth.google.authorize_access_token()
    user_info = token.get("userinfo")

    if not user_info:
        user_info = oauth.google.userinfo()

    email = user_info.get("email", "").strip().lower()
    google_id = user_info.get("sub")
    name = user_info.get("name", "Google User")

    if not email or not google_id or not user_info.get("email_verified"):
        flash("Google account email could not be verified.")
        return redirect(url_for("auth.login"))

    user = User.query.filter_by(email=email).first()

    if not user:
        user = User(name=name, email=email, google_id=google_id)
        db.session.add(user)
    elif not user.google_id:
        user.google_id = google_id

    db.session.commit()
    login_user(user)

    return redirect(url_for("index"))


@auth_bp.route("/forgot-password")
def forgot_password():
    return (
        "Password reset email setup will be completed in the next step.",
        501
    )
