"""D4 PR B: giờ lái thật đã sửa (BR-83), trả lời chạy tiếp / nghỉ (BR-85, CFG-20), sẵn sàng nhận chuyến, từ chối chuyến
(BR-87).

Revision ID: e5b2d8f4a163
Revises: d4a1c7e3b952
Create Date: 2026-12-07 20:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e5b2d8f4a163"
down_revision: Union[str, Sequence[str], None] = "d4a1c7e3b952"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("chuyen", sa.Column("phut_lai_sua", sa.BigInteger(), nullable=True))
    op.add_column("chuyen", sa.Column("tiep_tuc", sa.String(length=10), nullable=True))
    op.add_column("chuyen", sa.Column("tiep_tuc_luc", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tai_xe", sa.Column("san_sang_luc", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "tu_choi_chuyen",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("chuyen_id", sa.BigInteger(), nullable=False),
        sa.Column("tai_xe_id", sa.BigInteger(), nullable=False),
        sa.Column("ly_do", sa.String(length=300), nullable=False),
        sa.Column("qua_dien_thoai", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("nguoi_ghi", sa.BigInteger(), nullable=False),
        sa.Column("luc", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("ket_qua", sa.String(length=10), nullable=True),
        sa.Column("xu_ly_luc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("nguoi_xu_ly", sa.BigInteger(), nullable=True),
        sa.Column("tai_xe_thay_id", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(["chuyen_id"], ["chuyen.id"]),
        sa.ForeignKeyConstraint(["tai_xe_id"], ["tai_xe.id"]),
        sa.ForeignKeyConstraint(["nguoi_ghi"], ["nguoi_dung.id"]),
        sa.ForeignKeyConstraint(["nguoi_xu_ly"], ["nguoi_dung.id"]),
        sa.ForeignKeyConstraint(["tai_xe_thay_id"], ["tai_xe.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_tu_choi_dang_cho",
        "tu_choi_chuyen",
        ["chuyen_id"],
        unique=True,
        postgresql_where=sa.text("ket_qua IS NULL"),
    )
    # Giữ khớp app/domain/cau_hinh.py (conftest kiểm)
    cau_hinh = sa.table("cau_hinh", sa.column("ma", sa.String), sa.column("gia_tri", sa.String))
    op.bulk_insert(cau_hinh, [{"ma": "CFG-20", "gia_tri": "30"}])


def downgrade() -> None:
    op.execute("DELETE FROM cau_hinh WHERE ma = 'CFG-20'")
    op.drop_index("uq_tu_choi_dang_cho", table_name="tu_choi_chuyen", postgresql_where=sa.text("ket_qua IS NULL"))
    op.drop_table("tu_choi_chuyen")
    op.drop_column("tai_xe", "san_sang_luc")
    op.drop_column("chuyen", "tiep_tuc_luc")
    op.drop_column("chuyen", "tiep_tuc")
    op.drop_column("chuyen", "phut_lai_sua")
