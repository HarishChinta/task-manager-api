"""add users and task relationship

Revision ID: a74b3c9b726f
Revises: 461facfdec04
Create Date: 2026-12-24 15:58:52.439902

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a74b3c9b726f'
down_revision: Union[str, Sequence[str], None] = '461facfdec04'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create the users table
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("username"),
    )
    op.create_index(op.f("ix_users_id"), "users", ["id"], unique=False)

    # 2. Add user_id as nullable initially so existing rows don't fail
    op.add_column("tasks", sa.Column("user_id", sa.Integer(), nullable=True))

    # 3. Create a default user and assign any existing tasks to user_id = 1
    op.execute(
        "INSERT INTO users (username, email) VALUES ('default_user', 'default@example.com')"
    )
    op.execute("UPDATE tasks SET user_id = 1 WHERE user_id IS NULL")

    # 4. Now enforce NOT NULL and create the foreign key constraint
    op.alter_column("tasks", "user_id", nullable=False)
    op.create_foreign_key(
        "fk_tasks_user_id_users", "tasks", "users", ["user_id"], ["id"]
    )



def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("fk_tasks_user_id_users", "tasks", type_="foreignkey")
    op.drop_column("tasks", "user_id")
    op.drop_index(op.f("ix_users_id"), table_name="users")
    op.drop_table("users")
