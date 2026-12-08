from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.auth.phu_thuoc import can_vai_tro
from app.db import get_db
from app.loi import LoiNghiepVu
from app.luu_tru import KICH_THUOC_TOI_DA
from app.models import NguoiDung
from app.modules.tien.chi_phi import service as chi_phi
from app.modules.tien.chi_phi.router import SO_ANH_TOI_DA
from app.modules.tien.chi_phi.schemas import ChiPhiRa, LoaiChi, SoLit, SoTien
from app.modules.tien.quyet_toan import service
from app.modules.tien.quyet_toan.schemas import (
    BangQuyetToan,
    DuyetVao,
    KhoanChiRa,
    QuyetToanRa,
    QuyetToanVao,
    TuChoiVao,
)

router = APIRouter(tags=["quyet-toan"])
Db = Annotated[Session, Depends(get_db)]
# Kế toán ghi; Quản lý kế thừa (D7 BR-100). Điều phối, Tài xế không thấy (BR-57)
KeToan = Annotated[NguoiDung, Depends(can_vai_tro("KE_TOAN"))]
XEM = Depends(can_vai_tro("KE_TOAN", "QUAN_LY"))


@router.post("/api/chi-phi/{chi_phi_id}/duyet", response_model=KhoanChiRa)
def duyet(chi_phi_id: int, vao: DuyetVao, db: Db, nd: KeToan):
    return service.duyet(db, chi_phi_id, vao.so_tien_duyet, vao.ly_do, nd)


@router.post("/api/chi-phi/{chi_phi_id}/tu-choi", response_model=KhoanChiRa)
def tu_choi(chi_phi_id: int, vao: TuChoiVao, db: Db, nd: KeToan):
    return service.tu_choi(db, chi_phi_id, vao.ly_do, nd)


@router.post("/api/chuyen/{chuyen_id}/chi-phi-ho", response_model=ChiPhiRa, status_code=201)
def chi_phi_ho(
    chuyen_id: int,
    db: Db,
    nd: KeToan,
    loai: Annotated[LoaiChi, Form()],
    so_tien: Annotated[SoTien, Form()],
    ly_do: Annotated[str | None, Form(max_length=300)] = None,
    so_lit: Annotated[SoLit | None, Form()] = None,
    ghi_chu: Annotated[str | None, Form(max_length=500)] = None,
    anh: Annotated[list[UploadFile] | None, File()] = None,
):
    """D7 BR-100: nhập chi phí hộ tài xế (ảnh, lý do bắt buộc); người nhập không tự duyệt được."""
    if len(anh or []) > SO_ANH_TOI_DA:
        raise LoiNghiepVu("QUA_NHIEU_ANH", f"Tối đa {SO_ANH_TOI_DA} ảnh", 400)
    du_lieu = [a.file.read(KICH_THUOC_TOI_DA + 1) for a in anh or []]
    return chi_phi.ghi_ho(db, nd, chuyen_id, loai, so_tien, so_lit, ghi_chu, du_lieu, ly_do)


@router.get("/api/chuyen/{chuyen_id}/quyet-toan", response_model=BangQuyetToan, dependencies=[XEM])
def bang(chuyen_id: int, db: Db):
    return service.bang(db, chuyen_id)


@router.post("/api/chuyen/{chuyen_id}/quyet-toan", response_model=QuyetToanRa)
def quyet_toan(chuyen_id: int, vao: QuyetToanVao, db: Db, nd: KeToan):
    return service.quyet_toan(db, chuyen_id, vao, nd)
