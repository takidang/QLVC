import { goi, guiJson, query } from './goi'
import type { DanhSach } from './xe'
import type { Don } from './don'
import type { DiemDung as DiemDungKho, TaiHienTai } from './toi'

// shortcut: kiểu viết tay, thay bằng kiểu sinh từ OpenAPI (kien-truc.md KT-06) khi nhóm chọn công cụ sinh
export type Chuyen = {
  id: number
  ma_chuyen: string
  tuyen_id: number | null // chuyến điều xe không có tuyến (BR-77)
  ma_tuyen: string
  ten_tuyen: string
  xe_id: number
  bien_so: string
  tai_xe_id: number
  ten_tai_xe: string
  khoi_hanh_du_kien: string
  ket_thuc_du_kien: string
  trang_thai: string
  // UC-32: chỉ có khi lọc theo ngày (bảng chuyến trong ngày)
  theo_doi?: {
    xong: number
    tong: number
    ty_le_lap_day: string
    co: string[]
    chong: string[]
    // UC-32 mở rộng (PR #41): trạng thái từng điểm theo thứ tự lịch trình, phút trễ lượt quét gần nhất
    // (âm là sớm), vị trí lượt quét có GPS gần nhất (lat, lng là chuỗi thập phân)
    diem?: ('XONG' | 'THAT_BAI' | 'DANG_TOI' | 'CHUA')[]
    tre_phut?: number | null
    vi_tri?: { lat: string; lng: string; luc: string; nut: string } | null
    // PR #54 (BR-73): kết thúc dự kiến + độ trễ lượt quét gần nhất; null khi chuyến không đang chạy
    ket_thuc_dang_chay?: string | null
  } | null
  canh_bao_gio?: LyDo[] // D4: chỉ khi LAP / DA_CHOT, không chặn
}
export type ChuyenVao = {
  tuyen_id: number | null // chuyến điều xe không có tuyến (BR-77)
  khoi_hanh_du_kien: string
  xe_id: number
  tai_xe_id: number
}
export type LyDo = { ma: string; thong_diep: string }
export type XeKhaDung = {
  id: number
  bien_so: string
  tai_trong_kg: number
  the_tich_m3: string
  vi_tri: string // nơi xe đứng lúc chuyến rời đi (BR-74)
  kha_dung: boolean
  ly_do: LyDo[]
}
export type TaiXeKhaDung = {
  id: number
  ho_ten: string
  hang_gplx: string
  vi_tri: string // BR-75
  kha_dung: boolean
  ly_do: LyDo[]
  // D4: cảnh báo không chặn (chưa quen tuyến BR-110, giờ làm việc BR-19/111), phút lái còn trong 24 giờ (BR-18)
  canh_bao: LyDo[]
  quen_tuyen: boolean
  phut_lai_con: number
  // D4 PR B: trạng thái nhận chuyến lúc chuyến bắt đầu (BR-85); gợi ý tài xế cũ chạy tiếp (BR-86)
  trang_thai_nhan: 'DANG_CHAY' | 'SAN_SANG' | 'NGHI' | 'CHO_TRA_LOI'
  goi_y: boolean
  som_nhat: string | null
}

export const danhSachChuyen = (loc: {
  trang_thai?: string
  ngay?: string
  tu_khoa?: string
  trang?: number
  so_dong?: number
}) => goi<DanhSach<Chuyen>>(`/api/chuyen?${query(loc)}`)
export const lapChuyen = (vao: ChuyenVao) => guiJson<Chuyen>('/api/chuyen', 'POST', vao)
export const xeKhaDung = (tuyen_id: number, khoi_hanh: string) =>
  goi<XeKhaDung[]>(`/api/chuyen/xe-kha-dung?${query({ tuyen_id, khoi_hanh })}`)
export const taiXeKhaDung = (tuyen_id: number, khoi_hanh: string, xe_id?: number) =>
  goi<TaiXeKhaDung[]>(`/api/chuyen/tai-xe-kha-dung?${query({ tuyen_id, khoi_hanh, xe_id })}`)

export type DiemDung = {
  thu_tu: number
  nut: string
  viec: 'LAY' | 'GIAO'
  don_id: number
  ma_don: string
  eta: string // giờ tới kho (0.6: mọi việc cùng kho chung giờ)
  roi?: string | null // giờ rời kho dự kiến
  phut_dung?: number
  eta_ke_hoach?: string | null
  thuc_te?: string | null
  ket_qua?: string | null
  tre_phut?: number | null
  lat?: string | null
  lng?: string | null
}
export type ChuyenChiTiet = Chuyen & {
  tai_trong: { da_dung_kg: string; toi_da_kg: number }
  the_tich: { da_dung_m3: string; toi_da_m3: string }
  ty_le_lap_day: string
  lich_trinh: DiemDung[]
  lai_du_kien: number
  canh_bao_lai_am: boolean
  chay_rong: boolean
  cho_bat_dau_ngoai_khung?: boolean // BR-26: Điều phối đã cho bắt đầu ngoài khung giờ
  don: Don[]
  chua_ghi_kho_nhan?: string[] // BR-112: mã đơn chưa ghi kho đã nhận hàng (chốt vẫn được)
  // UC-32: chỉ có ở GET chi tiết (không có trong kết quả ghép / gỡ / chốt)
  co?: string[] | null
  chong?: string[] | null
  ket_thuc_dang_chay?: string | null
  ket_thuc_bat_thuong?: boolean | null
  ly_do_ket_thuc?: string | null
  km_bat_dau?: number | null
  km_ket_thuc?: number | null
  dong_thoi_gian?: { luc: string; loai: string; noi_dung: string; nguoi?: string | null }[] | null
  tien?: { dinh_muc: number; luong: number; tam_ung_hieu_luc: number; doanh_thu: number } | null
  su_co?: SuCo[] | null
  // D4 PR B
  gio_lai_that?: { du_kien: number; tinh: number; sua: number | null } | null // BR-83, phút
  tu_choi?: { ten_tai_xe: string; ly_do: string; qua_dien_thoai: boolean; luc: string } | null // BR-87
  don_cho_chieu_ve?: number | null // BR-101
  // Story D5: phụ xe (BR-103…108)
  phu_xe_id?: number | null
  ten_phu_xe?: string | null
  phu_xe_roi_luc?: string | null // BR-107
  luong_phu_xe?: number // BR-106, đã trừ trong lãi dự kiến
  nhac_phu_xe?: LyDo[] // BR-103 nhắc / sẽ chặn khi chốt, BR-108 gợi ý
  // Story D3: điểm dừng (tới / rời, trễ BR-73) và tải hiện tại (BR-97) khi chuyến đang chạy
  diem_dung?: DiemDungKho[] | null
  tai_hien_tai?: TaiHienTai | null
}
export type SuCo = {
  id: number
  loai: string
  ghi_chu: string | null
  trang_thai: string
  cach_xu_ly: string | null
  luc: string
}
// Vi phạm khi ghép/gỡ: don_id null là vi phạm của cả chuyến (tải, thể tích, giấy tờ, trùng lịch)
export type ViPhamGhep = { don_id: number | null; ma: string; thong_diep: string }

// UC-30: gợi ý nguy cơ trễ chuyến từ mô hình thử nghiệm (chỉ gợi ý, KT-08)
export type MucNguyCoTre = 'THAP' | 'TRUNG_BINH' | 'CAO'
export type YeuToDuDoanTre = {
  ma: string
  ten: string
  huong: 'TANG' | 'GIAM'
  gia_tri: number
}
export type NguonDuDoanTre = {
  dataset?: string
  ngay_train?: string
  so_mau?: number
  auc?: number
}
export type DuDoanTre = {
  co_du_doan: boolean
  xac_suat?: number | null
  muc?: MucNguyCoTre | null
  yeu_to?: YeuToDuDoanTre[] | null
  nguon?: NguonDuDoanTre | null
}
export type DuDoanChuyenNgay = {
  chuyen_id: number
  ma_chuyen: string
  muc: MucNguyCoTre
  xac_suat: number
}
export type DuDoanNgay = {
  du_lieu: DuDoanChuyenNgay[]
}

export const chiTietChuyen = (id: number) => goi<ChuyenChiTiet>(`/api/chuyen/${id}`)
export const duDoanTre = (id: number) => goi<DuDoanTre>(`/api/chuyen/${id}/du-doan-tre`)
export const duDoanTreNgay = (ngay: string) =>
  goi<DuDoanNgay>(`/api/du-doan-tre?${query({ ngay })}`)
export const donPhuHop = (id: number) => goi<Don[]>(`/api/chuyen/${id}/don-phu-hop`)
export const ghepDon = (id: number, don_ids: number[]) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/ghep`, 'POST', { don_ids })
export const goDon = (id: number, don_ids: number[]) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/go`, 'POST', { don_ids })

// UC-12: đổi xe, tài xế khi chuyến LAP
export const xeKhaDungChuyen = (id: number) => goi<XeKhaDung[]>(`/api/chuyen/${id}/xe-kha-dung`)
export const taiXeKhaDungChuyen = (id: number, xe_id?: number) =>
  goi<TaiXeKhaDung[]>(`/api/chuyen/${id}/tai-xe-kha-dung?${query({ xe_id })}`)
export const phanCong = (id: number, xe_id: number, tai_xe_id: number) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/phan-cong`, 'PUT', { xe_id, tai_xe_id })

// Chốt (UC-15): máy chủ trả 422 BR-23 (chuyến rỗng) / BR-52 (lãi âm) khi thiếu xác nhận
// 0.6: kho_cuoi_id – kho cuối chuyến; trống = kho giao xa nhất, chuyến 0 đơn bắt buộc chọn (BR-23)
export type XacNhanChot = {
  xac_nhan_chay_rong?: boolean
  xac_nhan_lai_am?: boolean
  kho_cuoi_id?: number
}
export const chotChuyen = (id: number, xn: XacNhanChot) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/chot`, 'POST', xn)
export const moChotChuyen = (id: number) =>
  goi<ChuyenChiTiet>(`/api/chuyen/${id}/mo-chot`, { method: 'POST' })

// BR-26: cho tài xế bắt đầu chuyến đã chốt ngoài khung giờ, lý do bắt buộc
export const choBatDau = (id: number, ly_do: string) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/cho-bat-dau`, 'POST', { ly_do })

// Hủy (UC-16): lý do bắt buộc; còn tạm ứng hoặc chuyến đã chạy → 409 BR-25
export const huyChuyen = (id: number, ly_do: string) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/huy`, 'POST', { ly_do })

// UC-32: kết thúc do sự cố (BR-68), đóng sự cố tài xế báo (UC-33)
// 0.6: nut_dung_id – kho gần nơi xe dừng, bắt buộc (BR-68)
export const ketThucSuCo = (
  id: number,
  ly_do: string,
  km_ket_thuc: number | null,
  nut_dung_id: number,
) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/ket-thuc-su-co`, 'POST', {
    ly_do,
    km_ket_thuc,
    nut_dung_id,
  })
export const dongSuCo = (id: number, cach_xu_ly: string) =>
  guiJson<SuCo>(`/api/su-co/${id}/dong`, 'POST', { cach_xu_ly })
// Cờ trên bảng chuyến trong ngày (UC-32)
// Phút trễ dễ đọc: "25′", "3 giờ 21′"
export const phutDoc = (n: number) => (n >= 60 ? `${Math.floor(n / 60)} giờ ${n % 60}′` : `${n}′`)
export const TEN_CO: Record<string, string> = {
  TRE: 'Trễ',
  SU_CO: 'Sự cố',
  THAT_BAI: 'Đơn thất bại',
  CHUA_QUYET_TOAN: 'Chưa quyết toán',
  CHONG_LICH: 'Chồng lịch',
  DUT_CHUOI: 'Đứt chuỗi',
}

// Story D3 PR B: thêm đơn khi xe đang ở kho (BR-79…82), "Không thêm" (BR-80), gỡ đơn thêm (BR-99)
export type GoiYDon = {
  don_id: number
  ma_don: string
  kho_lay: string
  kho_nhan: string
  kg: string
  m3: string
  han_giao: string
  cuoc_them: number
  them_diem_dung: boolean // kho lấy chưa có trong lộ trình (BR-81)
  tre_them_phut: number // kho cuối lùi thêm
  canh_bao: string[] // đơn có thể trễ hạn (BR-82)
  chi_xem: boolean // BR-80: kho đang đứng còn đơn giao chưa xử lý
}
export type GoiYThem = {
  kho: string | null // null: xe giữa hai kho
  dang_o_kho: boolean
  giao_cho: string[]
  khong_nen_ghe: boolean // xe trống dưới CFG-26
  cho_toi: string | null // tài xế đang chờ Điều phối tới giờ này
  don: GoiYDon[]
  don_them: { don_id: number; ma_don: string; trang_thai: string }[]
}
export const goiYThem = (id: number) => goi<GoiYThem>(`/api/chuyen/${id}/goi-y-them`)
export const themDon = (id: number, don_id: number, ly_do?: string) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/them-don`, 'POST', {
    don_id,
    ...(ly_do ? { ly_do } : {}),
  })
export const goDonThem = (id: number, don_id: number) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/go-don-them`, 'POST', { don_id })
// Story D4 PR B
export const suaGioLai = (id: number, phut: number, ly_do: string) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/gio-lai-that`, 'PUT', { phut, ly_do })
export const ghiTuChoi = (id: number, ly_do: string) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/tu-choi`, 'POST', { ly_do })
export const xacNhanTuChoi = (id: number, tai_xe_id: number) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/tu-choi/xac-nhan`, 'POST', { tai_xe_id })
export const bacTuChoi = (id: number) =>
  goi<ChuyenChiTiet>(`/api/chuyen/${id}/tu-choi/bac`, { method: 'POST' })

// Story D5: phụ xe của chuyến
export type PhuXeKhaDung = {
  id: number
  ma: string
  ho_ten: string
  sdt: string
  vi_tri: string // BR-75
  kha_dung: boolean
  ly_do: LyDo[]
  goi_y: boolean // BR-105: người cũ vừa xong ở đúng kho đầu
}
export const phuXeKhaDung = (id: number) => goi<PhuXeKhaDung[]>(`/api/chuyen/${id}/phu-xe-kha-dung`)
export const ganPhuXe = (id: number, phu_xe_id: number | null) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/phu-xe`, 'PUT', { phu_xe_id })
export const phuXeRoi = (id: number, nut_id: number, ly_do: string) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/phu-xe/roi`, 'POST', { nut_id, ly_do })
export const sanSangHo = (tai_xe_id: number) =>
  goi<void>(`/api/chuyen/tai-xe/${tai_xe_id}/san-sang`, { method: 'POST' })
export type XeCho = {
  xe_id: number
  bien_so: string
  kho: string
  cho_tu: string | null
  phut_cho: number | null
  don_cho_tai_kho: number
  kho_gan: { tuyen: string; kho: string; don_cho: number; chi_phi_chay_rong: number }[]
}
export const xeCho = () => goi<XeCho[]>('/api/chuyen/xe-cho')

export const khongThem = (id: number) =>
  guiJson<ChuyenChiTiet>(`/api/chuyen/${id}/khong-them`, 'POST', {})

// D7 BR-100: tài xế không quét được, Điều phối / Quản lý xác nhận hộ lấy / giao (lý do, ảnh bắt buộc; không GPS)
export function xacNhanHo(
  id: number,
  vao: {
    ma_don: string
    loai: 'LAY' | 'GIAO'
    ly_do: string
    anh: Blob[]
    ten_nguoi_nhan?: string
  },
) {
  const form = new FormData()
  form.append('ma_don', vao.ma_don)
  form.append('loai', vao.loai)
  form.append('ly_do', vao.ly_do)
  if (vao.ten_nguoi_nhan) form.append('ten_nguoi_nhan', vao.ten_nguoi_nhan)
  vao.anh.forEach((a, i) => form.append('anh', a, `xac-nhan-${i + 1}.jpg`))
  return goi<unknown>(`/api/chuyen/${id}/xac-nhan-ho`, { method: 'POST', body: form })
}
