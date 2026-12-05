"""D2 (nghiệp vụ 0.6): đơn kho → kho, giá theo cặp kho, CFG-11, CFG-18

- Đơn bỏ địa chỉ, tọa độ, khung giờ lấy và địa chỉ nơi giữ (khách tới kho gửi, người nhận tới kho nhận; nơi giữ là
  kho) – nghiep-vu.md 13.3.
- Bảng giá: điền kho theo tỉnh (kho đang dùng cùng khu vực), dòng không khớp kho nào bị xóa, rồi bỏ cột tỉnh.

Revision ID: b7d2a41c9e10
Revises: e6c62089bf9e
Create Date: 2026-12-06 09:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "b7d2a41c9e10"
down_revision = "e6c62089bf9e"
branch_labels = None
depends_on = None

COT_DON = [
    ("dia_chi_lay", sa.String(300)),
    ("lat_lay", sa.Numeric(9, 6)),
    ("lng_lay", sa.Numeric(9, 6)),
    ("lay_tu", sa.DateTime(timezone=True)),
    ("lay_den", sa.DateTime(timezone=True)),
    ("dia_chi_giao", sa.String(300)),
    ("lat_giao", sa.Numeric(9, 6)),
    ("lng_giao", sa.Numeric(9, 6)),
    ("dia_chi_giu", sa.String(300)),
    ("lat_giu", sa.Numeric(9, 6)),
    ("lng_giu", sa.Numeric(9, 6)),
]


def upgrade() -> None:
    for ten, _ in COT_DON:
        op.drop_column("don_hang", ten)

    # Bảng giá: tỉnh → kho đang dùng cùng khu vực (mỗi khu vực một kho, D1)
    for cot_kho, cot_tinh in (("kho_lay_id", "tinh_lay"), ("kho_giao_id", "tinh_giao")):
        op.execute(
            f"UPDATE bang_gia b SET {cot_kho} = n.id FROM nut n "
            f"WHERE b.{cot_kho} IS NULL AND lower(n.tinh) = lower(b.{cot_tinh}) AND n.trang_thai = 'HOAT_DONG'"
        )
    op.execute("DELETE FROM bang_gia WHERE kho_lay_id IS NULL OR kho_giao_id IS NULL")
    op.drop_index("uq_bang_gia_cap_tinh_ngay", table_name="bang_gia")
    op.drop_column("bang_gia", "tinh_lay")
    op.drop_column("bang_gia", "tinh_giao")
    op.alter_column("bang_gia", "kho_lay_id", nullable=False)
    op.alter_column("bang_gia", "kho_giao_id", nullable=False)
    op.create_index("uq_bang_gia_cap_kho_ngay", "bang_gia", ["kho_lay_id", "kho_giao_id", "hieu_luc_tu"], unique=True)

    # Cấu hình 0.6 (nghiep-vu.md mục 3); giữ khớp app/domain/cau_hinh.py
    cau_hinh = sa.table("cau_hinh", sa.column("ma", sa.String), sa.column("gia_tri", sa.String))
    op.bulk_insert(cau_hinh, [{"ma": "CFG-11", "gia_tri": "5"}, {"ma": "CFG-18", "gia_tri": "15"}])


def downgrade() -> None:
    op.execute("DELETE FROM cau_hinh WHERE ma IN ('CFG-11', 'CFG-18')")
    op.drop_index("uq_bang_gia_cap_kho_ngay", table_name="bang_gia")
    op.add_column("bang_gia", sa.Column("tinh_lay", sa.String(50), nullable=True))
    op.add_column("bang_gia", sa.Column("tinh_giao", sa.String(50), nullable=True))
    op.execute("UPDATE bang_gia b SET tinh_lay = n.tinh FROM nut n WHERE n.id = b.kho_lay_id")
    op.execute("UPDATE bang_gia b SET tinh_giao = n.tinh FROM nut n WHERE n.id = b.kho_giao_id")
    op.alter_column("bang_gia", "tinh_lay", nullable=False)
    op.alter_column("bang_gia", "tinh_giao", nullable=False)
    op.alter_column("bang_gia", "kho_lay_id", nullable=True)
    op.alter_column("bang_gia", "kho_giao_id", nullable=True)
    op.create_index(
        "uq_bang_gia_cap_tinh_ngay",
        "bang_gia",
        [sa.literal_column("lower(tinh_lay)"), sa.literal_column("lower(tinh_giao)"), "hieu_luc_tu"],
        unique=True,
    )
    # Cột đơn thêm lại, trống được (không khôi phục được dữ liệu đã xóa); địa chỉ bắt buộc cũ điền tên kho
    for ten, kieu in COT_DON:
        op.add_column("don_hang", sa.Column(ten, kieu, nullable=True))
    op.execute("UPDATE don_hang d SET dia_chi_lay = n.ten FROM nut n WHERE n.id = d.nut_lay_id")
    op.execute("UPDATE don_hang d SET dia_chi_giao = n.ten FROM nut n WHERE n.id = d.nut_giao_id")
    op.alter_column("don_hang", "dia_chi_lay", nullable=False)
    op.alter_column("don_hang", "dia_chi_giao", nullable=False)
