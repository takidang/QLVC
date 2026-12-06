"""D3 PR B: cấu hình thêm đơn khi xe đang ở kho – CFG-12 chờ Điều phối 10 phút (BR-80), CFG-26 xe trống dưới 5% thì
gợi ý không ghé (BR-82). Chỉ nạp dữ liệu, không đổi bảng.

Revision ID: a7d4b2e91c35
Revises: c3a9e5d71f20
Create Date: 2026-12-06 22:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7d4b2e91c35"
down_revision: Union[str, Sequence[str], None] = "c3a9e5d71f20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Giữ khớp app/domain/cau_hinh.py (conftest kiểm)
    cau_hinh = sa.table("cau_hinh", sa.column("ma", sa.String), sa.column("gia_tri", sa.String))
    op.bulk_insert(cau_hinh, [{"ma": "CFG-12", "gia_tri": "10"}, {"ma": "CFG-26", "gia_tri": "5"}])


def downgrade() -> None:
    op.execute("DELETE FROM cau_hinh WHERE ma IN ('CFG-12', 'CFG-26')")
