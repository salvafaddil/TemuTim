import os


class Config:
    # The secret key is read from the environment so it never lands on GitHub.
    SECRET_KEY = os.environ.get("SECRET_KEY")

    # A relative SQLite path is created inside the `instance/` folder:
    # instance/temutim.db (ignored by git).
    SQLALCHEMY_DATABASE_URI = "sqlite:///temutim.db"

    # Emails must end with one of these domains to register.
    # This only checks the text; emails are NOT verified.
    ALLOWED_EMAIL_DOMAINS = ("ui.ac.id",)


if not Config.SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY is not set. Follow 'Set the secret key' in docs/development-setup.md."
    )
