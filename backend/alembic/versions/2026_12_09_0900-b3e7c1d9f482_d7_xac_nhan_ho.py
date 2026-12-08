"""D7: lượt quét xác nhận hộ khi tài xế không quét được (BR-100).

Revision ID: b3e7c1d9f482
Revises: c4e9a2b6d815
Create Date: 2026-12-09 09:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b3e7c1d9f482"
down_revision: Union[str, Sequence[str], None] = "c4e9a2b6d815"  # sau migration sửa review #138
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("luot_quet", sa.Column("xac_nhan_ho", sa.Boolean(), server_default="false", nullable=False))
    op.add_column("luot_quet", sa.Column("nguoi_xac_nhan", sa.BigInteger(), nullable=True))
    op.create_foreign_key("luot_quet_nguoi_xac_nhan_fkey", "luot_quet", "nguoi_dung", ["nguoi_xac_nhan"], ["id"])
    op.add_column("luot_quet", sa.Column("ly_do_xac_nhan_ho", sa.String(length=300), nullable=True))


def downgrade() -> None:
    op.drop_column("luot_quet", "ly_do_xac_nhan_ho")
    op.drop_constraint("luot_quet_nguoi_xac_nhan_fkey", "luot_quet", type_="foreignkey")
    op.drop_column("luot_quet", "nguoi_xac_nhan")
    op.drop_column("luot_quet", "xac_nhan_ho")
