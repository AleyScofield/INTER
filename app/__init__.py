import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///smart_shelf.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        DEBUG=os.getenv("FLASK_DEBUG", "0") == "1",
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from .models import ensure_default_product
    from .schema import upgrade_sqlite
    from .routes import api
    app.register_blueprint(api)

    with app.app_context():
        upgrade_sqlite()
        db.create_all()
        ensure_default_product()

    return app
