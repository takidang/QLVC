from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime
from sqlalchemy.orm import Session

from app.auth.phu_thuoc import can_vai_tro
from app.db import get_db
from app.models import Chuyen, NguoiDung
from app.modules.chuyen import nhan_nghi, phu_xe, service, them_don, theo_doi
from app.modules.chuyen.schemas import (
    ChotVao,
    ChuyenChiTiet,
    ChuyenNgay,
    ChuyenRa,
    ChuyenVao,
    DieuXeVao,
    DongSuCoVao,
    GanPhuXeVao,
    GhepVao,
    GoDonThemVao,
    GoiYThem,
    HuyVao,
    KetThucSuCoVao,
    PhanCongVao,
    PhuXeKhaDung,
    PhuXeRoiVao,
    SuaGioLaiVao,
    SuCoRa,
    TaiXeKhaDung,
    ThemDonVao,
    TrangThaiChuyen,
    TuChoiVao,
    XacNhanTuChoiVao,
    XeCho,
    XeKhaDung,
)
from app.modules.don.schemas import DonRa
from app.phan_trang import DanhSach, PhanTrang, phan_trang

router = APIRouter(prefix="/api/chuyen", tags=["chuyen"])
Db = Annotated[Session, Depends(get_db)]

# Điều phối (Quản lý kế thừa) lập chuyến; Kế toán chỉ xem chuyến
XEM = Depends(can_vai_tro("DIEU_PHOI", "KE_TOAN"))
DIEU_PHOI = can_vai_tro("DIEU_PHOI")


# Đường dẫn cố định đặt trước đường dẫn có {id} (api.md mục 1)
@router.get("/xe-kha-dung", response_model=list[XeKhaDung], dependencies=[Depends(DIEU_PHOI)])
def xe_kha_dung(tuyen_id: int, khoi_hanh: AwareDatetime, db: Db):
    return service.xe_kha_dung(db, tuyen_id, khoi_hanh)


@router.get("/tai-xe-kha-dung", response_model=list[TaiXeKhaDung], dependencies=[Depends(DIEU_PHOI)])
def tai_xe_kha_dung(tuyen_id: int, khoi_hanh: AwareDatetime, db: Db, xe_id: int | None = None):
    return service.tai_xe_kha_dung(db, tuyen_id, khoi_hanh, xe_id)


@router.get("/xe-cho", response_model=list[XeCho], dependencies=[Depends(DIEU_PHOI)])
def xe_cho(db: Db):
    """BR-101: xe đứng ở kho không có chuyến kế; chỉ số liệu, Điều phối tự quyết."""
    return nhan_nghi.xe_cho(db)


@router.post("/tai-xe/{tai_xe_id}/san-sang", status_code=204)
def san_sang_ho(tai_xe_id: int, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    """BR-85: Điều phối bấm "Sẵn sàng nhận chuyến" hộ tài xế (ghi "qua điện thoại")."""
    nhan_nghi.san_sang(db, tai_xe_id, nd, True)


@router.post("", response_model=ChuyenRa, status_code=201)
def tao(vao: ChuyenVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    chuyen_id = service.tao(db, vao, nd)
    return service.lay(db, chuyen_id) | {"canh_bao_gio": service.canh_bao_gio(db, db.get(Chuyen, chuyen_id))}


@router.post("/dieu-xe", response_model=ChuyenRa, status_code=201)
def tao_dieu_xe(vao: DieuXeVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    """D1-AC8, BR-77: chuyến điều xe rỗng tới kho khác hoặc về bãi."""
    return service.lay(db, service.tao_dieu_xe(db, vao, nd))


@router.get("", response_model=DanhSach[ChuyenNgay], dependencies=[XEM])
def danh_sach(
    db: Db,
    pt: Annotated[PhanTrang, Depends(phan_trang)],
    trang_thai: TrangThaiChuyen | None = None,
    ngay: date | None = None,
    tuyen_id: int | None = None,
    tu_khoa: Annotated[str | None, Query(max_length=100)] = None,
):
    du_lieu, tong = service.danh_sach(db, pt, trang_thai, ngay, tuyen_id, tu_khoa)
    if ngay:  # bảng chuyến trong ngày: tiến độ, % đầy, cờ (UC-32)
        du_lieu = theo_doi.bang_ngay(db, du_lieu)
    return {"du_lieu": du_lieu, "tong": tong}


@router.get("/{chuyen_id}", response_model=ChuyenChiTiet, dependencies=[XEM])
def chi_tiet(chuyen_id: int, db: Db):
    return theo_doi.chi_tiet(db, chuyen_id)


@router.get("/{chuyen_id}/xe-kha-dung", response_model=list[XeKhaDung], dependencies=[Depends(DIEU_PHOI)])
def xe_kha_dung_chuyen(chuyen_id: int, db: Db):
    return service.xe_kha_dung_chuyen(db, chuyen_id)


@router.get("/{chuyen_id}/tai-xe-kha-dung", response_model=list[TaiXeKhaDung], dependencies=[Depends(DIEU_PHOI)])
def tai_xe_kha_dung_chuyen(chuyen_id: int, db: Db, xe_id: int | None = None):
    return service.tai_xe_kha_dung_chuyen(db, chuyen_id, xe_id)


@router.put("/{chuyen_id}/phan-cong", response_model=ChuyenChiTiet, dependencies=[Depends(DIEU_PHOI)])
def phan_cong(chuyen_id: int, vao: PhanCongVao, db: Db):
    return service.phan_cong(db, chuyen_id, vao.xe_id, vao.tai_xe_id)


@router.get("/{chuyen_id}/don-phu-hop", response_model=list[DonRa], dependencies=[Depends(DIEU_PHOI)])
def don_phu_hop(chuyen_id: int, db: Db):
    return service.don_phu_hop(db, chuyen_id)


@router.post("/{chuyen_id}/ghep", response_model=ChuyenChiTiet)
def ghep(chuyen_id: int, vao: GhepVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return service.ghep(db, chuyen_id, vao.don_ids, nd)


@router.post("/{chuyen_id}/go", response_model=ChuyenChiTiet)
def go(chuyen_id: int, vao: GhepVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return service.go(db, chuyen_id, vao.don_ids, nd)


# Story D3 PR B: thêm đơn khi xe đang ở kho (BR-79…82), "Không thêm" (BR-80), gỡ đơn thêm (BR-99)
@router.get("/{chuyen_id}/goi-y-them", response_model=GoiYThem, dependencies=[Depends(DIEU_PHOI)])
def goi_y_them(chuyen_id: int, db: Db):
    return them_don.goi_y(db, chuyen_id)


@router.post("/{chuyen_id}/them-don", response_model=ChuyenChiTiet)
def them_don_dang_chay(chuyen_id: int, vao: ThemDonVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    them_don.them(db, chuyen_id, vao.don_id, vao.ly_do, nd)
    return theo_doi.chi_tiet(db, chuyen_id)


@router.post("/{chuyen_id}/go-don-them", response_model=ChuyenChiTiet)
def go_don_them(chuyen_id: int, vao: GoDonThemVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    them_don.go(db, chuyen_id, vao.don_id, nd)
    return theo_doi.chi_tiet(db, chuyen_id)


@router.post("/{chuyen_id}/khong-them", response_model=ChuyenChiTiet, dependencies=[Depends(DIEU_PHOI)])
def khong_them(chuyen_id: int, db: Db):
    them_don.khong_them(db, chuyen_id)
    return theo_doi.chi_tiet(db, chuyen_id)


@router.post("/{chuyen_id}/chot", response_model=ChuyenChiTiet)
def chot(chuyen_id: int, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)], vao: ChotVao | None = None):
    vao = vao or ChotVao()
    return service.chot(db, chuyen_id, vao.xac_nhan_chay_rong, vao.xac_nhan_lai_am, nd, vao.kho_cuoi_id)


@router.post("/{chuyen_id}/mo-chot", response_model=ChuyenChiTiet)
def mo_chot(chuyen_id: int, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return service.mo_chot(db, chuyen_id, nd)


@router.post("/{chuyen_id}/cho-bat-dau", response_model=ChuyenChiTiet)
def cho_bat_dau(chuyen_id: int, vao: HuyVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    """BR-26: Điều phối xác nhận cho tài xế bắt đầu ngoài khung giờ, bắt buộc lý do."""
    return service.cho_bat_dau(db, chuyen_id, vao.ly_do, nd)


@router.post("/{chuyen_id}/huy", response_model=ChuyenChiTiet)
def huy(chuyen_id: int, vao: HuyVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return service.huy(db, chuyen_id, vao.ly_do, nd)


@router.post("/{chuyen_id}/ket-thuc-su-co", response_model=ChuyenChiTiet)
def ket_thuc_su_co(chuyen_id: int, vao: KetThucSuCoVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return theo_doi.ket_thuc_su_co(db, chuyen_id, vao.ly_do, vao.km_ket_thuc, nd, vao.nut_dung_id)


# ---------- D4 PR B ----------


@router.put("/{chuyen_id}/gio-lai-that", response_model=ChuyenChiTiet)
def sua_gio_lai(chuyen_id: int, vao: SuaGioLaiVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return nhan_nghi.sua_gio_lai(db, chuyen_id, vao.phut, vao.ly_do, nd)


@router.post("/{chuyen_id}/tu-choi", response_model=ChuyenChiTiet)
def tu_choi_ho(chuyen_id: int, vao: TuChoiVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    """BR-87: Điều phối ghi hộ khi tài xế báo qua điện thoại."""
    return nhan_nghi.tu_choi_ho(db, chuyen_id, vao.ly_do, nd)


@router.post("/{chuyen_id}/tu-choi/xac-nhan", response_model=ChuyenChiTiet)
def xac_nhan_tu_choi(chuyen_id: int, vao: XacNhanTuChoiVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return nhan_nghi.xac_nhan_tu_choi(db, chuyen_id, vao.tai_xe_id, nd)


@router.post("/{chuyen_id}/tu-choi/bac", response_model=ChuyenChiTiet)
def bac_tu_choi(chuyen_id: int, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return nhan_nghi.bac_tu_choi(db, chuyen_id, nd)


@router.get("/{chuyen_id}/phu-xe-kha-dung", response_model=list[PhuXeKhaDung], dependencies=[Depends(DIEU_PHOI)])
def phu_xe_kha_dung(chuyen_id: int, db: Db):
    """D5 BR-105: phụ xe kèm lý do loại; người cũ vừa xong ở kho đầu được gợi ý."""
    return phu_xe.kha_dung(db, chuyen_id)


@router.put("/{chuyen_id}/phu-xe", response_model=ChuyenChiTiet, dependencies=[Depends(DIEU_PHOI)])
def gan_phu_xe(chuyen_id: int, vao: GanPhuXeVao, db: Db):
    """D5 BR-105, 107: gán / đổi / bỏ phụ xe khi chuyến chưa chạy."""
    return phu_xe.gan(db, chuyen_id, vao.phu_xe_id)


@router.post("/{chuyen_id}/phu-xe/roi", response_model=ChuyenChiTiet)
def phu_xe_roi(chuyen_id: int, vao: PhuXeRoiVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    """D5 BR-107: phụ xe nghỉ giữa đường, xe chạy tiếp không phụ xe."""
    return phu_xe.roi_chuyen(db, chuyen_id, vao.nut_id, vao.ly_do, nd)


# Sự cố do tài xế báo ở UC-33 (Kiệt); Điều phối đóng ở UC-32. Đặt trong module chuyến, không tạo module su_co
router_su_co = APIRouter(prefix="/api/su-co", tags=["su-co"])


@router_su_co.post("/{su_co_id}/dong", response_model=SuCoRa, dependencies=[Depends(DIEU_PHOI)])
def dong_su_co(su_co_id: int, vao: DongSuCoVao, db: Db):
    return theo_doi.dong_su_co(db, su_co_id, vao.cach_xu_ly)
