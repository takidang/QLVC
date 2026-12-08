"""D5 phụ xe trên chuyến: lọc người khả dụng (BR-17, 75, 84, 104, 105), gán / đổi / bỏ (BR-105, 107),
phụ xe rời giữa đường (BR-107), chốt (BR-103, 106, 108). Quy tắc thuần ở app/domain/phu_xe.py."""

from dataclasses import replace

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.chuyen import xet_gio_lai, xet_trung_lich
from app.domain.phu_xe import dang_nghi, xet_chot
from app.loi import LoiNghiepVu
from app.models import Chuyen, DieuChinhViTri, LichSuTrangThai, NguoiDung, Nut, PhuXe, Tuyen
from app.modules.chuyen import service, vi_tri
from app.modules.danh_muc.cau_hinh import service as cau_hinh
from app.thoi_gian import GIO_VN, bay_gio

CHUA_CHAY = ("LAP", "DA_CHOT")


def _ten(px: PhuXe) -> str:
    return f"Phụ xe {px.ho_ten}"


def _xet(db: Session, k: service.KhungChuyen, ds: list[PhuXe], bo: int | None) -> dict[int, list[dict]]:
    """Lý do loại từng phụ xe: ngừng làm (BR-104), không ở kho đầu / đứt chuỗi (BR-75), trùng lịch hoặc chưa đủ
    CFG-05 sau chuyến trước (BR-17), đợt làm việc (BR-84), đang nghỉ (BR-105). Không xét giờ lái (BR-105)."""
    lich = service._lich(db, Chuyen.phu_xe_id, [p.id for p in ds], k, bo)
    han = int(cau_hinh.lay(db, "CFG-32"))
    dau, cuoi = service._dau_cuoi(k)
    if k.tu_bai:
        dau = replace(dau, kho_gan_bai=vi_tri.kho_gan_bai(db))
    vp = {}
    for p in ds:
        ai = _ten(p)
        loi = [{"ma": "BR-104", "thong_diep": f"{ai} đã ngừng làm"}] if p.trang_thai != "HOAT_DONG" else []
        if not service._chua_co_dau(k):
            loi += vi_tri.xet_noi_chuyen(db, "BR-75", "PHU_XE", p.id, ai, k.bat_dau, dau, cuoi, bo)
        loi += xet_trung_lich("BR-17", ai, k.bat_dau, k.ket_thuc, lich[p.id])
        loi += [v for v in xet_gio_lai(ai, k.cac_doan(), k.ca, lich[p.id], k.gio)[0] if v["ma"] == "BR-84"]
        if dang_nghi(p.nghi_tu, p.san_sang_luc, k.bat_dau, han):
            loi.append({"ma": "BR-105", "thong_diep": f"{ai} đang nghỉ (Điều phối bấm Sẵn sàng để xếp lại)"})
        vp[p.id] = loi
    return vp


def _goi_y(db: Session, p: PhuXe, k: service.KhungChuyen, bo: int | None) -> bool:
    """BR-105: người cũ được gợi ý – chuyến gần nhất trước đó của phụ xe kết thúc đúng kho đầu chuyến này."""
    truoc = [c for c in vi_tri.chuyen_cua(db, "PHU_XE", p.id, bo) if vi_tri.hoan_thanh(c) <= k.bat_dau]
    if not truoc or k.nut_dau is None:
        return False
    c = max(truoc, key=vi_tri.hoan_thanh)
    return (c.nut_cuoi_id or vi_tri.kho_cuoi_tuyen(db, c.tuyen_id)) == k.nut_dau


def kha_dung(db: Session, chuyen_id: int) -> list[dict]:
    c = service._chuyen(db, chuyen_id)
    k = service._khung_cua(db, c)
    ds = list(db.scalars(select(PhuXe).where(PhuXe.trang_thai == "HOAT_DONG").order_by(PhuXe.ho_ten, PhuXe.id)))
    vp = _xet(db, k, ds, c.id)
    ra = [
        {
            "id": p.id,
            "ma": p.ma,
            "ho_ten": p.ho_ten,
            "sdt": p.sdt,
            "vi_tri": service._noi_luc(db, "PHU_XE", p.id, k, c.id),
            "kha_dung": not vp[p.id],
            "ly_do": vp[p.id],
            "goi_y": not vp[p.id] and _goi_y(db, p, k, c.id),
        }
        for p in ds
    ]
    return sorted(ra, key=lambda x: (not x["kha_dung"], not x["goi_y"], x["ho_ten"]))


def _phut_lai(db: Session, c: Chuyen) -> int:
    """BR-103: giờ lái theo đoạn xe thật chạy – kho đầu → kho cuối của chuyến (không tính đường bãi)."""
    nc = service.ngu_canh(db, c)
    cuoi = c.nut_cuoi_id if c.nut_cuoi_id in nc.phut else None
    return nc.phut[cuoi] if cuoi is not None else max(nc.phut.values(), default=0)


def xet_khi_chot(db: Session, c: Chuyen, so_don: int) -> tuple[list[dict], list[dict]]:
    """Gọi từ chốt sau khi đã chọn kho cuối: phụ xe đang gán còn hợp lệ (BR-23 kiểm lại), BR-103 chặn / nhắc, BR-108."""
    if c.tuyen_id is None:  # chuyến điều xe chạy rỗng (BR-77)
        return [], []
    loi = []
    if c.phu_xe_id is not None:
        loi += _xet(db, service._khung_cua(db, c), [db.get(PhuXe, c.phu_xe_id)], c.id)[c.phu_xe_id]
    chan, nhac = xet_chot(_phut_lai(db, c), c.phu_xe_id is not None, so_don, int(cau_hinh.lay(db, "CFG-15")))
    return loi + chan, nhac


def nhac(db: Session, c: Chuyen) -> list[dict]:
    """Nhắc / gợi ý ở chi tiết chuyến chưa chạy (BR-103 tới mốc, BR-108); chặn BR-103 hiện như nhắc tới khi chốt."""
    if c.trang_thai not in CHUA_CHAY or c.tuyen_id is None or c.phu_xe_id is not None:
        return []
    so_don = len(service.don_dang_ghep(db, c.id))
    chan, nhac_ = xet_chot(_phut_lai(db, c), False, so_don, int(cau_hinh.lay(db, "CFG-15")))
    return chan + nhac_


def gan(db: Session, chuyen_id: int, phu_xe_id: int | None) -> dict:
    """BR-105: tối đa 1 phụ xe. BR-107: chỉ đổi / bỏ khi chuyến chưa chạy; bỏ phụ xe của chuyến đã chốt chỉ được
    với chuyến gần (BR-103)."""
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    if c.trang_thai not in CHUA_CHAY:
        raise LoiNghiepVu("BR-107", f"Chuyến {c.ma_chuyen} đã chạy hoặc đã xong: không gán, đổi phụ xe được", 422)
    if c.tuyen_id is None:
        raise LoiNghiepVu("BR-105", "Chuyến điều xe chạy rỗng không cần phụ xe", 422)
    if phu_xe_id is not None:
        px = db.get(PhuXe, phu_xe_id, with_for_update=True)
        if px is None:
            raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy phụ xe", 404)
        vp = _xet(db, service._khung_cua(db, c), [px], c.id)[px.id]
        if vp:
            raise LoiNghiepVu(vp[0]["ma"], "Không gán được phụ xe", 422, chi_tiet=vp)
    elif c.trang_thai == "DA_CHOT":
        so_don = len(service.don_dang_ghep(db, c.id))
        chan, _ = xet_chot(_phut_lai(db, c), False, so_don, int(cau_hinh.lay(db, "CFG-15")))
        if chan:
            raise LoiNghiepVu(
                "BR-103", "Chuyến đã chốt quá mốc tuyến gần: chỉ đổi phụ xe, không bỏ", 422, chi_tiet=chan
            )
    if c.trang_thai == "DA_CHOT":  # BR-106: lương đã chép lúc chốt; đổi người giữ số đó, gán mới mới lấy theo tuyến
        if phu_xe_id is None:
            c.luong_phu_xe_chot = None
        elif c.phu_xe_id is None:
            c.luong_phu_xe_chot = db.get(Tuyen, c.tuyen_id).dm_luong_phu_xe
    c.phu_xe_id = phu_xe_id
    db.commit()
    return service.chi_tiet(db, c.id)


def roi_chuyen(db: Session, chuyen_id: int, nut_id: int, ly_do: str, nd: NguoiDung) -> dict:
    """BR-107 nghỉ giữa đường: xe chạy tiếp không phụ xe; Điều phối ghi vị trí người đó ở kho rời và chuyển sang
    nghỉ. Lương phụ xe Kế toán nhập tay khi quyết toán."""
    c = db.get(Chuyen, chuyen_id, with_for_update=True)
    if c is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy chuyến", 404)
    if c.trang_thai != "DANG_CHAY":
        raise LoiNghiepVu("BR-107", "Chỉ ghi phụ xe rời chuyến khi chuyến đang chạy; chưa chạy thì đổi hoặc bỏ", 422)
    if c.phu_xe_id is None or c.phu_xe_roi_luc is not None:
        raise LoiNghiepVu("BR-107", f"Chuyến {c.ma_chuyen} không còn phụ xe trên xe", 422)
    if db.get(Nut, nut_id) is None:
        raise LoiNghiepVu("KHONG_TIM_THAY", "Không tìm thấy kho", 404)
    if nut_id not in service.ngu_canh(db, c).thu_tu:  # review #137: chỉ rời xe ở kho trên lộ trình của chuyến
        raise LoiNghiepVu("BR-107", "Phụ xe chỉ rời xe ở kho trên lộ trình của chuyến", 422)
    px = db.get(PhuXe, c.phu_xe_id, with_for_update=True)
    luc = bay_gio()
    c.phu_xe_roi_luc = luc
    px.nghi_tu = luc
    db.add(
        DieuChinhViTri(
            doi_tuong="PHU_XE", doi_tuong_id=px.id, nut_cu_id=None, nut_id=nut_id, ly_do=ly_do, nguoi_id=nd.id
        )
    )
    gio = luc.astimezone(GIO_VN).strftime("%H:%M")
    for doi_tuong, id_, tu, sang in (("CHUYEN", c.id, c.trang_thai, c.trang_thai), ("PHU_XE", px.id, None, "NGHI")):
        db.add(
            LichSuTrangThai(
                doi_tuong=doi_tuong,
                doi_tuong_id=id_,
                tu=tu,
                sang=sang,
                ly_do=f"Phụ xe {px.ho_ten} rời chuyến {c.ma_chuyen} lúc {gio}: {ly_do}",
                nguoi=nd.id,
            )
        )
    db.commit()
    return service.chi_tiet(db, c.id)
