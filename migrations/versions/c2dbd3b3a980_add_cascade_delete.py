"""add cascade delete

Revision ID: c2dbd3b3a980
Revises: fdfa4e7b8f5b
Create Date: 2026-12-02 16:15:50.347982

"""

from collections.abc import Sequence

from alembic import op

revision: str = "c2dbd3b3a980"
down_revision: str | Sequence[str] | None = "fdfa4e7b8f5b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (tabela, coluna, tabela de destino)
FKS = [
    ("appointments", "business_id", "businesses"),
    ("appointments", "professional_id", "professionals"),
    ("appointments", "service_id", "services"),
    ("memberships", "business_id", "businesses"),
    ("professional_services", "professional_id", "professionals"),
    ("professional_services", "service_id", "services"),
    ("professionals", "business_id", "businesses"),
    ("services", "business_id", "businesses"),
    ("time_off", "professional_id", "professionals"),
    ("working_hours", "professional_id", "professionals"),
]


def upgrade() -> None:
    for table, column, target in FKS:
        name = f"{table}_{column}_fkey"
        op.drop_constraint(name, table, type_="foreignkey")
        op.create_foreign_key(name, table, target, [column], ["id"], ondelete="CASCADE")


def downgrade() -> None:
    for table, column, target in FKS:
        name = f"{table}_{column}_fkey"
        op.drop_constraint(name, table, type_="foreignkey")
        op.create_foreign_key(name, table, target, [column], ["id"])
