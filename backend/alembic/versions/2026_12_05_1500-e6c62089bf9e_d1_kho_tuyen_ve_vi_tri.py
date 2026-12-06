"""D1 (nghiệp vụ 0.6, đợt 1): kho, bãi, tuyến về, vị trí xe và người, chuyến điều xe; cột đơn, bảng giá cho phần của Tài

Một migration cho cả đợt 1 (nghiep-vu.md 13.4). Chỉ thêm, không xóa cột cũ.

Revision ID: e6c62089bf9e
Revises: 5367154f7c64
Create Date: 2026-12-05 15:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e6c62089bf9e'
down_revision: Union[str, Sequence[str], None] = '5367154f7c64'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    # Kho (BR-60) và bãi (A11)
    op.add_column('nut', sa.Column('dia_chi', sa.String(length=300), nullable=True))
    op.add_column('nut', sa.Column('trang_thai', sa.String(length=20), server_default='HOAT_DONG', nullable=False))
    op.execute("UPDATE nut SET loai = 'KHO'")  # 0.6: mọi nút của tuyến là kho
    op.create_table(
        'bai',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('ten', sa.String(length=100), nullable=False),
        sa.Column('nut_id', sa.BigInteger(), nullable=False),
        sa.Column('phut_den_kho', sa.BigInteger(), nullable=False),
        sa.Column('km_den_kho', sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(['nut_id'], ['nut.id'], name=op.f('fk_bai_nut_id_nut')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_bai')),
    )
    # Một bãi gắn kho TP.HCM nếu CSDL đã có kho đó (bãi 30 phút, 10 km như nghiep-vu.md mục 12)
    op.execute(
        "INSERT INTO bai (ten, nut_id, phut_den_kho, km_den_kho) "
        "SELECT 'Bãi xe', id, 30, 10 FROM nut "
        "WHERE lower(tinh) LIKE '%hồ chí minh%' OR lower(tinh) LIKE '%hcm%' ORDER BY id LIMIT 1"
    )

    # Tuyến về
    op.add_column('tuyen', sa.Column('tuyen_ve_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(op.f('fk_tuyen_tuyen_ve_id_tuyen'), 'tuyen', 'tuyen', ['tuyen_ve_id'], ['id'])

    # Vị trí ban đầu của xe, tài xế (trống = ở bãi)
    for bang in ('xe', 'tai_xe'):
        op.add_column(bang, sa.Column('kho_goc_id', sa.BigInteger(), nullable=True))
        op.create_foreign_key(op.f(f'fk_{bang}_kho_goc_id_nut'), bang, 'nut', ['kho_goc_id'], ['id'])

    # Chuyến: loại, kho đầu/cuối, bãi, điều xe, nơi dừng sự cố, giờ hoàn thành
    op.add_column('chuyen', sa.Column('loai', sa.String(length=10), server_default='TUYEN', nullable=False))
    for cot in ('nut_dau_id', 'nut_cuoi_id', 'nut_dung_id'):
        op.add_column('chuyen', sa.Column(cot, sa.BigInteger(), nullable=True))
        op.create_foreign_key(op.f(f'fk_chuyen_{cot}_nut'), 'chuyen', 'nut', [cot], ['id'])
    op.add_column('chuyen', sa.Column('tu_bai', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('chuyen', sa.Column('den_bai', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('chuyen', sa.Column('phut_du_kien', sa.BigInteger(), nullable=True))
    op.add_column('chuyen', sa.Column('km_du_kien', sa.BigInteger(), nullable=True))
    op.add_column('chuyen', sa.Column('hoan_thanh_du_kien', TZ, nullable=True))
    op.add_column('chuyen', sa.Column('cho_bat_dau_ngoai_khung', sa.Boolean(), server_default='false', nullable=False))
    op.alter_column('chuyen', 'tuyen_id', existing_type=sa.BigInteger(), nullable=True)
    op.create_check_constraint(op.f('ck_chuyen_tuyen_theo_loai'), 'chuyen', "loai <> 'TUYEN' OR tuyen_id IS NOT NULL")
    # Chuyến 0.5: kho đầu, cuối = nút đầu, cuối tuyến; hoàn thành = kết thúc dự kiến trừ CFG-05 lúc đó
    op.execute(
        "UPDATE chuyen c SET "
        "nut_dau_id = (SELECT nut_id FROM tuyen_nut t WHERE t.tuyen_id = c.tuyen_id ORDER BY thu_tu LIMIT 1), "
        "nut_cuoi_id = (SELECT nut_id FROM tuyen_nut t WHERE t.tuyen_id = c.tuyen_id ORDER BY thu_tu DESC LIMIT 1), "
        "hoan_thanh_du_kien = c.ket_thuc_du_kien - make_interval(mins => COALESCE("
        "(SELECT gia_tri::int FROM cau_hinh WHERE ma = 'CFG-05'), 60))"
    )

    # Chỉnh vị trí tay (BR-77)
    op.create_table(
        'dieu_chinh_vi_tri',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('doi_tuong', sa.String(length=10), nullable=False),
        sa.Column('doi_tuong_id', sa.BigInteger(), nullable=False),
        sa.Column('nut_cu_id', sa.BigInteger(), nullable=True),
        sa.Column('nut_id', sa.BigInteger(), nullable=True),
        sa.Column('ly_do', sa.String(length=300), nullable=False),
        sa.Column('nguoi_id', sa.BigInteger(), nullable=False),
        sa.Column('luc', TZ, server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['nguoi_id'], ['nguoi_dung.id'], name=op.f('fk_dieu_chinh_vi_tri_nguoi_id_nguoi_dung')),
        sa.ForeignKeyConstraint(['nut_cu_id'], ['nut.id'], name=op.f('fk_dieu_chinh_vi_tri_nut_cu_id_nut')),
        sa.ForeignKeyConstraint(['nut_id'], ['nut.id'], name=op.f('fk_dieu_chinh_vi_tri_nut_id_nut')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_dieu_chinh_vi_tri')),
    )

    # Cột cho phần của Tài và việc chung (BR-48, 68, 69, 90, 112)
    op.add_column('don_hang', sa.Column('kho_nhan_hang_luc', TZ, nullable=True))
    op.add_column('don_hang', sa.Column('nguoi_nhan_tai_kho', sa.String(length=100), nullable=True))
    op.add_column('don_hang', sa.Column('chieu_tra', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('don_hang', sa.Column('xe_giu_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(op.f('fk_don_hang_xe_giu_id_xe'), 'don_hang', 'xe', ['xe_giu_id'], ['id'])
    for cot in ('kho_lay_id', 'kho_giao_id'):
        op.add_column('bang_gia', sa.Column(cot, sa.BigInteger(), nullable=True))
        op.create_foreign_key(op.f(f'fk_bang_gia_{cot}_nut'), 'bang_gia', 'nut', [cot], ['id'])

    # Cấu hình 0.6 (nghiep-vu.md mục 3); giữ khớp app/domain/cau_hinh.py
    op.execute("UPDATE cau_hinh SET gia_tri = '120' WHERE ma = 'CFG-05' AND gia_tri = '60'")
    cau_hinh = sa.table("cau_hinh", sa.column("ma", sa.String), sa.column("gia_tri", sa.String))
    op.bulk_insert(cau_hinh, [{"ma": "CFG-27", "gia_tri": "30"}, {"ma": "CFG-33", "gia_tri": "30"}, {"ma": "CFG-34", "gia_tri": "120"}])


def downgrade() -> None:
    op.execute("DELETE FROM cau_hinh WHERE ma IN ('CFG-27', 'CFG-33', 'CFG-34')")
    op.execute("UPDATE cau_hinh SET gia_tri = '60' WHERE ma = 'CFG-05' AND gia_tri = '120'")
    for cot in ('kho_lay_id', 'kho_giao_id'):
        op.drop_constraint(op.f(f'fk_bang_gia_{cot}_nut'), 'bang_gia', type_='foreignkey')
        op.drop_column('bang_gia', cot)
    op.drop_constraint(op.f('fk_don_hang_xe_giu_id_xe'), 'don_hang', type_='foreignkey')
    for cot in ('xe_giu_id', 'chieu_tra', 'nguoi_nhan_tai_kho', 'kho_nhan_hang_luc'):
        op.drop_column('don_hang', cot)
    op.drop_table('dieu_chinh_vi_tri')
    op.execute("DELETE FROM chuyen WHERE loai <> 'TUYEN'")  # chuyến điều xe không có tuyến, 0.5 không chứa được
    op.drop_constraint(op.f('ck_chuyen_tuyen_theo_loai'), 'chuyen', type_='check')
    op.alter_column('chuyen', 'tuyen_id', existing_type=sa.BigInteger(), nullable=False)
    for cot in ('nut_dau_id', 'nut_cuoi_id', 'nut_dung_id'):
        op.drop_constraint(op.f(f'fk_chuyen_{cot}_nut'), 'chuyen', type_='foreignkey')
        op.drop_column('chuyen', cot)
    for cot in ('loai', 'tu_bai', 'den_bai', 'phut_du_kien', 'km_du_kien', 'hoan_thanh_du_kien', 'cho_bat_dau_ngoai_khung'):
        op.drop_column('chuyen', cot)
    for bang in ('xe', 'tai_xe'):
        op.drop_constraint(op.f(f'fk_{bang}_kho_goc_id_nut'), bang, type_='foreignkey')
        op.drop_column(bang, 'kho_goc_id')
    op.drop_constraint(op.f('fk_tuyen_tuyen_ve_id_tuyen'), 'tuyen', type_='foreignkey')
    op.drop_column('tuyen', 'tuyen_ve_id')
    op.drop_table('bai')
    op.drop_column('nut', 'trang_thai')
    op.drop_column('nut', 'dia_chi')
