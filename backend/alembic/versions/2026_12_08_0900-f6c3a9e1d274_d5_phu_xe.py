"""D5: phụ xe (BR-103…108): bảng phu_xe, chuyến gán phụ xe, lương phụ xe theo tuyến / chốt / quyết toán, CFG-15.

Revision ID: f6c3a9e1d274
Revises: e5b2d8f4a163
Create Date: 2026-12-08 09:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f6c3a9e1d274"
down_revision: Union[str, Sequence[str], None] = "e5b2d8f4a163"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "phu_xe",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("ma", sa.String(length=20), nullable=False),
        sa.Column("ho_ten", sa.String(length=100), nullable=False),
        sa.Column("sdt", sa.String(length=15), nullable=False),
        sa.Column("cccd", sa.String(length=12), nullable=False),
        sa.Column("ngay_vao_lam", sa.Date(), nullable=False),
        sa.Column("kho_goc_id", sa.BigInteger(), nullable=True),
        sa.Column("trang_thai", sa.String(length=20), nullable=False),
        sa.Column("nghi_tu", sa.DateTime(timezone=True), nullable=True),
        sa.Column("san_sang_luc", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["kho_goc_id"], ["nut.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ma"),
        sa.UniqueConstraint("sdt"),
        sa.UniqueConstraint("cccd"),
    )
    op.add_column("tuyen", sa.Column("dm_luong_phu_xe", sa.BigInteger(), server_default="0", nullable=False))
    op.add_column("chuyen", sa.Column("phu_xe_id", sa.BigInteger(), nullable=True))
    op.add_column("chuyen", sa.Column("phu_xe_roi_luc", sa.DateTime(timezone=True), nullable=True))
    op.add_column("chuyen", sa.Column("luong_phu_xe_chot", sa.BigInteger(), nullable=True))
    op.create_foreign_key("chuyen_phu_xe_id_fkey", "chuyen", "phu_xe", ["phu_xe_id"], ["id"])
    op.add_column("quyet_toan", sa.Column("luong_phu_xe", sa.BigInteger(), server_default="0", nullable=False))
    op.add_column("quyet_toan", sa.Column("ly_do_luong_phu_xe_tay", sa.String(length=300), nullable=True))
    # Giữ khớp app/domain/cau_hinh.py (conftest kiểm)
    cau_hinh = sa.table("cau_hinh", sa.column("ma", sa.String), sa.column("gia_tri", sa.String))
    op.bulk_insert(cau_hinh, [{"ma": "CFG-15", "gia_tri": "4"}])


def downgrade() -> None:
    op.execute("DELETE FROM cau_hinh WHERE ma = 'CFG-15'")
    op.drop_column("quyet_toan", "ly_do_luong_phu_xe_tay")
    op.drop_column("quyet_toan", "luong_phu_xe")
    op.drop_constraint("chuyen_phu_xe_id_fkey", "chuyen", type_="foreignkey")
    op.drop_column("chuyen", "luong_phu_xe_chot")
    op.drop_column("chuyen", "phu_xe_roi_luc")
    op.drop_column("chuyen", "phu_xe_id")
    op.drop_column("tuyen", "dm_luong_phu_xe")
    op.drop_table("phu_xe")
