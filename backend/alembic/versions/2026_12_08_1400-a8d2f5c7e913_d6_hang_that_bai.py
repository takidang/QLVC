"""D6: hàng thất bại dỡ tại kho (BR-88), lý do phía VAN_CHUYEN (BR-42), đếm kho vẫn từ chối (BR-37, 89),
đơn trả đổi chiều (BR-90), doanh thu ghi sau (BR-113).

Revision ID: a8d2f5c7e913
Revises: f6c3a9e1d274
Create Date: 2026-12-08 14:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a8d2f5c7e913"
down_revision: Union[str, Sequence[str], None] = "f6c3a9e1d274"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

VAN_CHUYEN = [("Thiếu kiện so với phiếu", "GIAO", "VAN_CHUYEN"), ("Giao sai hàng", "GIAO", "VAN_CHUYEN")]


def upgrade() -> None:
    op.add_column("luot_quet", sa.Column("tinh_trang_hang", sa.String(length=300), nullable=True))
    op.add_column("luot_quet", sa.Column("ten_nguoi_ky_giu", sa.String(length=100), nullable=True))
    op.add_column("don_hang", sa.Column("nut_giao_goc_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key("don_hang_nut_giao_goc_id_fkey", "don_hang", "nut", ["nut_giao_goc_id"], ["id"])
    op.add_column("don_hang", sa.Column("so_lan_kho_tu_choi", sa.BigInteger(), server_default="0", nullable=False))
    op.create_table(
        "doanh_thu_ghi_sau",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("don_hang_id", sa.BigInteger(), nullable=False),
        sa.Column("chuyen_id", sa.BigInteger(), nullable=False),
        sa.Column("so_tien", sa.BigInteger(), nullable=False),
        sa.Column("ngay_giao", sa.DateTime(timezone=True), nullable=False),
        sa.Column("nguoi", sa.BigInteger(), nullable=False),
        sa.Column("luc", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["don_hang_id"], ["don_hang.id"]),
        sa.ForeignKeyConstraint(["chuyen_id"], ["chuyen.id"]),
        sa.ForeignKeyConstraint(["nguoi"], ["nguoi_dung.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("don_hang_id"),
    )
    # BR-42: hàng hư khi chở là lỗi vận chuyển (đếm BR-37), không phải sự cố xe
    op.execute("UPDATE ly_do SET phia = 'VAN_CHUYEN' WHERE ten = 'Hàng hư hỏng' AND ap_dung = 'GIAO'")
    ly_do = sa.table("ly_do", sa.column("ten", sa.String), sa.column("ap_dung", sa.String), sa.column("phia", sa.String))
    op.bulk_insert(ly_do, [{"ten": t, "ap_dung": a, "phia": p} for t, a, p in VAN_CHUYEN])


def downgrade() -> None:
    for t, a, _ in VAN_CHUYEN:
        op.execute(sa.text("DELETE FROM ly_do WHERE ten = :t AND ap_dung = :a").bindparams(t=t, a=a))
    op.execute("UPDATE ly_do SET phia = 'SU_CO_XE' WHERE ten = 'Hàng hư hỏng' AND ap_dung = 'GIAO'")
    op.drop_table("doanh_thu_ghi_sau")
    op.drop_column("don_hang", "so_lan_kho_tu_choi")
    op.drop_constraint("don_hang_nut_giao_goc_id_fkey", "don_hang", type_="foreignkey")
    op.drop_column("don_hang", "nut_giao_goc_id")
    op.drop_column("luot_quet", "ten_nguoi_ky_giu")
    op.drop_column("luot_quet", "tinh_trang_hang")
