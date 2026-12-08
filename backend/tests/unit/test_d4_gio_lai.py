"""Story D4 (PR A): giờ lái 24 giờ (BR-18), giờ lái thật (BR-83), đợt làm việc (BR-84), giờ làm việc (BR-19, 111).
Số liệu theo kịch bản K7 trong nghiep-vu.md."""

from datetime import datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from types import SimpleNamespace

from app.domain.gio_lai import (
    Ca,
    Doan,
    canh_bao_lam_viec,
    doan_lai_ke_hoach,
    doan_lai_thuc,
    phut_dung,
    phut_lai_that,
    xet_br18,
    xet_br84,
)
from app.domain.lich_trinh import DonGhep, ThamSoDung, lich_trinh
from app.thoi_gian import GIO_VN

P = timedelta(minutes=1)


def gio(ngay: int, h: int, m: int = 0) -> datetime:
    """Ngày 07/12/2026 là Thứ Hai."""
    return datetime(2026, 12, ngay, h, m, tzinfo=GIO_VN)


def diem(nut, eta, dung, nghi=()):
    return SimpleNamespace(nut=nut, eta=eta, roi=eta + dung * P, phut_dung=dung, nghi=nghi)


def c01(khoi_hanh: datetime):
    """K2: TP.HCM 25′ → Long An 20′ → Tiền Giang 20′ → Cần Thơ 25′; lái 60 + 60 + 150 = 270′."""
    t = khoi_hanh
    return [diem(1, t, 25), diem(2, t + 85 * P, 20), diem(3, t + 165 * P, 20), diem(4, t + 335 * P, 25)]


def t01v(khoi_hanh: datetime):
    """K7: nhận ở Cần Thơ 20′, chạy thẳng TP.HCM 270′, nghỉ 15′ ở mốc 4 giờ (BR-20), giao 20′."""
    roi = khoi_hanh + 20 * P
    return [diem(4, khoi_hanh, 20), diem(1, roi + 285 * P, 20, ((roi + 240 * P, roi + 255 * P),))]


def ke_hoach(dd, kh):
    return doan_lai_ke_hoach(kh, kh, dd, 270)


def lai_an(chuyen_ba: datetime):
    khac = ke_hoach(c01(gio(7, 6)), gio(7, 6)) + ke_hoach(t01v(gio(7, 14)), gio(7, 14))
    return xet_br18("Tài xế An", khac, ke_hoach(c01(chuyen_ba), chuyen_ba), 10)


def test_d4_lich_trinh_ghi_nghi_br20():
    """lich_trinh ghi giờ nghỉ BR-20 vào điểm dừng: T01-V nghỉ 18:20–18:35, tới TP.HCM 19:05, xong 19:25."""
    don = DonGhep(1, "Đ7", Decimal(100), Decimal(1), 4, 1, gio(8, 18))
    ds = lich_trinh(gio(7, 14), {4: 0, 1: 1}, {4: 0, 1: 270}, [don], ThamSoDung(20, 5, 15, 240))
    assert ds[1].nghi == ((gio(7, 18, 20), gio(7, 18, 35)),)
    assert (ds[1].eta, ds[1].roi) == (gio(7, 19, 5), gio(7, 19, 25))
    doan = doan_lai_ke_hoach(gio(7, 14), gio(7, 14), ds, 270)
    assert [(d.dau, d.cuoi) for d in doan] == [(gio(7, 14, 20), gio(7, 18, 20)), (gio(7, 18, 35), gio(7, 19, 5))]


def test_d4_ac2_doan_lai_theo_lich_trinh():
    doan = ke_hoach(c01(gio(7, 6)), gio(7, 6))
    assert [(d.dau, d.cuoi) for d in doan] == [
        (gio(7, 6, 25), gio(7, 7, 25)),
        (gio(7, 7, 45), gio(7, 8, 45)),
        (gio(7, 9, 5), gio(7, 11, 35)),
    ]
    assert sum(d.phut for d in doan) == 270


def test_d4_ac2_br18_24_gio_lien_tiep():
    """TC6-BR18-01, 02: An lái C01 + T01-V = 540′; chuyến thứ ba 05:00 hôm sau ✔ đúng 600′, 04:59 ✖ 601′."""
    vp, con = lai_an(gio(8, 5))
    assert vp == [] and con == 0
    vp, con = lai_an(gio(8, 4, 59))
    assert [v["ma"] for v in vp] == ["BR-18"] and con == -1
    assert "10 giờ 01" in vp[0]["thong_diep"]
    # Chuyến thứ ba ngay sau T01-V: 13,5 giờ ✖
    vp, _ = lai_an(gio(7, 21, 25))
    assert vp and "13 giờ 30" in vp[0]["thong_diep"]


def test_d4_ac2_qua_nua_dem_khong_chia_ngay():
    """0.5 chia theo ngày lịch: 22:00–02:00 là 2 + 2 giờ. Nay 24 giờ liên tiếp: 7 giờ trước 22:00 + 4 giờ ✖."""
    khac = [Doan.lien(gio(7, 15), gio(7, 22))]
    vp, _ = xet_br18("An", khac, [Doan.lien(gio(7, 22), gio(8, 2))], 10)
    assert vp
    vp, con = xet_br18("An", khac, [Doan.lien(gio(7, 22), gio(8, 1))], 10)
    assert vp == [] and con == 0


def test_d4_ac3_gio_lai_that():
    """TC6-BR83-01, 02: Σ dừng 90′; 06:00–12:25 → 295′; 06:00–11:50 → 270′ (không thấp hơn dự kiến)."""
    dd = c01(gio(7, 6))
    assert phut_dung(dd) == 90
    assert phut_lai_that(gio(7, 6), gio(7, 12, 25), 270, 90) == 295
    assert phut_lai_that(gio(7, 6), gio(7, 11, 50), 270, 90) == 270


def test_d4_ac3_chuyen_da_xong_dung_gio_khong_doi_bien():
    """TC6-BR18-03: C01, T01-V đã chạy xong đúng giờ → biên 05:00 ✔, 04:59 ✖ như lúc xếp."""

    def da_xong(dd, kh, xong):
        return doan_lai_thuc(ke_hoach(dd, kh), kh, kh, xong, 270, phut_dung(dd))

    khac = da_xong(c01(gio(7, 6)), gio(7, 6), gio(7, 12)) + da_xong(t01v(gio(7, 14)), gio(7, 14), gio(7, 19, 25))
    assert xet_br18("An", khac, ke_hoach(c01(gio(8, 5)), gio(8, 5)), 10)[0] == []
    assert xet_br18("An", khac, ke_hoach(c01(gio(8, 4, 59)), gio(8, 4, 59)), 10)[0] != []


def test_d4_ac3_tre_25_phut_rai_deu():
    """C01 trễ, lái thật 295′: 270′ theo đoạn lịch, 25′ dư rải đều 06:00–12:25."""
    dd = c01(gio(7, 6))
    ds = doan_lai_thuc(ke_hoach(dd, gio(7, 6)), gio(7, 6), gio(7, 6), gio(7, 12, 25), 270, 90)
    assert sum(d.phut for d in ds) == 295
    du = ds[-1]
    assert (du.dau, du.cuoi, du.phut) == (gio(7, 6), gio(7, 12, 25), 25)
    # nửa đầu của 385′ (06:00–09:12:30) chứa đúng 12,5′ phần dư
    assert du.trong(gio(7, 6), gio(7, 6) + timedelta(minutes=192, seconds=30)) == Fraction(25, 2)


def test_d4_ac3_bat_dau_tre_doi_doan():
    """Đang chạy: dời theo giờ bắt đầu thật, chưa có phần dư."""
    dd = c01(gio(7, 6))
    ds = doan_lai_thuc(ke_hoach(dd, gio(7, 6)), gio(7, 6), gio(7, 6, 10), None, 270, 90)
    assert ds[0].dau == gio(7, 6, 35) and sum(d.phut for d in ds) == 270


def test_d4_ac10_lai_sua_thay_so_tinh():
    """BR-83: Điều phối sửa giờ lái thật 295′ → 270′ thì không còn phần dư."""
    dd = c01(gio(7, 6))
    ds = doan_lai_thuc(ke_hoach(dd, gio(7, 6)), gio(7, 6), gio(7, 6), gio(7, 12, 25), 270, 90, Fraction(270))
    assert sum(d.phut for d in ds) == 270 and len(ds) == 3


AN = [Ca("C01", gio(7, 6), gio(7, 12)), Ca("T01-V", gio(7, 14), gio(7, 19, 25))]


def test_d4_ac4_dot_lam_viec_bien_12_gio_nghi():
    """TC6-BR84-01: An 06:00–19:25 (13 giờ 25) ✔; chuyến kế 07:25 hôm sau ✔ (đợt mới), 07:24 ✖."""
    assert xet_br84("An", [AN[0]], AN[1], 12, 14) == []
    assert xet_br84("An", AN, Ca("T01", gio(8, 7, 25), gio(8, 13, 25)), 12, 14) == []
    vp = xet_br84("An", AN, Ca("T01", gio(8, 7, 24), gio(8, 13, 24)), 12, 14)
    assert [v["ma"] for v in vp] == ["BR-84"]


def test_d4_ac4_bien_14_gio():
    """TC6-BR84-02: T01-V (5 giờ 25) khởi hành 14:35 → xong 20:00, đợt đúng 14 giờ ✔; 14:36 ✖."""
    assert xet_br84("An", [AN[0]], Ca("T01-V", gio(7, 14, 35), gio(7, 20)), 12, 14) == []
    vp = xet_br84("An", [AN[0]], Ca("T01-V", gio(7, 14, 36), gio(7, 20, 1)), 12, 14)
    assert vp and "14 giờ 01" in vp[0]["thong_diep"]


def test_d4_ac4_chuyen_gan_noi_nhau():
    """TC6-BR84-03: T02/T02-V mỗi chuyến 160′ cách 2 giờ: 3 chuyến đúng 12 giờ ✔, chuyến thứ 4 (16 giờ 40) ✖ dù mới
    lái 8 giờ."""
    ca = [Ca(f"T{i}", gio(7, 6) + i * 280 * P, gio(7, 6) + (i * 280 + 160) * P) for i in range(4)]
    assert ca[2].hoan_thanh - ca[0].bat_dau == timedelta(hours=12)
    assert xet_br84("An", ca[:2], ca[2], 12, 14) == []
    assert xet_br84("An", ca[:3], ca[3], 12, 14) != []
    doan = [Doan.lien(c.bat_dau + 20 * P, c.bat_dau + 140 * P) for c in ca]
    assert xet_br18("An", doan[:3], doan[3:], 10)[0] == []


def test_d4_ac5_k6_xong_tre_dot_qua_14_gio():
    """K6: C01 thật xong 12:40, T01-V sớm nhất 14:40 → xong 20:05, đợt 14 giờ 05 ✖."""
    vp = xet_br84("An", [Ca("C01", gio(7, 6), gio(7, 12, 40))], Ca("T01-V", gio(7, 14, 40), gio(7, 20, 5)), 12, 14)
    assert vp and "14 giờ 05" in vp[0]["thong_diep"]


def cb(khac, moi):
    return [c["ma"] for c in canh_bao_lam_viec("An", khac, moi, 12, 48, 24)]


def test_d4_ac6_gio_lam_viec_24_gio():
    """TC6-BR111-01: C01 6 giờ + T01-V 5 giờ 25 không cảnh báo; hai chuyến đúng 12 giờ không; 12 giờ 01 ⚠."""
    assert cb([AN[0]], AN[1]) == []
    assert cb([AN[0]], Ca("X", gio(7, 14), gio(7, 20))) == []
    assert cb([AN[0]], Ca("X", gio(7, 14), gio(7, 20, 1))) == ["BR-111"]


def test_d4_ac6_gio_lam_viec_tuan():
    """TC6-BR19-01, 02: tuần đúng 48 giờ không cảnh báo, 48 giờ 01 ⚠ (Thứ Hai 07/12 → hết Chủ Nhật 13/12)."""
    # 6 ngày, mỗi ngày 8 giờ, nghỉ liền đủ dài (Chủ Nhật trống)
    khac = [Ca(f"N{i}", gio(7 + i, 6), gio(7 + i, 14)) for i in range(5)]
    assert cb(khac, Ca("N5", gio(12, 6), gio(12, 14))) == []
    vp = cb(khac, Ca("N5", gio(12, 6), gio(12, 14, 1)))
    assert vp == ["BR-19"]


def nghi(khac, moi):
    return [c for c in canh_bao_lam_viec("An", khac, moi, 12, 48, 24) if "nghỉ liền" in c["thong_diep"]]


def test_d4_ac6_nghi_lien_24_gio_trong_tuan():
    """TC6-BR111-02: cả tuần chưa có lần nghỉ liền 24 giờ → ⚠; có 24 giờ 00 ✔; 23 giờ 59 ⚠."""
    # Mỗi ngày làm 12:00–13:00 cả 7 ngày → nghỉ dài nhất 23 giờ ⚠; bỏ trống Chủ Nhật thì từ 13:00 Thứ Bảy tới hết tuần
    khac = [Ca(f"N{i}", gio(7 + i, 12), gio(7 + i, 13)) for i in range(6)]
    assert len(nghi(khac, Ca("N6", gio(13, 12), gio(13, 13)))) == 1
    assert nghi(khac[:5], khac[5]) == []
    # Làm kín Thứ Hai 00:00 → Thứ Năm 12:00, rồi từ chuyến mới tới hết tuần: chỉ còn khoảng nghỉ trước chuyến mới
    truoc = [Ca("A", gio(7, 0), gio(10, 12))]
    assert nghi(truoc, Ca("M", gio(11, 12), gio(14, 0))) == []  # 24 giờ 00 ✔
    assert len(nghi(truoc, Ca("M", gio(11, 11, 59), gio(14, 0)))) == 1  # 23 giờ 59 ⚠
