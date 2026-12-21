"""epic priority, sprint requirements, step results

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    priority = postgresql.ENUM("low", "medium", "high", "critical", name="priority", create_type=False)
    op.add_column("epics", sa.Column("priority", priority, nullable=False, server_default="medium"))
    op.alter_column("epics", "priority", server_default=None)
    op.add_column("test_executions", sa.Column("step_results", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("execution_history", sa.Column("step_results", sa.JSON(), nullable=False, server_default="[]"))
    op.create_table(
        "sprint_requirements",
        sa.Column("sprint_id", sa.Integer(), nullable=False),
        sa.Column("requirement_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["sprint_id"], ["sprints.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requirement_id"], ["requirements.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("sprint_id", "requirement_id"),
    )


def downgrade() -> None:
    op.drop_table("sprint_requirements")
    op.drop_column("execution_history", "step_results")
    op.drop_column("test_executions", "step_results")
    op.drop_column("epics", "priority")
