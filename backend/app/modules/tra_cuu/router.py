from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.modules.tra_cuu import service
from app.modules.tra_cuu.schemas import TraCuuRa, TraCuuVao

router = APIRouter(prefix="/api/tra-cuu", tags=["tra-cuu"])


@router.post("", response_model=TraCuuRa)
def tra_cuu(vao: TraCuuVao, request: Request, db: Annotated[Session, Depends(get_db)]):
    # Không đăng nhập (BR-59): giới hạn tần suất theo IP của khách (NFR-SEC-05, docs/api.md mục 3.4)
    return service.tra_cuu(db, ip_khach(request), vao.ma_don, vao.sdt_4_so_cuoi)


def ip_khach(request: Request) -> str:
    """IP thật của khách. Máy dev (`SO_PROXY=0`): IP kết nối. Sau `SO_PROXY` proxy tin được (Render: 1): mỗi proxy nối
    IP nó thấy vào CUỐI X-Forwarded-For, nên lấy phần tử thứ SO_PROXY tính từ phải. Phần đầu khách tự gửi được
    (TR-09): uvicorn `--forwarded-allow-ips="*"` lấy phần tử đầu nên bị lách, vì vậy chạy `--no-proxy-headers`."""
    n = get_settings().so_proxy
    ket_noi = request.client.host if request.client else "?"
    if n == 0:
        return ket_noi
    ds = [x.strip() for x in ",".join(request.headers.getlist("x-forwarded-for")).split(",") if x.strip()]
    return ds[-n] if len(ds) >= n else ket_noi
