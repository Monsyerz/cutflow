import os
import re
import unittest
from unittest.mock import patch

from app import create_app
from app.extensions import db


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            dict(
                TESTING=True,
                SECRET_KEY="tests",
                SQLALCHEMY_DATABASE_URI="sqlite://",
                WTF_CSRF_ENABLED=True,
            )
        )
        self.client = self.app.test_client()

    def test_csrf_and_submission(self):
        form = dict(stock_length="10", cut_length="4", quantity="2")
        self.assertEqual(self.client.post("/", data=form).status_code, 400)
        token = re.search(
            rb'name="csrf_token" value="([^"]+)"', self.client.get("/").data
        )[1].decode()
        with self.app.app_context():
            db.create_all()
        response = self.client.post("/", data=dict(form, csrf_token=token))
        self.assertIn(b"Total Cuts: 2", response.data)
        self.assertEqual(
            self.client.post(
                "/api/optimize",
                json={"stock_length": 10, "cuts": [{"length": 4, "quantity": 2}]},
            ).status_code,
            200,
        )

    def test_request_limit_and_method(self):
        response = self.client.post(
            "/api/optimize", data=" " * 262145, content_type="application/json"
        )
        self.assertEqual(response.status_code, 413)
        self.assertTrue(response.is_json)
        response = self.client.get("/api/optimize")
        self.assertEqual(response.status_code, 405)
        self.assertIn("POST", response.headers["Allow"])

    def test_health_requires_schema(self):
        self.assertEqual(self.client.get("/health").status_code, 503)
        with self.app.app_context():
            db.create_all()
        self.assertEqual(self.client.get("/health").get_json(), {"status": "ok"})

    @patch("app.load_dotenv")
    def test_production_defaults(self, _):
        with patch.dict(
            os.environ,
            dict(
                DB_HOST="localhost",
                DB_PORT="5432",
                DB_NAME="test",
                DB_USER="test",
                DB_PASSWORD="test",
                SECRET_KEY="short",
            ),
            clear=True,
        ):
            with self.assertRaises(RuntimeError):
                create_app()
            os.environ["SECRET_KEY"] = "x" * 32
            app = create_app()
            self.assertFalse(app.debug)
            self.assertTrue(app.config["SESSION_COOKIE_SECURE"])
            self.assertTrue(app.config["WTF_CSRF_ENABLED"])

            os.environ["DB_PASSWORD"] = ""
            with self.assertRaisesRegex(RuntimeError, "DB_PASSWORD"):
                create_app()
            os.environ["CUTFLOW_ENV"] = "unknown"
            with self.assertRaisesRegex(RuntimeError, "CUTFLOW_ENV"):
                create_app()
