"""Remember the sources ticked in each chat."""

from alembic import op
import sqlalchemy as sa

revision = "0006_chat_sources"
down_revision = "0005_message_feedback"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("chats", sa.Column("version_ids", sa.ARRAY(sa.Uuid())))


def downgrade() -> None:
    op.drop_column("chats", "version_ids")
