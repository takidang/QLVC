"""D4 PR B (BR-85): trạng thái nhận chuyến của tài xế sau chuyến vừa xong. Hàm thuần.

Quyết định 10 của story D4: nghỉ hết khi bấm "Sẵn sàng nhận chuyến" (tài xế hoặc Điều phối bấm hộ) hoặc đã nghỉ liền
CFG-32 giờ kể từ lúc xong chuyến."""

from datetime import datetime, timedelta

DANG_CHAY, SAN_SANG, NGHI, CHO_TRA_LOI = "DANG_CHAY", "SAN_SANG", "NGHI", "CHO_TRA_LOI"
CHAY_TIEP = "CHAY_TIEP"


def con_hoi(ket_thuc: datetime, bay_gio: datetime, han_phut: int) -> bool:
    """BR-85: còn trong hạn trả lời CFG-20 phút sau khi xong (phút 29 ✔; đúng 30′ là hết hạn, coi như nghỉ)."""
    return bay_gio < ket_thuc + timedelta(minutes=han_phut)


def trang_thai_sau_chuyen(
    ket_thuc: datetime,
    tiep_tuc: str | None,
    san_sang_luc: datetime | None,
    het_gio_lai: bool,
    bay_gio: datetime,
    luc_xet: datetime,
    han_phut: int,
    nghi_du_gio: int,
) -> str:
    """Trạng thái lúc `luc_xet` (giờ bắt đầu chuyến định xếp, hoặc bây giờ) dựa trên những gì đã biết tới `bay_gio`.

    - Bấm "Sẵn sàng" sau khi xong, hoặc tới lúc xét đã nghỉ đủ CFG-32 giờ → sẵn sàng.
    - Hết giờ lái (BR-18) lúc xong → nghỉ, không hỏi.
    - Trả lời "chạy tiếp" → sẵn sàng; "nghỉ" → nghỉ.
    - Chưa trả lời: còn hạn → chờ trả lời (không chặn); hết hạn → nghỉ."""
    if san_sang_luc is not None and san_sang_luc >= ket_thuc:
        return SAN_SANG
    if luc_xet >= ket_thuc + timedelta(hours=nghi_du_gio):
        return SAN_SANG
    if het_gio_lai:
        return NGHI
    if tiep_tuc is not None:
        return SAN_SANG if tiep_tuc == CHAY_TIEP else NGHI
    return CHO_TRA_LOI if con_hoi(ket_thuc, bay_gio, han_phut) else NGHI
