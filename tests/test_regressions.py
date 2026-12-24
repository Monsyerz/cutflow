import unittest
from unittest.mock import patch

from app import create_app


class RegressionTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app(
            dict(TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite://")
        ).test_client()

    def post(self, stock="1", length="1", quantity="1"):
        body = f'{{"stock_length":{stock},"cuts":[{{"length":{length},"quantity":{quantity}}}]}}'
        return self.client.post(
            "/api/optimize", data=body, content_type="application/json"
        )

    def invalid(self, response, code=400):
        self.assertEqual(response.status_code, code)
        self.assertIsInstance(response.get_json()["error"], str)

    def test_boolean(self):
        self.invalid(self.post("true"))
        self.invalid(self.post(length="true"))

    def test_large_integer(self):
        self.invalid(self.post("1" + "0" * 400))
        self.invalid(self.post(length="1" + "0" * 400))

    def test_overflowing_total(self):
        self.invalid(self.post("1e308", "1e308", "2"))

    def test_total(self):
        self.assertEqual(self.post("1", "0.1", "3").get_json()["total_cut_length"], 0.3)

    def test_precise_string(self):
        self.invalid(self.post(length='"1.00000000000000001"'))

    def test_precise_literal(self):
        self.invalid(self.post(length="1.00000000000000001"))

    def test_malformed(self):
        self.invalid(
            self.client.post("/api/optimize", data="{", content_type="application/json")
        )

    def test_media_type(self):
        self.invalid(
            self.client.post("/api/optimize", data="{}", content_type="text/plain"), 415
        )

    def test_limits(self):
        for value in [
            "1000000",
            "1e-7",
            "1e9999999999999999999999",
            "null",
            "[]",
            "{}",
            "NaN",
            "Infinity",
        ]:
            with self.subTest(value=value):
                self.invalid(self.post(value))
        self.assertEqual(
            self.post("999999.999999", "999999.999999", "1000").get_json()[
                "total_cut_length"
            ],
            999999999.999,
        )
        self.assertEqual(self.post('"0.000001"', "1e-6").get_json()["waste"], 0)

    def test_failure_is_generic(self):
        with (
            self.assertLogs("app", level="ERROR") as logs,
            patch("app.services.optimize_cuts", side_effect=RuntimeError("private")),
        ):
            response = self.post()
        self.invalid(response, 500)
        self.assertNotIn(b"private", response.data)

        self.assertNotIn("private", str(logs.output))

    def test_missing_fields_and_wrong_types(self):
        for row in [
            {"quantity": 1},
            {"length": 1},
            {"length": None, "quantity": 1},
            {"length": "1_0", "quantity": 1},
        ]:
            self.invalid(
                self.client.post(
                    "/api/optimize", json={"stock_length": 20, "cuts": [row]}
                )
            )
        for q in ["true", "null", '"1"', "-1", "1.0"]:
            self.invalid(self.post(quantity=q))
        self.invalid(
            self.client.post(
                "/api/optimize", json={"cuts": [{"length": 1, "quantity": 1}]}
            )
        )

    def test_too_many_rows(self):
        self.invalid(
            self.client.post(
                "/api/optimize",
                json={"stock_length": 1, "cuts": [{"length": 1, "quantity": 1}] * 1001},
            )
        )

    def test_api_does_not_persist(self):
        from app.db_models import OptimizationResult
        from app.extensions import db

        with self.client.application.app_context():
            db.create_all()
            self.assertEqual(self.post().status_code, 200)
            self.assertEqual(OptimizationResult.query.count(), 0)

    def test_precise_form_and_escaping(self):
        for length in ("1.00000000000000001", '"><script>alert(1)</script>'):
            response = self.client.post(
                "/", data=dict(stock_length="1", cut_length=length, quantity="1")
            )
            self.assertNotIn(b"<script>alert", response.data)
            self.assertIn(b"error-message", response.data)
