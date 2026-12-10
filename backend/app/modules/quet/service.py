"""Quét mã (UC-19 lấy, UC-20 giao): điện thoại gửi mã đơn, tọa độ, ảnh, chữ ký; giờ, quyền, trạng thái máy chủ quyết.

Thứ tự theo so-do.md mục 9: không thuộc chuyến → 403, chuyến sai trạng thái → 409, đơn đã có kết quả → BR-45.
0.6 (story D3): chỉ quét đơn của kho xe đang đứng (BR-38), giao trước nhận sau (BR-98), quét lấy cần ảnh và đúng số
kiện (BR-39), đơn kho chưa ghi nhận hàng thì chọn lý do (BR-112).
"""

import unicodedata
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import luu_tru
from app.loi import LoiNghiepVu
from app.models import (
    Chuyen,
    DonHang,
    Ghep,
    LichSuTrangThai,
    LuotQuet,
    LyDo,
    NguoiDung,
    NhatKyTien,
    Nut,
    PhaiThu,
    TaiXe,
    Tep,
)
from app.modules.chuyen import diem_dung
from app.thoi_gian import bay_gio

TEN_TRANG_THAI = {"DA_LAY": "đã lấy", "DA_GIAO": "đã giao", "THAT_BAI": "thất bại"}
VIEC = {"LAY": "quét lấy", "KHONG_LAY": "báo không lấy được", "GIAO": "giao", "GIAO_THAT_BAI": "báo giao không được"}
# (trạng thái đơn, loại quét) → trạng thái mới (BR-39, BR-40)
LAM = {
    ("DA_GHEP", "LAY"): "DA_LAY",
    ("DA_GHEP", "KHONG_LAY"): "THAT_BAI",
    ("DA_LAY", "GIAO"): "DA_GIAO",
    ("DA_LAY", "GIAO_THAT_BAI"): "THAT_BAI",
}
# Quét lặp cùng ý với kết quả đã có → trả trạng thái hiện tại, không ghi gì (BR-45). Ô khác → 409 (UC-20 quyết định 3)
LAP = {
    ("DA_LAY", "LAY"),
    ("DA_GIAO", "LAY"),
    ("DA_GIAO", "GIAO"),
    ("TRA_HANG", "LAY"),  # D6 đơn trả đã giao về kho gửi
    ("TRA_HANG", "GIAO"),
    ("THAT_BAI", "KHONG_LAY"),
    ("THAT_BAI", "GIAO_THAT_BAI"),
}
LY_DO_THEO_LOAI = {"KHONG_LAY": "LAY", "GIAO_THAT_BAI": "GIAO"}  # thất bại cần lý do đúng loại (BR-42)
PHIA_LAY = ("LAY", "KHONG_LAY")
Gps = tuple[Decimal, Decimal, Decimal | None]  # vĩ độ, kinh độ, độ chính xác (m)


def quet(
    db: Session,
    nd: NguoiDung,
    ma_don: str,
    loai: str,
    gps: Gps | None,
    anh: list[bytes],
    ly_do_id: int | None,
    chu_ky: bytes | None = None,
    ten_nguoi_nhan: str | None = None,
    so_kien: int | None = None,
    tinh_trang_hang: str | None = None,
    ten_nguoi_ky_giu: str | None = None,
    ho: tuple[int, str] | None = None,
) -> dict:
    """`ho` = (chuyến, lý do): D7 BR-100 Điều phối / Quản lý xác nhận hộ khi tài xế không quét được. Không GPS,
    không kiểm xe đang đứng ở kho nào; lý do và ảnh bắt buộc; lượt quét ghi người xác nhận."""
    ma = ma_don.strip().upper()
    q = (
        select(Ghep, Chuyen.tai_xe_id)
        .join(DonHang, DonHang.id == Ghep.don_hang_id)
        .join(Chuyen, Chuyen.id == Ghep.chuyen_id)
        # D6 BR-88: giao không được thì ghép hết hiệu lực ngay; quét lặp lại vẫn tìm ra lần ghép đó (BR-45)
        .where(DonHang.ma_don == ma, or_(Ghep.hieu_luc, Ghep.ket_qua == "THAT_BAI"))
        .order_by(Ghep.hieu_luc.desc(), Ghep.id.desc())
    )
    if ho is None:
        tai_xe_id = db.scalar(select(TaiXe.id).where(TaiXe.nguoi_dung_id == nd.id))
        dong = db.execute(q).first()
        # Mã không có, đơn chưa ghép, đơn của chuyến người khác: cùng một câu, không lộ đơn có tồn tại (BR-38, IDOR)
        if dong is None or dong.tai_xe_id != tai_xe_id:
            raise LoiNghiepVu("BR-38", "Đơn không thuộc chuyến của bạn", 403)
    else:
        dong = db.execute(q.where(Chuyen.id == ho[0])).first()
        if dong is None:
            raise LoiNghiepVu("KHONG_TIM_THAY", f"Đơn {ma} không thuộc chuyến này", 404)
        tai_xe_id = dong.tai_xe_id
        if not ho[1].strip():
            raise LoiNghiepVu("BR-100", "Xác nhận hộ cần ghi lý do", 422)
        if not anh:
            raise LoiNghiepVu("BR-100", "Xác nhận hộ cần ít nhất 1 ảnh", 422)
    g = dong.Ghep

    # Khóa chuyến dùng chung rồi đơn (kien-truc.md mục 6): kết thúc chuyến phải đợi lượt quét đang chạy;
    # hai lượt quét cùng đơn xếp hàng, lượt sau đọc lại đơn và thấy kết quả lượt trước (BR-45)
    c = db.get(Chuyen, g.chuyen_id, with_for_update={"read": True}, populate_existing=True)
    d = db.get(DonHang, g.don_hang_id, with_for_update=True, populate_existing=True)
    if c.trang_thai != "DANG_CHAY":
        raise LoiNghiepVu("BR-38", f"Chuyến {c.ma_chuyen} chưa chạy hoặc đã kết thúc, không quét được", 409)

    if (d.trang_thai, loai) in LAP:
        return {"ma_don": d.ma_don, "trang_thai": d.trang_thai, "canh_bao": [], "lap_lai": True}
    sang = LAM.get((d.trang_thai, loai))
    if sang is None:
        ma_br = "BR-39" if loai in ("LAY", "KHONG_LAY") else "BR-40"
        thong_diep = (
            f"Đơn {d.ma_don} chưa được quét lấy, không thể {VIEC[loai]}"  # TC-BR40-02
            if d.trang_thai == "DA_GHEP"
            else f"Đơn {d.ma_don} {TEN_TRANG_THAI.get(d.trang_thai, d.trang_thai)}, không thể {VIEC[loai]}"
        )
        raise LoiNghiepVu(
            ma_br, thong_diep, 409, chi_tiet=[{"ma": ma_br, "thong_diep": thong_diep, "trang_thai": d.trang_thai}]
        )

    if loai == "GIAO_THAT_BAI" and d.chieu_tra:
        # D6 BR-90: đơn trả giao ở chính kho gửi, hàng đã về tới nơi; ghi thất bại thì không còn lối ra nào
        # (kho nhận lại, giao lại, trả hàng, hủy đều không hợp) – review #142
        raise LoiNghiepVu(
            "BR-90", f"Đơn {d.ma_don} là đơn trả về kho gửi: kho gửi nhận lại hàng, không ghi giao không được", 422
        )

    # BR-38, 98 kiểm điểm dừng của chuyến, không kiểm người bấm: xác nhận hộ cũng chỉ được ở kho xe đang đứng
    # (review #139); hộ chỉ bỏ GPS và đếm kiện
    _o_kho(db, c, d, loai)

    ly_do = None
    if loai == "LAY" and ho is not None:
        pass  # xác nhận hộ: lý do hộ và ảnh thay cho đếm kiện, lý do kho (BR-39, 112)
    elif loai == "LAY":
        if not anh:
            raise LoiNghiepVu("BR-39", "Quét lấy cần ít nhất 1 ảnh hàng", 422)
        if so_kien != d.so_kien:
            khai = "chưa nhập số kiện" if so_kien is None else f"đếm được {so_kien} kiện"
            raise LoiNghiepVu(
                "BR-39", f"Đơn {d.ma_don} có {d.so_kien} kiện, {khai}: báo không lấy được kèm lý do và ảnh", 422
            )
        if d.kho_nhan_hang_luc is None:  # BR-112: kho chưa ghi đã nhận hàng của khách
            ly_do = db.get(LyDo, ly_do_id) if ly_do_id is not None else None
            if ly_do is None or ly_do.ap_dung != "LAY_KHO":
                raise LoiNghiepVu("BR-112", f"Kho chưa ghi đã nhận hàng đơn {d.ma_don}: chọn một lý do", 422)
    elif loai in LY_DO_THEO_LOAI:
        ly_do = db.get(LyDo, ly_do_id) if ly_do_id is not None else None
        if ly_do is None or ly_do.ap_dung != LY_DO_THEO_LOAI[loai]:
            raise LoiNghiepVu("BR-42", f"Chọn lý do {VIEC[loai].removeprefix('báo ')} trong danh mục", 422)
        if not anh:
            raise LoiNghiepVu("BR-42", f"Báo {VIEC[loai].removeprefix('báo ')} cần ít nhất 1 ảnh", 422)
    if loai == "GIAO":
        ten_nguoi_nhan = unicodedata.normalize("NFC", ten_nguoi_nhan or "").strip()
        can = (("ảnh", anh), ("tên người nhận", ten_nguoi_nhan)) + ((("chữ ký", chu_ky),) if ho is None else ())
        thieu = [ten for ten, co in can if not co]  # xác nhận hộ: chữ ký không bắt buộc (người nhận có thể đã đi)
        if thieu:
            raise LoiNghiepVu("BR-41", f"Giao hàng cần có {', '.join(thieu)} của người nhận", 422)
        if (
            chu_ky is not None and luu_tru.kiem_anh(chu_ky) != ".png"
        ):  # sai loại 400, quá 500 KB 413 (api.md 3.2: chữ ký PNG)
            raise LoiNghiepVu("ANH_SAI_LOAI", "Chữ ký phải là ảnh PNG", 400)
        tinh_trang_hang = ten_nguoi_ky_giu = None
    elif loai == "GIAO_THAT_BAI":  # D6 BR-88: dỡ ngay tại kho, người của kho ký giữ
        tinh_trang_hang = (tinh_trang_hang or "").strip()
        ten_nguoi_ky_giu = unicodedata.normalize("NFC", ten_nguoi_ky_giu or "").strip()
        thieu = [
            ten
            for ten, co in (
                ("tình trạng hàng", tinh_trang_hang),
                ("chữ ký", chu_ky),
                ("tên người của kho ký giữ", ten_nguoi_ky_giu),
            )
            if not co
        ]
        if thieu:
            raise LoiNghiepVu("BR-88", f"Dỡ hàng tại kho cần có {', '.join(thieu)}", 422)
        if luu_tru.kiem_anh(chu_ky) != ".png":
            raise LoiNghiepVu("ANH_SAI_LOAI", "Chữ ký phải là ảnh PNG", 400)
        ten_nguoi_nhan = None
    else:
        chu_ky, ten_nguoi_nhan, tinh_trang_hang, ten_nguoi_ky_giu = None, None, None, None
    if sang == "DA_GIAO" and d.chieu_tra:  # D6 BR-40, 90: đơn trả giao về kho gửi → TRA_HANG, không phải thu
        sang = "TRA_HANG"
    duoi = [luu_tru.kiem_anh(a) for a in anh]  # sai loại 400, quá 500 KB 413, trước khi ghi gì

    canh_bao = [] if gps or ho else ["THIEU_GPS"]  # BR-43: vẫn cho quét; xác nhận hộ không có GPS
    lat, lng, chinh_xac = gps or (None, None, None)
    da_ghi: list[str] = []
    try:
        lq = LuotQuet(
            ghep_id=g.id,
            tai_xe_id=tai_xe_id,
            loai=loai,
            lat=lat,
            lng=lng,
            do_chinh_xac_m=chinh_xac,
            thieu_gps=gps is None and ho is None,  # xác nhận hộ không gắn cờ thiếu GPS (đã ghi rõ là hộ)
            ly_do_id=ly_do.id if ly_do else None,
            ten_nguoi_nhan=ten_nguoi_nhan,
            tinh_trang_hang=tinh_trang_hang,
            ten_nguoi_ky_giu=ten_nguoi_ky_giu,
            xac_nhan_ho=ho is not None,
            nguoi_xac_nhan=nd.id if ho else None,
            ly_do_xac_nhan_ho=ho[1].strip() if ho else None,
        )
        db.add(lq)
        db.flush()
        tep = [(a, du, "ANH") for a, du in zip(anh, duoi, strict=True)] + (
            [(chu_ky, ".png", "CHU_KY")] if chu_ky else []
        )
        for du_lieu, du, loai_tep in tep:
            da_ghi.append(luu_tru.luu(du_lieu, du))
            db.add(Tep(luot_quet_id=lq.id, loai=loai_tep, duong_dan=da_ghi[-1], kich_thuoc=len(du_lieu)))
        db.add(
            LichSuTrangThai(
                doi_tuong="DON",
                doi_tuong_id=d.id,
                tu=d.trang_thai,
                sang=sang,
                ly_do=f"Xác nhận hộ: {ho[1].strip()}" if ho else ly_do and ly_do.ten,
                nguoi=nd.id,
            )
        )
        d.trang_thai = sang
        if sang == "THAT_BAI":
            g.ket_qua = "THAT_BAI"
            if loai == "GIAO_THAT_BAI":  # D6 BR-36, 88: hàng dỡ ở kho, rời xe ngay (trừ tải), xử lý được ngay
                g.hieu_luc = False
                d.nut_giu_id, d.xe_giu_id = d.nut_giao_id, None
            # Không lấy được: ghép vẫn hiệu lực tới khi kết thúc chuyến (BR-36, UC-18)
        if sang == "TRA_HANG":
            g.ket_qua = "TRA_HANG"  # không doanh thu (BR-50)
        if sang == "DA_GIAO":
            g.ket_qua = "DA_GIAO"
            if bay_gio() > d.han_giao:  # giao sau hạn vẫn giao, cước giữ nguyên (BR-72)
                g.giao_tre = True
                canh_bao.append("GIAO_TRE")
            _sinh_phai_thu(db, d, nd)
        db.commit()
    except Exception:
        db.rollback()
        for ten in da_ghi:  # không để ảnh mồ côi khi CSDL lỗi
            luu_tru.xoa(ten)
        raise
    return {"ma_don": d.ma_don, "trang_thai": sang, "canh_bao": canh_bao, "lap_lai": False}


def _o_kho(db: Session, c: Chuyen, d: DonHang, loai: str) -> None:
    """BR-38: xe phải đang đứng ở kho của việc (đã "Đã tới kho", chưa "Rời kho"). BR-98: ở kho, giao xong mới nhận."""
    kho = (d.nut_giu_id or d.nut_lay_id) if loai in PHIA_LAY else d.nut_giao_id  # đơn ghép lại: kho giữ (BR-69)
    p = diem_dung.dang_dung(db, c.id)
    if p is None or p.nut_id != kho:
        ten = db.scalar(select(Nut.ten).where(Nut.id == kho))
        o = (
            'chưa bấm "Đã tới kho"'
            if p is None
            else f"đang ở kho {db.scalar(select(Nut.ten).where(Nut.id == p.nut_id))}"
        )
        raise LoiNghiepVu("BR-38", f"Đơn {d.ma_don} {VIEC[loai]} ở kho {ten}; xe {o}", 422)
    if loai == "LAY":
        con = diem_dung.don_cho(db, c.id, kho)["GIAO"]
        if con:
            raise LoiNghiepVu(
                "BR-98", f"Giao trước, nhận sau: còn {len(con)} đơn giao ở kho này ({', '.join(con)})", 422
            )


def _sinh_phai_thu(db: Session, d: DonHang, nd: NguoiDung) -> None:
    """BR-56: giao xong sinh khoản phải thu bằng cước đã chốt, chưa thu; cùng giao dịch với lượt quét (sơ đồ 9)."""
    pt = PhaiThu(don_hang_id=d.id, so_tien=d.cuoc_tinh)  # unique don_hang_id: không sinh hai lần
    db.add(pt)
    db.flush()
    # Nhật ký tiền chỉ thêm, không sửa xóa (BR-62)
    db.add(
        NhatKyTien(
            bang="phai_thu",
            ban_ghi_id=pt.id,
            hanh_dong="TAO",
            gia_tri_moi=str(d.cuoc_tinh),
            ly_do=f"Giao đơn {d.ma_don}",
            nguoi=nd.id,
        )
    )
