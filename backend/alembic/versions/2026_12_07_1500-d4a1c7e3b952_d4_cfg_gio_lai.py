"""D4 PR A: giờ lái trong 24 giờ, đợt làm việc, giờ làm việc, quen tuyến. CFG-07 đổi dạng 10/48/4 → 10/4 (phần 48 giờ
sang CFG-29, giờ làm việc); thêm CFG-19, 28…32. Chỉ đổi dữ liệu, không đổi bảng.

Revision ID: d4a1c7e3b952
Revises: a7d4b2e91c35
Create Date: 2026-12-07 15:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d4a1c7e3b952"
down_revision: Union[str, Sequence[str], None] = "a7d4b2e91c35"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Giữ khớp app/domain/cau_hinh.py (conftest kiểm)
MOI = {"CFG-19": "12", "CFG-28": "12", "CFG-29": "48", "CFG-30": "90", "CFG-31": "14", "CFG-32": "24"}


def upgrade() -> None:
    # Người đã sửa CFG-07 thì giữ số đầu (giờ trong 24 giờ) và số cuối (liên tục)
    op.execute(
        "UPDATE cau_hinh SET gia_tri = split_part(gia_tri, '/', 1) || '/' || split_part(gia_tri, '/', 3) "
        "WHERE ma = 'CFG-07' AND gia_tri LIKE '%/%/%'"
    )
    cau_hinh = sa.table("cau_hinh", sa.column("ma", sa.String), sa.column("gia_tri", sa.String))
    op.bulk_insert(cau_hinh, [{"ma": ma, "gia_tri": v} for ma, v in MOI.items()])


def downgrade() -> None:
    op.execute("DELETE FROM cau_hinh WHERE ma IN ('CFG-19', 'CFG-28', 'CFG-29', 'CFG-30', 'CFG-31', 'CFG-32')")
    op.execute(
        "UPDATE cau_hinh SET gia_tri = split_part(gia_tri, '/', 1) || '/48/' || split_part(gia_tri, '/', 2) "
        "WHERE ma = 'CFG-07' AND gia_tri NOT LIKE '%/%/%'"
    )
