"""Tie a thumbs rating to the request that made the answer."""

from alembic import op
import sqlalchemy as sa

revision = "0005_message_feedback"
down_revision = "0004_library_revision"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("request_id", sa.String(32)))
    op.add_column("messages", sa.Column("rating", sa.String(4)))
    op.execute("ALTER TABLE messages ADD CONSTRAINT ck_messages_rating CHECK (rating IN ('up', 'down'))")
    op.create_index(
        "uq_messages_owner_request", "messages", ["user_id", "request_id"],
        unique=True, postgresql_where=sa.text("request_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_messages_owner_request", "messages")
    op.execute("ALTER TABLE messages DROP CONSTRAINT ck_messages_rating")
    op.drop_column("messages", "rating")
    op.drop_column("messages", "request_id")
