"""D5 phụ xe: quy tắc thuần (BR-103, 105, 108). Phụ xe không lái nên không xét giờ lái (BR-105)."""

from datetime import datetime, timedelta

MOC_DON = 10  # BR-108: trên 10 đơn trong chuyến gần chỉ có tài xế thì gợi ý thêm phụ xe


def _gio(phut: int) -> str:
    return f"{phut // 60} giờ {phut % 60:02d}" if phut % 60 else f"{phut // 60} giờ"


def xet_chot(phut_lai: int, co_phu_xe: bool, so_don: int, moc_gio: int) -> tuple[list[dict], list[dict]]:
    """Trả (chặn, nhắc). BR-103: giờ lái kho đầu → kho cuối quá mốc tuyến gần (CFG-15) mà thiếu phụ xe thì chặn;
    tới mốc thì chốt được, có nhắc. BR-108: chuyến gần trên 10 đơn chỉ có tài xế thì gợi ý.
    Chạy rỗng không bốc xếp, giao nhận nên không xét."""
    if co_phu_xe or so_don == 0:
        return [], []
    if phut_lai > moc_gio * 60:
        return [
            {
                "ma": "BR-103",
                "thong_diep": f"Chuyến lái {_gio(phut_lai)}, quá mốc tuyến gần {moc_gio} giờ: phải có phụ xe",
            }
        ], []
    nhac = [{"ma": "BR-103", "thong_diep": "Chuyến gần không có phụ xe: tài xế tự bốc xếp, giao nhận"}]
    if so_don > MOC_DON:
        nhac.append({"ma": "BR-108", "thong_diep": f"Chuyến có {so_don} đơn mà chỉ có tài xế: nên thêm phụ xe"})
    return [], nhac


def dang_nghi(nghi_tu: datetime | None, san_sang_luc: datetime | None, luc: datetime, han_gio: int) -> bool:
    """BR-105: phụ xe đang nghỉ lúc `luc` nếu Điều phối đã bấm Nghỉ trước đó, chưa bấm Sẵn sàng sau lần nghỉ,
    và chưa quá CFG-32 giờ (nghỉ tự hết)."""
    if nghi_tu is None or nghi_tu > luc:
        return False
    if san_sang_luc is not None and nghi_tu <= san_sang_luc <= luc:
        return False
    return luc < nghi_tu + timedelta(hours=han_gio)
