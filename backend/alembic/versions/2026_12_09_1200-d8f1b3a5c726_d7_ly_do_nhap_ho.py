"""D7 review #139: chi phí nhập hộ lưu lý do, màn duyệt hiện "Nhập hộ bởi …" kèm lý do (BR-100).

Khoản nhập hộ đã có lấy lý do từ nhật ký tiền ("Nhập hộ chi phí chuyến …: <lý do>").

Revision ID: d8f1b3a5c726
Revises: b3e7c1d9f482
Create Date: 2026-12-09 12:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d8f1b3a5c726"
down_revision: Union[str, Sequence[str], None] = "b3e7c1d9f482"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("chi_phi", sa.Column("ly_do_nhap_ho", sa.String(length=300), nullable=True))
    op.execute(
        """
        UPDATE chi_phi cp SET ly_do_nhap_ho = substr(nk.ly_do, strpos(nk.ly_do, ': ') + 2)
        FROM nhat_ky_tien nk
        WHERE nk.bang = 'chi_phi' AND nk.ban_ghi_id = cp.id AND nk.hanh_dong = 'TAO'
          AND nk.ly_do LIKE 'Nhập hộ chi phí chuyến %: %'
        """
    )


def downgrade() -> None:
    op.drop_column("chi_phi", "ly_do_nhap_ho")
