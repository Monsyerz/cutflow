from datetime import datetime, timezone

from app.extensions import db


class OptimizationResult(db.Model):
    __tablename__ = "optimization_results"

    __table_args__ = (
        db.CheckConstraint(
            "stocks_used > 0 AND waste >= 0 AND utilization BETWEEN 0 AND 100",
            name="valid_summary",
        ),
        db.CheckConstraint(
            "waste < 'Infinity'::float8 AND isfinite(created_at)", name="finite_summary"
        ).ddl_if(dialect="postgresql"),
    )
    id = db.Column(db.Integer, primary_key=True)
    stocks_used = db.Column(db.Integer, nullable=False)
    waste = db.Column(db.Float, nullable=False)
    utilization = db.Column(db.Float, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
