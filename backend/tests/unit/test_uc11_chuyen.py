from datetime import date, datetime

import pytest

from app.domain.chuyen import (
    GioNguoi,
    LichChuyen,
    TaiXeXet,
    XeXet,
    ket_thuc_chay_rong,
    xet_gio_lai,
    xet_tai_xe,
    xet_trung_lich,
    xet_xe,
)
from app.thoi_gian import GIO_VN

# Kịch bản mục 11: C01 chạy T01 (270′) ngày 20/10/2026 (Thứ Ba), khởi hành 06:00, CFG-05 = 60′
NGAY = date(2026, 10, 20)


def luc(gio: int, phut: int = 0, ngay: date = NGAY) -> datetime:
    return datetime(ngay.year, ngay.month, ngay.day, gio, phut, tzinfo=GIO_VN)


KH, KT = luc(6), luc(11, 30)
X1 = XeXet("51C-111.11", "HOAT_DONG", date(2026, 11, 30), date(2026, 12, 31))
AN = TaiXeXet("An", "HOAT_DONG", "C", date(2030, 5, 31))


def ma(vp: list[dict]) -> list[str]:
    return [v["ma"] for v in vp]


# AC1 – BR-64, 65
def test_uc11_ac1_ket_thuc_chay_rong():
    assert ket_thuc_chay_rong(KH, 270, 60) == KT  # TC-BR64-02
    assert ket_thuc_chay_rong(KH, 270, 0) == luc(10, 30)


# AC2 – BR-11, 12, 13
def test_uc11_ac2_xe_dat():
    assert xet_xe(X1, NGAY) == []


@pytest.mark.parametrize(
    ("xe", "mong_doi"),
    [
        (XeXet("X3", "NGUNG", date(2026, 11, 30), date(2026, 12, 31)), ["BR-11"]),  # TC-BR11-02
        (XeXet("X2", "HOAT_DONG", date(2026, 10, 19), date(2026, 12, 31)), ["BR-12"]),  # TC-BR12-01
        (XeXet("X2", "HOAT_DONG", NGAY, date(2026, 12, 31)), []),  # TC-BR12-02 biên
        (XeXet("X5", "HOAT_DONG", date(2026, 11, 30), date(2026, 10, 19)), ["BR-13"]),  # TC-BR13-01
        (XeXet("X5", "HOAT_DONG", date(2026, 11, 30), NGAY), []),  # TC-BR13-02 biên
    ],
)
def test_uc11_ac2_xe(xe, mong_doi):
    assert ma(xet_xe(xe, NGAY)) == mong_doi


def test_uc11_ac2_chuyen_qua_dem_so_han_voi_ngay_ket_thuc():
    # Chuyến 22:00 kết thúc 21/10 03:30: đăng kiểm hết 20/10 bị chặn
    ket_thuc = ket_thuc_chay_rong(luc(22), 270, 60)
    xe = XeXet("X2", "HOAT_DONG", NGAY, date(2026, 12, 31))
    vp = xet_xe(xe, ket_thuc.astimezone(GIO_VN).date())
    assert ma(vp) == ["BR-12"]
    assert "20/10/2026" in vp[0]["thong_diep"] and "21/10/2026" in vp[0]["thong_diep"]


# AC3 – BR-14, 15, tài xế ngừng
@pytest.mark.parametrize(
    ("tx", "ktt", "mong_doi"),
    [
        (AN, 9500, []),  # TC-BR14-01
        (TaiXeXet("Bình", "HOAT_DONG", "B", date(2030, 1, 1)), 9500, ["BR-14"]),  # TC-BR14-02
        (TaiXeXet("Bình", "HOAT_DONG", "B", date(2030, 1, 1)), None, []),  # chưa chọn xe thì chưa xét BR-14
        (TaiXeXet("Cường", "HOAT_DONG", "C", date(2026, 10, 19)), 9500, ["BR-15"]),  # TC-BR15-01
        (TaiXeXet("Cường", "HOAT_DONG", "C", NGAY), 9500, []),  # TC-BR15-02 biên
        (TaiXeXet("Dũng", "NGUNG", "C", date(2030, 1, 1)), 9500, ["TAI_XE_NGUNG"]),
    ],
)
def test_uc11_ac3_tai_xe(tx, ktt, mong_doi):
    assert ma(xet_tai_xe(tx, NGAY, ktt)) == mong_doi


# AC4 – BR-16, 17 khoảng nửa mở
def chuyen(gio: int, phut: int = 0, phut_lai: int = 270, ma_chuyen: str = "C02") -> LichChuyen:
    kh = luc(gio, phut)
    return LichChuyen(ma_chuyen, kh, ket_thuc_chay_rong(kh, phut_lai, 60), phut_lai)


@pytest.mark.parametrize(
    ("lich", "so_vp"),
    [
        ([chuyen(10)], 1),  # TC-BR16-01 / TC-BR17-01: [06:00, 11:30) chồng [10:00, …)
        ([chuyen(11)], 1),
        ([chuyen(11, 30)], 0),  # TC-BR16-02 / TC-BR17-02 biên: 11:30 không chồng 11:30
        ([LichChuyen("C00", luc(0), luc(6), 300)], 0),  # chuyến trước kết thúc đúng 06:00
        ([], 0),
    ],
)
def test_uc11_ac4_trung_lich(lich, so_vp):
    for br in ("BR-16", "BR-17"):
        vp = xet_trung_lich(br, "Xe X1", KH, KT, lich)
        assert ma(vp) == [br] * so_vp
    if so_vp:
        assert "C02" in xet_trung_lich("BR-16", "Xe X1", KH, KT, lich)[0]["thong_diep"]


# AC5 – BR-18 (0.6: 24 giờ liên tiếp, story D4); BR-19 0.6 chỉ cảnh báo, test ở tests/unit/test_d4_gio_lai.py
def gio_lai(lich: list[LichChuyen], gio_24: int = 10):
    moi = LichChuyen("C01", KH, KT, 270)
    return xet_gio_lai("An", moi.cac_doan(), moi.ca(), lich, GioNguoi(lai_24=gio_24, dot=99))


@pytest.mark.parametrize(
    ("phut_khac", "gio_24", "mong_doi"),
    [
        (360, 10, ["BR-18"]),  # TC-BR18-01: 4,5 + 6 = 10,5 > 10
        (330, 10, []),  # TC-BR18-02 biên: đúng 10 giờ
        (330, 9, ["BR-18"]),  # CFG-07 = 9/4
    ],
)
def test_uc11_ac5_gio_lai_24_gio(phut_khac, gio_24, mong_doi):
    lich = [chuyen(14, phut_lai=phut_khac)]  # 14:00 cùng ngày, không chồng giờ
    assert ma(gio_lai(lich, gio_24)[0]) == mong_doi


def test_uc11_ac5_qua_dem_tinh_ca_24_gio():
    # 0.5 chỉ tính 6 giờ thuộc 20/10; 0.6 tính cả 8 giờ trong 24 giờ liên tiếp → 8 + 4,5 = 12,5 giờ
    lich = [LichChuyen("C00", luc(22, ngay=date(2026, 10, 19)), luc(6), 480)]
    vp = gio_lai(lich)[0]
    assert ma(vp) == ["BR-18"] and "12 giờ 30" in vp[0]["thong_diep"]


def test_uc11_ac5_khong_con_chan_48_gio_lai_tuan():
    # 0.5 chặn BR-19 khi 48 giờ lái/tuần; 0.6 không chặn (chỉ cảnh báo giờ làm việc, BR-111)
    lich = [
        LichChuyen(f"C{d}", luc(6, ngay=date(2026, 10, d)), luc(16, ngay=date(2026, 10, d)), 540)
        for d in (19, 21, 22, 23, 24, 25)
    ]
    vp, canh_bao, _ = gio_lai(lich)
    assert "BR-19" not in ma(vp) and "BR-19" in ma(canh_bao)
