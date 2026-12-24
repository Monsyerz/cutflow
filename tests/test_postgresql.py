import os
import unittest
from uuid import uuid4

from flask_migrate import downgrade, upgrade
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.db_models import OptimizationResult
from app.extensions import db

PORT = os.getenv("CUTFLOW_TEST_PORT")


@unittest.skipUnless(PORT, "requires disposable cutflow_test PostgreSQL service")
class PostgreSQLTests(unittest.TestCase):
    def setUp(self):
        schema = "test_" + uuid4().hex
        url = f"postgresql+psycopg://cutflow_test:temporary-test-only@127.0.0.1:{int(PORT)}/cutflow_test"
        app = create_app(
            dict(
                TESTING=True,
                SECRET_KEY="test",
                SQLALCHEMY_DATABASE_URI=url,
                SQLALCHEMY_ENGINE_OPTIONS={
                    "connect_args": {
                        "options": f"-csearch_path={schema}",
                        "connect_timeout": 4,
                    }
                },
            )
        )
        self.client = app.test_client()
        self.enterContext(app.app_context())
        self.addCleanup(db.engine.dispose)
        with db.engine.begin() as conn:
            conn.execute(text(f"CREATE SCHEMA {schema}"))
        self.addCleanup(self.cleanup_schema, schema)
        self.assertEqual(db.session.scalar(text("select current_schema()")), schema)
        db.session.remove()
        upgrade(revision="2a5e7a14798f")

    def cleanup_schema(self, schema):
        db.session.remove()
        with db.engine.begin() as conn:
            conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))

    def test_invalid_history_blocks_upgrade(self):
        db.session.execute(
            text("INSERT INTO optimization_results (stocks_used) VALUES (9)")
        )
        db.session.commit()
        with self.assertRaises(IntegrityError):
            upgrade()
        self.assertEqual(
            db.session.scalar(text("select stocks_used from optimization_results")), 9
        )
        self.assertEqual(
            db.session.scalar(text("select version_num from alembic_version")),
            "2a5e7a14798f",
        )

    def test_constraints_and_recovery(self):
        upgrade()
        for field, value in [
            ("stocks_used", 0),
            ("waste", -1),
            ("waste", float("nan")),
            ("utilization", 101),
            ("utilization", None),
        ]:
            with self.subTest(field=field, value=value):
                row = OptimizationResult(stocks_used=1, waste=0, utilization=100)
                setattr(row, field, value)
                db.session.add(row)
                with self.assertRaises(IntegrityError):
                    db.session.commit()
                db.session.rollback()
                self.assertEqual(OptimizationResult.query.count(), 0)

    def test_persistence_history_and_query_failure(self):
        upgrade()
        response = self.client.post(
            "/", data=dict(stock_length="10", cut_length="4", quantity="2")
        )
        self.assertIn(b"Total Stocks: 1", response.data)
        db.session.remove()
        row = OptimizationResult.query.one()
        self.assertEqual((row.waste, row.utilization), (2, 80))
        self.assertIn(b"80.00%", self.client.get("/history").data)
        db.session.execute(
            text("ALTER TABLE optimization_results RENAME TO unavailable")
        )
        self.assertEqual(self.client.get("/export").status_code, 503)
        db.session.rollback()
        self.assertEqual(self.client.get("/export").status_code, 200)

    def test_valid_history_survives_round_trip(self):
        db.session.add(OptimizationResult(stocks_used=2, waste=1.25, utilization=93.75))
        db.session.commit()
        db.session.remove()
        upgrade()
        downgrade(revision="2a5e7a14798f")
        upgrade()
        self.assertEqual(OptimizationResult.query.one().waste, 1.25)

    def test_history_and_export_tie_breaker(self):
        upgrade()
        db.session.execute(
            text(
                "INSERT INTO optimization_results (stocks_used,waste,utilization,created_at) SELECT n,0,100,now() FROM generate_series(1,12) AS n"
            )
        )
        db.session.commit()
        history = self.client.get("/history").data
        self.assertLess(history.index(b"Run #12"), history.index(b"Run #11"))
        self.assertNotIn(b"Run #2", history)
        lines = self.client.get("/export").get_data(as_text=True).splitlines()
        self.assertEqual(
            [int(row.split(",")[0]) for row in lines[1:]], list(range(12, 0, -1))
        )
