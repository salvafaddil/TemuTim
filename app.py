
from importlib import import_module

from flask import Flask, render_template, redirect, url_for
from flask_login import current_user

import models  # noqa: F401
from config import Config
from extensions import csrf, db, login_manager

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager.init_app(app)
csrf.init_app(app)

# Login configuration
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "warning"

# Register route blueprints
ROUTE_MODULES = [
    "routes_auth",
    "routes_profile",
    "routes_posts",
    "routes_requests"
]

for module_name in ROUTE_MODULES:
    try:
        module = import_module(module_name)
    except ModuleNotFoundError as error:
        if error.name != module_name:
            raise
        continue

    app.register_blueprint(module.bp)

# Create database tables
with app.app_context():
    db.create_all()


# Landing page
if not any(rule.rule == "/" for rule in app.url_map.iter_rules()):

    @app.route("/")
    def home():
        if current_user.is_authenticated:
            return redirect(url_for("posts.browse_posts"))

        return render_template("home.html")


if __name__ == "__main__":
    app.run(debug=True)
