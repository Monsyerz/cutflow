"""Reject incomplete or impossible summaries. PostgreSQL validates existing rows."""

from alembic import op
import sqlalchemy as sa

revision = "94b11a27ac40"
down_revision = "2a5e7a14798f"
branch_labels = depends_on = None

columns = {
    "stocks_used": sa.Integer(),
    "waste": sa.Float(),
    "utilization": sa.Float(),
    "created_at": sa.DateTime(timezone=True),
}


def upgrade():
    # PostgreSQL transactional DDL aborts on invalid history without rewriting it.
    for name, kind in columns.items():
        op.alter_column(
            "optimization_results", name, existing_type=kind, nullable=False
        )
    op.create_check_constraint(
        "valid_summary",
        "optimization_results",
        "stocks_used > 0 AND waste >= 0 AND utilization BETWEEN 0 AND 100",
    )
    op.create_check_constraint(
        "finite_summary",
        "optimization_results",
        "waste < 'Infinity'::float8 AND isfinite(created_at)",
    )


def downgrade():
    op.drop_constraint("finite_summary", "optimization_results", type_="check")
    op.drop_constraint("valid_summary", "optimization_results", type_="check")
    for name, kind in columns.items():
        op.alter_column("optimization_results", name, existing_type=kind, nullable=True)
