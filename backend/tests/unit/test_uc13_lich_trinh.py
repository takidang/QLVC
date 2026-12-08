"""UC-13 viết lại theo nghiệp vụ 0.6 (story D2, ca-test-br-0.6 mục 3): mỗi kho một điểm dừng, giao trước nhận sau,
20′ + 5′ mỗi việc thêm; tải kiểm theo đoạn; bỏ khung giờ lấy (BR-05)."""

from datetime import date, datetime
from decimal import Decimal

import pytest

from app.domain.lich_trinh import (
    DonGhep,
    ThamSoDung,
    ket_thuc_du_kien,
    lai_du_kien,
    lich_trinh,
    ty_le_lap_day,
    xet_ghep,
)
from app.thoi_gian import GIO_VN

# Kịch bản mục 11: T01 TP.HCM(1) → Long An(2) → Tiền Giang(3) → Vĩnh Long(4) → Cần Thơ(5); Bến Tre(9) ngoài tuyến
HCM, LA, TG, VL, CT, BEN_TRE = 1, 2, 3, 4, 5, 9
THU_TU = {HCM: 1, LA: 2, TG: 3, VL: 4, CT: 5}
PHUT = {HCM: 0, LA: 60, TG: 120, VL: 210, CT: 270}
NGAY = date(2026, 10, 20)
TS = ThamSoDung(cfg08=20, cfg11=5, cfg18=15)


def luc(gio: int, phut: int = 0) -> datetime:
    return datetime(NGAY.year, NGAY.month, NGAY.day, gio, phut, tzinfo=GIO_VN)


KH = luc(6)


def don(so: int, lay: int, giao: int, kg, m3, han: datetime) -> DonGhep:
    return DonGhep(so, f"DH-{so:04d}", Decimal(kg), Decimal(m3), lay, giao, han)


D1 = don(1, HCM, CT, 1800, 6, luc(14))
D2 = don(2, LA, CT, 1200, 3, luc(12))
D3 = don(3, HCM, VL, 1500, 5, luc(10))
D4 = don(4, HCM, TG, 800, 2, luc(18))
D5 = don(5, VL, LA, 500, "1.5", luc(18))
D6 = don(6, HCM, CT, 2500, 5, luc(18))
D8 = don(8, HCM, TG, 300, 1, luc(18))


def xet(ds: list[DonGhep], moi: set[int], tai=5000, the_tich="20"):
    return xet_ghep(ds, moi, THU_TU, PHUT, KH, TS, tai, Decimal(the_tich))


def ma(vp: list[dict]) -> list[str]:
    return [v["ma"] for v in vp]


def tom_tat(diem) -> list[tuple[str, str, str]]:
    return [(d.viec, d.don.ma_don, d.eta.strftime("%H:%M")) for d in diem]


# AC1 – BR-63
def test_uc13_ac1_lich_trinh_c01():
    # TC6-BR63-01: mọi việc cùng kho chung giờ tới; ở Cần Thơ giao Đ2 (hạn 12:00) trước Đ1 (hạn 14:00)
    assert tom_tat(lich_trinh(KH, THU_TU, PHUT, [D1, D2, D4], TS)) == [
        ("LAY", "DH-0001", "06:00"),
        ("LAY", "DH-0004", "06:00"),
        ("LAY", "DH-0002", "07:25"),
        ("GIAO", "DH-0004", "08:45"),
        ("GIAO", "DH-0002", "11:35"),
        ("GIAO", "DH-0001", "11:35"),
    ]


def test_uc13_ac1_thu_tu_trong_kho():
    # Hạn sớm trước; cùng hạn thì theo mã đơn, không theo thứ tự truyền vào
    d14 = don(14, HCM, CT, 100, 1, luc(18))
    assert [x[1] for x in tom_tat(lich_trinh(KH, THU_TU, PHUT, [d14, D4, D1], TS))][:3] == [
        "DH-0001",
        "DH-0004",
        "DH-0014",
    ]


def test_uc13_ac1_cung_kho_giao_truoc_nhan_sau():
    d16 = don(16, TG, CT, 100, 1, luc(18))  # TC6-BR63-02 (0.5 lấy trước giao sau)
    diem = lich_trinh(KH, THU_TU, PHUT, [D1, D4, d16], TS)
    assert [(d.viec, d.don.ma_don) for d in diem if d.nut == TG] == [("GIAO", "DH-0004"), ("LAY", "DH-0016")]


# AC2 – BR-64
def test_uc13_ac2_ket_thuc_du_kien():
    diem = lich_trinh(KH, THU_TU, PHUT, [D1, D2, D4], TS)
    assert ket_thuc_du_kien(KH, 270, diem, 60) == luc(13)  # rời Cần Thơ 12:00 + 60′
    assert ket_thuc_du_kien(KH, 270, [], 60) == luc(11, 30)  # chưa có đơn: chạy rỗng


# AC3 – BR-01, 02, 49 (0.6: kiểm từng đoạn lúc rời kho)
@pytest.mark.parametrize(
    ("them", "mong_doi"),
    [
        (D2, []),  # rời Long An 3.800 kg
        (D6, ["BR-01"]),  # rời TP.HCM 5.100 kg
        (don(9, HCM, CT, 2400, 1, luc(18)), []),  # biên: rời TP.HCM đúng 5.000 kg
        (don(17, TG, CT, 2500, 1, luc(18)), []),  # cộng tổng 5.100 nhưng Đ4 xuống ở Tiền Giang: rời TG 4.300
        (don(10, HCM, CT, 500, 12, luc(18)), []),  # biên: đúng 20 m³
        (don(11, HCM, CT, 500, "12.01", luc(18)), ["BR-02"]),
    ],
)
def test_uc13_ac3_tai_va_the_tich(them, mong_doi):
    _, vp = xet([D1, D4, them], {them.id})
    assert ma(vp) == mong_doi


def test_uc13_ac3_thong_diep_tai():
    _, vp = xet([D1, D4, D6], {6})
    assert vp[0]["don_id"] is None and "5.100 kg" in vp[0]["thong_diep"] and "5.000 kg" in vp[0]["thong_diep"]


def test_uc13_ac3_kiem_tai_theo_kg_thuc():
    # TC-BR49-01: Đ1 KL tính cước 1.998 nhưng kg thực 1.800 ≤ xe 1.900 kg
    assert xet([D1], {1}, tai=1900, the_tich="12")[1] == []


# AC4 – BR-03, 04
def test_uc13_ac4_dung_tuyen_dung_chieu():
    _, vp = xet([D1, D4, don(12, HCM, BEN_TRE, 100, 1, luc(18))], {12})  # kho không thuộc tuyến
    assert ma(vp) == ["BR-03"] and vp[0]["don_id"] == 12
    assert ma(xet([D1, D4, D5], {5})[1]) == ["BR-04"]
    # 0.6: kho gửi phải khác và đứng trước kho nhận, cùng kho cũng sai chiều
    assert ma(xet([D1, D4, don(13, CT, CT, 100, 1, luc(18))], {13})[1]) == ["BR-04"]


def test_uc13_ac4_nut_giu_hang_thay_nut_lay():
    # Đơn ghép lại đang giữ ở kho Vĩnh Long, giao Cần Thơ: đúng chiều dù kho gửi gốc ngoài tuyến
    giu = don(15, VL, CT, 100, 1, luc(18))
    assert xet([giu], {15})[1] == []


# AC5 – BR-06 (BR-05 khung giờ lấy bỏ ở 0.6)
@pytest.mark.parametrize(
    ("han", "mong_doi"),
    [
        (luc(12), []),
        (luc(11, 35), []),  # biên: tới Cần Thơ đúng 11:35 = hạn
        (luc(11, 34), ["BR-06"]),
    ],
)
def test_uc13_ac5_han_giao_bien(han, mong_doi):
    d2 = don(2, LA, CT, 1200, 3, han)
    assert ma(xet([D1, D4, d2], {2})[1]) == mong_doi


def test_uc13_ac5_tre_han_giao():
    # TC6-BR06-01: rời TP.HCM 06:30 (3 việc), Tiền Giang 08:30–08:50, tới Vĩnh Long 10:20 > 10:00
    _, vp = xet([D1, D4, D3], {3})
    assert ma(vp) == ["BR-06"] and "10:20" in vp[0]["thong_diep"] and "10:00" in vp[0]["thong_diep"]
    assert xet([D2, D4, D1], {1})[1] == []


# AC6 – BR-67
def test_uc13_ac6_ghep_lam_don_cu_vi_pham():
    # TC6-BR67-01: Đ8 thêm 1 việc ở TP.HCM, Tiền Giang → tới Cần Thơ 11:45 > hạn Đ2 11:40
    d2 = don(2, LA, CT, 1200, 3, luc(11, 40))
    _, vp = xet([D1, d2, D4, D8], {8})
    assert [(v["don_id"], v["ma"]) for v in vp] == [(2, "BR-06")]
    assert vp[0]["thong_diep"].startswith("Đơn đã ghép DH-0002") and "11:45" in vp[0]["thong_diep"]


def test_uc13_ac6_go_don_lich_trinh_som_lai():
    # TC6-BR34-01: gỡ Đ4 (việc duy nhất ở Tiền Giang) → Tiền Giang ra khỏi lộ trình
    diem = lich_trinh(KH, THU_TU, PHUT, [D1, D2], TS)
    assert TG not in {d.nut for d in diem}
    assert [(d.nut, d.eta, d.roi) for d in diem if d.viec == "LAY"] == [
        (HCM, luc(6), luc(6, 20)),
        (LA, luc(7, 20), luc(7, 40)),
    ]
    assert diem[-1].eta == luc(11, 10) and diem[-1].roi == luc(11, 35)
    assert xet([D1, D2], set())[1] == []


# BR-52 và % đầy (dùng ở AC7)
def test_uc13_lai_du_kien_va_lap_day():
    assert lai_du_kien([2997000, 1440000, 800000], 1000000, 600000) == 3637000
    assert ty_le_lap_day(Decimal(3800), Decimal(11), 5000, Decimal(20)) == Decimal("0.76")
