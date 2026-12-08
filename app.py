from importlib import import_module

from flask import Flask, render_template

import models  # noqa: F401  (loads the tables so create_all() can see them)
from config import Config
from extensions import csrf, db, login_manager

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager.init_app(app)
csrf.init_app(app)

# Where to send visitors who are not logged in ("auth" is the login blueprint's name).
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "warning"

# Every route file defines a Blueprint named `bp`.
# A file that a teammate has not pushed yet is skipped, so the app runs from day one.
ROUTE_MODULES = ["routes_auth", "routes_profile", "routes_posts", "routes_requests"]

for module_name in ROUTE_MODULES:
    try:
        module = import_module(module_name)
    except ModuleNotFoundError as error:
        if error.name != module_name:
            raise  # a package inside that file is missing: show the real error
        continue  # the file does not exist yet
    app.register_blueprint(module.bp)

# Create the tables the first time the app starts.
with app.app_context():
    db.create_all()


# Temporary landing page. docs/routes.md puts "/" in routes_requests.py, so this
# only exists until that file defines it (then it is skipped automatically).
if not any(rule.rule == "/" for rule in app.url_map.iter_rules()):

    @app.route("/")
    def home():
        return render_template("base.html")
