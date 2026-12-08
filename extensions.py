# Shared Flask extensions.
# They are created here (not in app.py) so every file can import them
# without circular imports: `from extensions import db`.
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()              # the database
login_manager = LoginManager()  # remembers who is logged in
csrf = CSRFProtect()           # protects every POST form (see docs/development-setup.md)
