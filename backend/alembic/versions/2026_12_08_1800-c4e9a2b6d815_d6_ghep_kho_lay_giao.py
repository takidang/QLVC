"""D6 review #138: ghép lưu kho lấy, kho giao lúc ghép. Lịch trình chuyến đã chở không đổi khi đơn sau đó đổi kho giữ
(giao không được, BR-88) hoặc đổi chiều (trả hàng, BR-90).

Dữ liệu cũ chép từ đơn: ghép đầu tiên của đơn lấy ở kho gửi; ghép sau (ghép lại, BR-69) lấy ở kho đang giữ nếu có.
Đơn trả: ghép trước khi đổi chiều giao ở kho nhận ban đầu (`nut_giao_goc_id`).

Revision ID: c4e9a2b6d815
Revises: a8d2f5c7e913
Create Date: 2026-12-08 18:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c4e9a2b6d815"
down_revision: Union[str, Sequence[str], None] = "a8d2f5c7e913"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("ghep", sa.Column("nut_lay_id", sa.BigInteger(), nullable=True))
    op.add_column("ghep", sa.Column("nut_giao_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key("ghep_nut_lay_id_fkey", "ghep", "nut", ["nut_lay_id"], ["id"])
    op.create_foreign_key("ghep_nut_giao_id_fkey", "ghep", "nut", ["nut_giao_id"], ["id"])
    op.execute(
        """
        UPDATE ghep g SET
          nut_lay_id = CASE WHEN g.id = (SELECT min(g2.id) FROM ghep g2 WHERE g2.don_hang_id = g.don_hang_id)
                            THEN d.nut_lay_id ELSE coalesce(d.nut_giu_id, d.nut_lay_id) END,
          nut_giao_id = CASE WHEN d.chieu_tra AND NOT g.hieu_luc AND g.ket_qua IS DISTINCT FROM 'TRA_HANG'
                             THEN coalesce(d.nut_giao_goc_id, d.nut_giao_id) ELSE d.nut_giao_id END
        FROM don_hang d WHERE d.id = g.don_hang_id
        """
    )


def downgrade() -> None:
    op.drop_constraint("ghep_nut_giao_id_fkey", "ghep", type_="foreignkey")
    op.drop_constraint("ghep_nut_lay_id_fkey", "ghep", type_="foreignkey")
    op.drop_column("ghep", "nut_giao_id")
    op.drop_column("ghep", "nut_lay_id")
