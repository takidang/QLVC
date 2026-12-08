"""Story D5: quy tắc thuần của phụ xe (app/domain/phu_xe.py) – BR-103 mốc tuyến gần, BR-105 nghỉ, BR-108 gợi ý."""

from datetime import datetime, timedelta

import pytest

from app.domain.phu_xe import dang_nghi, xet_chot
from app.thoi_gian import GIO_VN

T = datetime(2030, 10, 22, 8, tzinfo=GIO_VN)
GIO = timedelta(hours=1)


def ma(ds: list[dict]) -> list[str]:
    return [v["ma"] for v in ds]


# AC6 – TC6-BR103-01: đúng 4 giờ chốt được kèm nhắc, 4 giờ 01 chặn
@pytest.mark.parametrize(
    ("phut", "chan", "nhac"), [(240, [], ["BR-103"]), (241, ["BR-103"], []), (120, [], ["BR-103"])]
)
def test_d5_ac6_moc_tuyen_gan(phut, chan, nhac):
    c, n = xet_chot(phut, co_phu_xe=False, so_don=3, moc_gio=4)
    assert (ma(c), ma(n)) == (chan, nhac)


def test_d5_ac6_co_phu_xe_hoac_chay_rong_khong_xet():
    assert xet_chot(270, co_phu_xe=True, so_don=3, moc_gio=4) == ([], [])
    assert xet_chot(270, co_phu_xe=False, so_don=0, moc_gio=4) == ([], [])  # chạy rỗng: không bốc xếp


def test_d5_ac6_thong_diep_khong_kem_ma():
    c, _ = xet_chot(270, co_phu_xe=False, so_don=3, moc_gio=4)
    assert c[0]["thong_diep"] == "Chuyến lái 4 giờ 30, quá mốc tuyến gần 4 giờ: phải có phụ xe"
    assert "(BR-" not in c[0]["thong_diep"]  # mã do giao diện gắn


# AC7 – TC6-BR108-01: 11 đơn gợi ý, 10 đơn không
@pytest.mark.parametrize(("so_don", "goi_y"), [(11, True), (10, False)])
def test_d5_ac7_goi_y_tren_10_don(so_don, goi_y):
    _, n = xet_chot(120, co_phu_xe=False, so_don=so_don, moc_gio=4)
    assert ("BR-108" in ma(n)) is goi_y


# AC4 – BR-105: nghỉ do Điều phối bấm, hết khi bấm Sẵn sàng hoặc sau CFG-32 giờ
@pytest.mark.parametrize(
    ("nghi_tu", "san_sang", "luc", "ket_qua"),
    [
        (None, None, T, False),
        (T, None, T, True),
        (T, None, T - GIO, False),  # chuyến trước lúc bấm nghỉ
        (T, None, T + 24 * GIO - timedelta(minutes=1), True),
        (T, None, T + 24 * GIO, False),  # biên: đúng 24 giờ thì hết nghỉ
        (T, T + GIO, T + 2 * GIO, False),  # đã bấm Sẵn sàng
        (T + GIO, T, T + 2 * GIO, True),  # Sẵn sàng cũ trước lần nghỉ mới
    ],
)
def test_d5_ac4_dang_nghi(nghi_tu, san_sang, luc, ket_qua):
    assert dang_nghi(nghi_tu, san_sang, luc, 24) is ket_qua
