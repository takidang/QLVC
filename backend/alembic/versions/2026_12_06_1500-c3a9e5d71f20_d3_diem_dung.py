"""D3 (nghiệp vụ 0.6): điểm dừng của chuyến (tới / rời kho, BR-73, 98), lý do quét lấy khi kho chưa ghi nhận hàng

- Bảng `diem_dung`: mỗi kho có việc của chuyến một dòng, tạo lúc bắt đầu chuyến.
- Lý do `LAY_KHO` (BR-112), giữ khớp `LY_DO_LAY_KHO` trong app/domain/ly_do.py.

Revision ID: c3a9e5d71f20
Revises: b7d2a41c9e10
Create Date: 2026-12-06 15:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "c3a9e5d71f20"
down_revision = "b7d2a41c9e10"
branch_labels = None
depends_on = None

LY_DO_LAY_KHO = [
    ("Kho quên ghi", "LAY_KHO", "KHACH"),
    ("Khách gửi sát giờ chạy", "LAY_KHO", "KHACH"),
    ("Khác", "LAY_KHO", "KHACH"),
]


def upgrade() -> None:
    op.create_table(
        "diem_dung",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("chuyen_id", sa.BigInteger(), nullable=False),
        sa.Column("nut_id", sa.BigInteger(), nullable=False),
        sa.Column("thu_tu", sa.BigInteger(), nullable=False),
        sa.Column("gio_du_kien", sa.DateTime(timezone=True), nullable=False),
        sa.Column("toi_luc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("toi_lat", sa.Numeric(9, 6), nullable=True),
        sa.Column("toi_lng", sa.Numeric(9, 6), nullable=True),
        sa.Column("roi_luc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("roi_lat", sa.Numeric(9, 6), nullable=True),
        sa.Column("roi_lng", sa.Numeric(9, 6), nullable=True),
        sa.Column("tre_phut", sa.BigInteger(), nullable=True),
        sa.Column("khong_them_luc", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["chuyen_id"], ["chuyen.id"], name=op.f("fk_diem_dung_chuyen_id_chuyen")),
        sa.ForeignKeyConstraint(["nut_id"], ["nut.id"], name=op.f("fk_diem_dung_nut_id_nut")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_diem_dung")),
        sa.UniqueConstraint("chuyen_id", "nut_id", name=op.f("uq_diem_dung_chuyen_id")),
    )
    ly_do = sa.table("ly_do", sa.column("ten", sa.String), sa.column("ap_dung", sa.String), sa.column("phia", sa.String))
    op.bulk_insert(ly_do, [{"ten": t, "ap_dung": a, "phia": p} for t, a, p in LY_DO_LAY_KHO])


def downgrade() -> None:
    lay_kho = "(SELECT id FROM ly_do WHERE ap_dung = 'LAY_KHO')"
    op.execute(f"UPDATE luot_quet SET ly_do_id = NULL WHERE ly_do_id IN {lay_kho}")  # lượt quét lấy đã dùng
    op.execute("DELETE FROM ly_do WHERE ap_dung = 'LAY_KHO'")
    op.drop_table("diem_dung")
