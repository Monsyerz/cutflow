import os

from dotenv import load_dotenv
from flask import Flask
from sqlalchemy.engine import URL

from app.extensions import csrf, db, migrate


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=262144, SESSION_COOKIE_SAMESITE="Lax", DEBUG=False
    )
    if test_config is None:
        load_dotenv()
        mode = os.getenv("CUTFLOW_ENV", "production")
        if mode not in {"development", "production"}:
            raise RuntimeError("Unknown CUTFLOW_ENV")
        secret = os.environ["SECRET_KEY"]
        if len(secret) < 32:
            raise RuntimeError("SECRET_KEY requires at least 32 characters")
        for key in ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME"):
            if not os.environ.get(key):
                raise RuntimeError(f"Missing {key}")
        app.config.update(
            SECRET_KEY=secret,
            SESSION_COOKIE_SECURE=mode == "production",
            SQLALCHEMY_ENGINE_OPTIONS={
                "pool_pre_ping": True,
                "connect_args": {"connect_timeout": 5},
            },
            SQLALCHEMY_DATABASE_URI=URL.create(
                drivername="postgresql+psycopg",
                username=os.environ["DB_USER"],
                password=os.environ["DB_PASSWORD"],
                host=os.environ["DB_HOST"],
                port=int(os.environ["DB_PORT"]),
                database=os.environ["DB_NAME"],
            ),
        )
    else:
        if test_config.get("TESTING"):
            app.config["WTF_CSRF_ENABLED"] = False
        app.config.update(test_config)
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    from app.routes import main

    app.register_blueprint(main)
    return app
