"""Baseline schema matching all ORBIT RESCUE SQLAlchemy models.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-27
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Tables are created idempotently from SQLAlchemy Base.metadata when deploying fresh PostgreSQL
    # or managed via `alembic revision --autogenerate` for subsequent schema changes.
    from app.database.base import Base
    import app.models.disaster  # noqa: F401
    import app.models.resources  # noqa: F401

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    pass
