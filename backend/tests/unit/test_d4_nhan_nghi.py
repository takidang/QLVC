"""Story D4 PR B, AC11 (BR-85): trạng thái nhận chuyến sau chuyến vừa xong. Hàm thuần app/domain/nhan_nghi.py."""

from datetime import datetime, timedelta

from app.domain.nhan_nghi import CHO_TRA_LOI, NGHI, SAN_SANG, con_hoi, trang_thai_sau_chuyen
from app.thoi_gian import GIO_VN

XONG = datetime(2030, 10, 22, 12, 0, tzinfo=GIO_VN)
PHUT = timedelta(minutes=1)


def st(bay_gio, tiep_tuc=None, san_sang=None, het=False, luc_xet=None):
    return trang_thai_sau_chuyen(XONG, tiep_tuc, san_sang, het, bay_gio, luc_xet or bay_gio, 30, 24)


def test_d4_ac11_han_tra_loi_30_phut():
    """TC6-BR85-01: phút 29 còn hỏi; đúng 30′ (CFG-20) hết hạn."""
    assert con_hoi(XONG, XONG + 29 * PHUT, 30)
    assert not con_hoi(XONG, XONG + 30 * PHUT, 30)
    assert st(XONG + 29 * PHUT) == CHO_TRA_LOI
    assert st(XONG + 30 * PHUT) == NGHI


def test_d4_ac11_tra_loi_chay_tiep_hay_nghi():
    assert st(XONG + 29 * PHUT, "CHAY_TIEP") == SAN_SANG
    assert st(XONG + 5 * PHUT, "NGHI") == NGHI
    # Đã trả lời thì hết hạn hỏi không đổi kết quả
    assert st(XONG + 3 * 60 * PHUT, "CHAY_TIEP") == SAN_SANG


def test_d4_ac11_het_gio_lai_thi_nghi_khong_hoi():
    assert st(XONG + PHUT, het=True) == NGHI
    assert st(XONG + PHUT, "CHAY_TIEP", het=True) == NGHI


def test_d4_ac11_nghi_het_khi_bam_san_sang_hoac_du_24_gio():
    sau = XONG + 31 * PHUT
    assert st(sau, san_sang=sau) == SAN_SANG
    assert st(sau, san_sang=XONG - PHUT) == NGHI  # bấm trước khi xong chuyến này không tính
    assert st(XONG + timedelta(hours=23, minutes=59)) == NGHI  # 23 giờ 59 vẫn nghỉ
    assert st(XONG + timedelta(hours=24)) == SAN_SANG  # CFG-32
    assert st(XONG + PHUT, het=True, luc_xet=XONG + timedelta(hours=24)) == SAN_SANG  # xét chuyến hôm sau
