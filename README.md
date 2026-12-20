# Hệ thống quản lý vận tải cho doanh nghiệp vận tải hàng hóa nhỏ

Đồ án chuyên ngành CNPM – Nhóm 8

- Đặng Lê Tấn Tài
- Nguyễn Đỗ Tuấn Kiệt

Thời gian thực hiện: 12/10–20/12/2026

Hướng dẫn dùng Claude Code: xem `docs/SKILLS.md`

## Giới thiệu

Web quản lý vận tải cho doanh nghiệp nhỏ, **chuyến xe là trung tâm**: điều phối ghép đơn hàng vào chuyến (kiểm tải trọng, giờ lái, giấy tờ), chốt chuyến, tài xế quét mã lấy và giao hàng trên điện thoại, kế toán duyệt chi phí rồi quyết toán khóa sổ, theo dõi công nợ và lãi lỗ. Bốn vai trò: Quản lý, Điều phối viên, Kế toán, Tài xế; khách tra cứu đơn không cần tài khoản.

Công nghệ: FastAPI (Python 3.12) + PostgreSQL 16 (Docker) + React/TypeScript (Vite).

| Thư mục | Nội dung |
|---|---|
| `backend/` | API, quy tắc nghiệp vụ, migration, lệnh nạp dữ liệu demo (`seed/`), test (1.000+ test) |
| `frontend/` | Giao diện web (máy tính và điện thoại 360 px cho tài xế) |
| `docs/` | Nghiệp vụ, use case, thiết kế, API, story từng chức năng, ảnh bằng chứng kiểm thử, báo cáo kiểm thử |

## Chạy bản demo

Cần: Docker Desktop (đang chạy), Python 3.12, Node.js 24. Từng bước cài đặt chi tiết: [docs/cai-moi-truong.md](docs/cai-moi-truong.md).

1. **Tạo file `.env`** ở thư mục gốc: chép từ `.env.example`, điền giá trị (xem mẫu ở `docs/cai-moi-truong.md` mục 3). Phải có `APP_ENV=dev`. Không đưa `.env` cho ai và không commit.
2. **Bật cơ sở dữ liệu** (PowerShell, thư mục gốc):

   ```powershell
   docker compose up -d db
   ```

3. **Cài và chạy backend** (cửa sổ PowerShell thứ nhất):

   ```powershell
   cd backend
   python -m venv .venv
   .venv\Scripts\pip install -r requirements-dev.txt
   .venv\Scripts\alembic upgrade head
   .venv\Scripts\python -m seed.demo
   .venv\Scripts\uvicorn app.main:app --port 8000
   ```

   `seed.demo` nạp sẵn xe, tài xế, khách, tuyến, bảng giá, 7 ngày chuyến đã quyết toán và chuyến hôm nay ở đủ trạng thái (đang chạy trễ, có sự cố, chờ quyết toán, đã chốt, đang lập, hủy). **Chạy trong khoảng 7:00–18:00** (giờ máy) để chuyến hôm nay không vắt qua nửa đêm. Ngoài giờ đó hoặc muốn nạp thêm ngày: xem `docs/cai-moi-truong.md` mục 8.

4. **Cài và chạy giao diện** (cửa sổ thứ hai):

   ```powershell
   cd frontend
   npm ci
   npm run dev
   ```

5. Mở **http://127.0.0.1:5173**.

**Tài khoản demo** (mật khẩu chung `demo12345`, chỉ dùng trên máy mình; bản public dùng mật khẩu khác, nhóm gửi riêng):

| Tên đăng nhập | Vai trò | Thử gì |
|---|---|---|
| `dieuphoi` | Điều phối viên | Chuyến trong ngày, lập chuyến, ghép đơn, chốt, theo dõi trễ / sự cố |
| `ketoan` | Kế toán | Duyệt chi phí, quyết toán, công nợ, tạm ứng |
| `quanly` | Quản lý | Tổng quan, báo cáo lãi lỗ, hiệu suất xe, người dùng, bảng giá |
| `taixe`, `taixe04` (cũng có `taixe01`…`taixe05`) | Tài xế (`taixe` và `taixe04` có chuyến đang chạy hôm nay) | Màn tài xế làm cho điện thoại: trên máy chạy demo, **thu hẹp cửa sổ còn khoảng 360 px** (hoặc F12 → chế độ điện thoại) rồi thử bắt đầu, quét lấy, giao, chi phí, sự cố, kết thúc |

**Tra cứu đơn cho khách** (không cần đăng nhập): **http://127.0.0.1:5173/tra-cuu**. Lấy mã đơn ở trang Đơn hàng của Điều phối, nhập kèm 4 số cuối số điện thoại người gửi hoặc người nhận (xem trong hộp **Sửa** của đơn).

Bản demo chỉ mở được trên chính máy chạy nó (`127.0.0.1`): điện thoại khác không vào được, và camera quét mã QR cần HTTPS. Không có camera thì ở màn tài xế gõ mã đơn thay cho quét.

**Lỗi hay gặp:** cổng 5432 đã bị PostgreSQL khác trên máy chiếm, Docker Desktop chưa mở, thiếu `.env`… Cách xử lý từng lỗi: `docs/cai-moi-truong.md` mục "Lỗi hay gặp".

**Chạy test tự động** (backend, cần CSDL đang chạy): `cd backend; .venv\Scripts\python -m pytest`.

## Bản public (Render + Supabase)

Một web service trên Render chạy `Dockerfile` ở thư mục gốc: dựng giao diện React rồi để FastAPI phục vụ luôn (`docs/kien-truc.md` KT-02). Supabase giữ CSDL và ảnh (bucket private, KT-07). Render theo nhánh `main`: mỗi lần `main` có commit mới là tự dựng lại, chạy `alembic upgrade head` lúc khởi động.

**1. Supabase**
- Tạo project. Ở Storage tạo bucket **private** (tắt Public), ví dụ `anh`.
- Lấy chuỗi kết nối ở **Connect → Session pooler** (cổng 5432). Không dùng Direct connection (chỉ IPv6, Render miễn phí không gọi được) và không dùng Transaction pooler cổng 6543 (lỗi prepared statement). Đổi đầu `postgresql://` thành `postgresql+psycopg://`, thêm `?sslmode=require` ở cuối.
- Lấy Project URL và một khóa quyền máy chủ (Project Settings → API Keys): khóa bí mật `sb_secret_…`, hoặc khóa `service_role` ở thẻ Legacy; code nhận cả hai. Khóa này chỉ đặt trên Render, không đưa vào giao diện hay repo.

**2. Render** (New → Web Service → repo này, nhánh `main`, Language: Docker, gói Free). Health check path: `/api/health`. Environment:

| Biến | Giá trị |
|---|---|
| `APP_ENV` | `demo` (tắt `/docs`, bắt buộc mật khẩu demo riêng) |
| `DATABASE_URL` | chuỗi Session pooler ở bước 1 |
| `JWT_SECRET` | sinh mới, **không dùng lại khóa máy dev**: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `LUU_TRU` | `supabase` |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_BUCKET` | ở bước 1 |
| `SO_PROXY` | `3` (đo trên Render 20/12: để `1` thì lấy nhầm IP proxy, người mạng khác bị chặn lây; dùng để lấy đúng IP khách khi giới hạn tra cứu đơn). Đổi số thì thử lại như `docs/test-evidence/UC-28/du-lieu.md` |

**3. Nạp dữ liệu demo lên Supabase** (từ máy mình, PowerShell, thư mục `backend`, trong khoảng 7:00–18:00). Đặt biến cho riêng cửa sổ này, không ghi vào `.env`:

```powershell
$env:APP_ENV="demo"; $env:LUU_TRU="supabase"; $env:DATABASE_URL="<chuỗi Session pooler>"
$env:SUPABASE_URL="<Project URL>"; $env:SUPABASE_SERVICE_ROLE_KEY="<khóa service_role>"; $env:SUPABASE_BUCKET="anh"
$env:MAT_KHAU_DEMO="<mật khẩu riêng, ít nhất 8 ký tự>"
.venv\Scripts\alembic upgrade head
.venv\Scripts\python -m seed.demo
```

Mọi tài khoản demo (`dieuphoi`, `ketoan`, `quanly`, `taixe`, `taixe01`…) dùng `MAT_KHAU_DEMO`. Mật khẩu này chỉ gửi riêng cho thầy. Seed nạp ảnh mẫu thẳng lên bucket. Đổi mật khẩu sau này: `.venv\Scripts\python -m app.tai_khoan_demo <mật khẩu mới>` với cùng các biến trên (chỉ đặt lại 4 tài khoản vai trò; tài xế `taixe01`… đổi trong trang Người dùng).

**4. Kiểm lại trên link public:** đăng nhập đủ 4 vai trò; tài xế chụp ảnh chi phí, Kế toán mở xem được; vào Manual Deploy → Deploy latest commit, ảnh vẫn còn; `/docs` không còn trang Swagger (hiện trang của giao diện).

**Trước hôm thầy xem**
- **Sao lưu** (bản miễn phí của Supabase không cho tải bản sao lưu): dùng `pg_dump` cùng đời với Supabase (Settings → Infrastructure ghi phiên bản Postgres, ví dụ 17). Lưu file ra ngoài thư mục repo, vì có dữ liệu tài khoản:

  ```powershell
  docker run --rm -v "${PWD}:/out" postgres:17 pg_dump "<chuỗi Session pooler, bỏ +psycopg>" -Fc -f /out/qlvc-sao-luu.dump
  ```

  Khôi phục: `pg_restore --clean --if-exists -d "<chuỗi>" qlvc-sao-luu.dump` (cũng chạy qua `docker run` như trên). Ảnh trong bucket không nằm trong bản dump.
- **Sáng hôm thầy xem** (7:00–18:00): seed tính ngày theo lúc chạy lệnh, nên "Chuyến hôm nay" của lần nạp cũ sẽ trống. Sao lưu, rồi chạy lại bước 3 với `python -m seed.demo --ngay-moi` (thêm chuyến hôm nay, kết thúc chuyến cũ còn treo).
- **Mở trang trước một lần:** Render miễn phí ngủ sau 15 phút không ai vào, lần đầu chờ khoảng 1 phút, có lúc tới 3 phút (trong lúc đó trả 502). Mở trước ít nhất 5 phút; gặp 502 thì đợi 2–3 phút rồi tải lại.
- **Giữ app thức từ lúc nộp tới khi bảo vệ xong:** UptimeRobot (gói Free), loại **Keyword**, URL `https://<tên>.onrender.com/api/health`, từ khóa `trang_thai`, báo khi từ khóa không có, 5 phút một lần. `/api/health` chỉ nhận `GET`, gọi `HEAD` trả 405. Render Free cho khoảng 750 giờ mỗi tháng, đủ một app chạy liên tục. Bảo vệ xong thì tắt.
- **Supabase tạm dừng** project miễn phí sau 7 ngày không dùng; bị dừng thì phải vào dashboard bật lại bằng tay. Workflow `.github/workflows/giu-thuc.yml` gọi `/api/health` (có chạm CSDL) 3 ngày một lần: đặt biến `URL_PUBLIC` ở Settings → Secrets and variables → Actions → **Variables** (ví dụ `https://<tên>.onrender.com`). Khi app đang ngủ, workflow có thể không đánh thức được (20/12: 502 suốt 10 phút, Render trả `x-render-routing: no-deploy`), nên đừng chỉ dựa vào nó. Chấm xong thì tắt workflow (Actions → giu-thuc → Disable).

## Chạy lúc dev

Hướng dẫn cài từng bước trên Windows: [docs/cai-moi-truong.md](docs/cai-moi-truong.md).

Phiên bản package được ghim. Muốn cài hoặc nâng package thì hỏi nhóm trước (CLAUDE.md), rồi cập nhật `requirements*.txt` hoặc `package-lock.json`.
