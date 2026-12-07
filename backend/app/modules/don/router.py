from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Body, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.auth.phu_thuoc import can_vai_tro
from app.db import get_db
from app.loi import LoiNghiepVu
from app.luu_tru import KICH_THUOC_TOI_DA
from app.models import NguoiDung
from app.modules.don import service, sua_huy, that_bai
from app.modules.don.schemas import (
    DonCanXuLyRa,
    DonRa,
    DonSua,
    DonVao,
    GhepLaiVao,
    HuyDonVao,
    KhoNhanHangVao,
    KhoVanTuChoiVao,
    TinhCuocRa,
    TinhCuocVao,
    TraHangVao,
    TrangThaiDon,
)
from app.modules.quet.router import SO_ANH_TOI_DA
from app.phan_trang import DanhSach, PhanTrang, phan_trang

router = APIRouter(prefix="/api/don", tags=["don"])
Db = Annotated[Session, Depends(get_db)]

# Điều phối (Quản lý kế thừa) tạo đơn; Kế toán chỉ xem
XEM = Depends(can_vai_tro("DIEU_PHOI", "KE_TOAN"))
DIEU_PHOI = can_vai_tro("DIEU_PHOI")


# Đường dẫn cố định đặt trước đường dẫn có {id} (api.md mục 1)
@router.post("/tinh-cuoc", response_model=TinhCuocRa, dependencies=[Depends(DIEU_PHOI)])
def tinh_cuoc(vao: TinhCuocVao, db: Db):
    return asdict(service.bao_gia(db, vao.nut_lay_id, vao.nut_giao_id, vao.kg, vao.m3))


@router.get("/can-xu-ly", response_model=list[DonCanXuLyRa], dependencies=[Depends(DIEU_PHOI)])
def can_xu_ly(db: Db):
    return that_bai.can_xu_ly(db)


@router.post("", response_model=DonRa, status_code=201)
def tao(vao: DonVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return service.lay(db, service.tao(db, vao, nd).id)


@router.get("", response_model=DanhSach[DonRa], dependencies=[XEM])
def danh_sach(
    db: Db,
    pt: Annotated[PhanTrang, Depends(phan_trang)],
    trang_thai: TrangThaiDon | None = None,
    khach_hang_id: int | None = None,
    tim: str | None = None,
):
    du_lieu, tong = service.danh_sach(db, pt, trang_thai, khach_hang_id, tim)
    return {"du_lieu": du_lieu, "tong": tong}


@router.get("/{don_id}", response_model=DonRa, dependencies=[XEM])
def chi_tiet(don_id: int, db: Db):
    return service.lay(db, don_id)


@router.patch("/{don_id}", response_model=DonRa)
def sua(don_id: int, vao: DonSua, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return sua_huy.sua(db, don_id, vao, nd)


@router.post("/{don_id}/huy", response_model=DonRa)
def huy(don_id: int, vao: HuyDonVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return sua_huy.huy(db, don_id, vao.ly_do, nd)


@router.post("/{don_id}/ghep-lai", response_model=DonRa)
def ghep_lai(don_id: int, vao: GhepLaiVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    return that_bai.ghep_lai(db, don_id, vao, nd)


@router.post("/{don_id}/kho-nhan-lai", response_model=DonRa)
def kho_nhan_lai(
    don_id: int,
    db: Db,
    nd: Annotated[NguoiDung, Depends(DIEU_PHOI)],
    ten_nguoi_nhan: Annotated[str | None, Form(max_length=100)] = None,
    anh: Annotated[list[UploadFile] | None, File()] = None,
    chu_ky: Annotated[UploadFile | None, File()] = None,
):
    """D6 BR-89: hàng ở kho nhận, kho nhận lại (ảnh biên nhận hoặc chữ ký, tên người nhận) → DA_GIAO."""
    if len(anh or []) > SO_ANH_TOI_DA:
        raise LoiNghiepVu("QUA_NHIEU_ANH", f"Tối đa {SO_ANH_TOI_DA} ảnh", 400)
    du_lieu = [a.file.read(KICH_THUOC_TOI_DA + 1) for a in anh or []]
    ky = chu_ky.file.read(KICH_THUOC_TOI_DA + 1) if chu_ky else None
    return that_bai.kho_nhan_lai(db, don_id, du_lieu, ky, ten_nguoi_nhan, nd)


@router.post("/{don_id}/kho-van-tu-choi", response_model=DonRa)
def kho_van_tu_choi(don_id: int, vao: KhoVanTuChoiVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    """D6 BR-37, 89: kho vẫn từ chối khi Điều phối đề nghị nhận lại: đếm một lần."""
    return that_bai.kho_van_tu_choi(db, don_id, vao.ly_do, nd)


@router.post("/{don_id}/kho-nhan-hang", response_model=DonRa)
def kho_nhan_hang(don_id: int, vao: KhoNhanHangVao, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)]):
    """BR-112: ghi kho đã nhận hàng của khách (lúc, người nhận tại kho)."""
    return service.ghi_kho_nhan_hang(db, don_id, vao)


@router.post("/{don_id}/tra-hang", response_model=DonRa)
def tra_hang(
    don_id: int, db: Db, nd: Annotated[NguoiDung, Depends(DIEU_PHOI)], vao: Annotated[TraHangVao | None, Body()] = None
):
    return that_bai.tra_hang(db, don_id, vao.ly_do if vao else None, nd)
