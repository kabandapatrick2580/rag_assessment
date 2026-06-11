"""
SQLAlchemy database handle.

A single shared `db` object is created here and initialised against the Flask
app inside the application factory (`app.create_app`). Keeping it in its own
module avoids circular imports between `app.py` and `models.py`.
"""

from flask_sqlalchemy import SQLAlchemy

# Shared SQLAlchemy instance. Import this wherever you need `db.session`.
db = SQLAlchemy()
