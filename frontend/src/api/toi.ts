import type { Chuyen } from './chuyen'
import { goi, guiJson, query } from './goi'
import type { DanhSach } from './xe'

// Trang tài xế (UC-17). shortcut: kiểu viết tay, thay bằng kiểu sinh từ OpenAPI (kien-truc.md KT-06)
export type NhomChuyen = 'can_lam' | 'da_xong'
export type ChuyenCuaToi = Chuyen & { so_don: number }
export type DiemCuaToi = {
  thu_tu: number
  nut: string
  viec: 'LAY' | 'GIAO'
  eta: string // giờ tới kho (mọi việc cùng kho chung giờ)
  roi: string | null // giờ rời kho dự kiến
  phut_dung: number
  don_id: number
  ma_don: string
  ten_khach: string
  mo_ta: string | null
  kg: string
  m3: string
  so_kien: number
  trang_thai_don: string
  da_lay: boolean // đã quét lấy trong chuyến này
  nguoi_lien_he: string | null
  sdt: string
  han_giao: string | null
  tra_hang: boolean // D6 BR-90: chở đơn trả về kho gửi (không hạn, kho gửi nhận lại)
}
// Story D3: kho có việc của chuyến đang chạy – tới / rời thật (BR-98), giờ tới mới khi trễ (BR-73)
export type DiemDung = {
  nut_id: number
  nut: string
  thu_tu: number
  gio_du_kien: string
  gio_toi_moi: string
  toi_luc: string | null
  roi_luc: string | null
  tre_phut: number | null
  tre: boolean // trễ quá CFG-09
  bo_qua_duoc?: boolean // BR-99: kho chỉ còn việc nhận đơn thêm, tài xế được bỏ
}
// BR-97: trên xe, giữ chỗ, còn nhận được (kg, m³)
export type TaiHienTai = {
  tren_xe_kg: string
  tren_xe_m3: string
  giu_cho_kg: string
  giu_cho_m3: string
  con_nhan_kg: string
  con_nhan_m3: string
  cap_nhat_luc: string | null
}
export type ChuyenCuaToiChiTiet = ChuyenCuaToi & {
  luong_tai_xe_chot: number | null
  lich_trinh: DiemCuaToi[]
  diem_dung: DiemDung[]
  tai_hien_tai: TaiHienTai | null
  tu_choi_cho: boolean // D4 BR-87: đã gửi từ chối, chờ Điều phối
  ten_phu_xe?: string | null // D5: phụ xe đi cùng
  sdt_phu_xe?: string | null
}

export const chuyenCuaToi = (loc: { nhom: NhomChuyen; trang?: number; so_dong?: number }) =>
  goi<DanhSach<ChuyenCuaToi>>(`/api/toi/chuyen?${query(loc)}`)
export const chuyenCuaToiChiTiet = (id: number) => goi<ChuyenCuaToiChiTiet>(`/api/toi/chuyen/${id}`)

// Story D4 PR B (BR-85): chạy tiếp hay nghỉ sau chuyến vừa xong, "Sẵn sàng nhận chuyến"; từ chối chuyến (BR-87)
export type TrangThaiNhan = {
  trang_thai: 'DANG_CHAY' | 'SAN_SANG' | 'NGHI' | 'CHO_TRA_LOI'
  hoi: { chuyen_id: number; ma_chuyen: string; han: string } | null
  nghi_den: string | null
}
export const nhanChuyen = () => goi<TrangThaiNhan>('/api/toi/nhan-chuyen')
export const traLoi = (id: number, chay_tiep: boolean) =>
  guiJson<TrangThaiNhan>(`/api/toi/chuyen/${id}/tiep-tuc`, 'POST', { chay_tiep })
export const sanSang = () => goi<TrangThaiNhan>('/api/toi/san-sang', { method: 'POST' })
export const tuChoi = (id: number, ly_do: string) =>
  guiJson<void>(`/api/toi/chuyen/${id}/tu-choi`, 'POST', { ly_do })

export const TEN_TRANG_THAI: Record<string, string> = {
  DA_CHOT: 'Chờ chạy',
  DANG_CHAY: 'Đang chạy',
  HOAN_THANH: 'Hoàn thành',
  DA_QUYET_TOAN: 'Đã quyết toán',
}
// Khoảng giờ chuyến: cùng ngày "05:30 → 13:30 · 11/11", khác ngày "22:15 10/11 → 03:00 11/11"
const hh = (d: Date) => d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })
export const ngayThang = (d: Date) =>
  `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}`
export const khoangGio = (di: string, den: string) => {
  const a = new Date(di)
  const b = new Date(den)
  return ngayThang(a) === ngayThang(b)
    ? `${hh(a)} → ${hh(b)} · ${ngayThang(a)}`
    : `${hh(a)} ${ngayThang(a)} → ${hh(b)} ${ngayThang(b)}`
}
export const ngayGio = (iso: string) =>
  new Date(iso).toLocaleString('vi-VN', {
    hour: '2-digit',
    minute: '2-digit',
    day: '2-digit',
    month: '2-digit',
  })

// UC-18: bắt đầu / kết thúc chuyến – multipart (km + ảnh đồng hồ đã nén), trả lại chi tiết chuyến
export function ghiKm(id: number, viec: 'bat-dau' | 'ket-thuc', km: number, anh: Blob) {
  const form = new FormData()
  form.append(viec === 'bat-dau' ? 'km_bat_dau' : 'km_ket_thuc', String(km))
  form.append('anh_dong_ho', anh, 'dong-ho.jpg')
  return goi<ChuyenCuaToiChiTiet>(`/api/toi/chuyen/${id}/${viec}`, { method: 'POST', body: form })
}

// Story D3 (BR-98): "Đã tới kho" ở kho kế tiếp / "Rời kho"; giờ do máy chủ ghi, chỉ gửi kho và tọa độ
const toaDo = (gps: Gps | null) => (gps ? { lat: gps.lat.toFixed(6), lng: gps.lng.toFixed(6) } : {})
export const toiKho = (id: number, nut_id: number, gps: Gps | null) =>
  guiJson<ChuyenCuaToiChiTiet>(`/api/toi/chuyen/${id}/toi-kho`, 'POST', { nut_id, ...toaDo(gps) })
export const roiKho = (id: number, gps: Gps | null) =>
  guiJson<ChuyenCuaToiChiTiet>(`/api/toi/chuyen/${id}/roi-kho`, 'POST', toaDo(gps))

// UC-19: quét mã lấy / báo không lấy được – multipart; giờ quét do máy chủ ghi, chỉ gửi mã, tọa độ, ảnh
export type LoaiQuet = 'LAY' | 'KHONG_LAY' | 'GIAO' | 'GIAO_THAT_BAI'
// `loai` không do máy chủ trả: gắn thêm ở đây để câu báo phân biệt lấy / giao
export type KetQuaQuet = {
  ma_don: string
  trang_thai: string
  canh_bao: string[]
  lap_lai: boolean
  loai: LoaiQuet
}
export type ApDungLyDo = 'LAY' | 'GIAO' | 'LAY_KHO' // LAY_KHO: kho chưa ghi đã nhận hàng (BR-112)
export type LyDo = { id: number; ten: string; ap_dung: ApDungLyDo; phia: 'KHACH' | 'SU_CO_XE' }
export type Gps = { lat: number; lng: number; do_chinh_xac_m: number }

export const lyDo = (ap_dung: ApDungLyDo) => goi<LyDo[]>(`/api/danh-muc/ly-do?ap_dung=${ap_dung}`)

export function quetMa(vao: {
  ma_don: string
  loai: LoaiQuet
  gps: Gps | null
  anh?: Blob[]
  ly_do_id?: number
  chu_ky?: Blob // UC-20: ảnh PNG người nhận ký (BR-41)
  ten_nguoi_nhan?: string
  so_kien?: number // D3 (BR-39): số kiện đếm được khi quét lấy
  tinh_trang_hang?: string // D6 (BR-88): giao không được, dỡ tại kho, người của kho ký giữ (chữ ký ở chu_ky)
  ten_nguoi_ky_giu?: string
}) {
  const form = new FormData()
  form.append('ma_don', vao.ma_don)
  form.append('loai', vao.loai)
  if (vao.gps) {
    form.append('lat', vao.gps.lat.toFixed(6))
    form.append('lng', vao.gps.lng.toFixed(6))
    form.append('do_chinh_xac_m', vao.gps.do_chinh_xac_m.toFixed(1))
  }
  vao.anh?.forEach((a, i) => form.append('anh', a, `anh-${i + 1}.jpg`))
  if (vao.ly_do_id !== undefined) form.append('ly_do_id', String(vao.ly_do_id))
  if (vao.chu_ky) form.append('chu_ky', vao.chu_ky, 'chu-ky.png')
  if (vao.ten_nguoi_nhan !== undefined) form.append('ten_nguoi_nhan', vao.ten_nguoi_nhan)
  if (vao.so_kien !== undefined) form.append('so_kien', String(vao.so_kien))
  if (vao.tinh_trang_hang !== undefined) form.append('tinh_trang_hang', vao.tinh_trang_hang)
  if (vao.ten_nguoi_ky_giu !== undefined) form.append('ten_nguoi_ky_giu', vao.ten_nguoi_ky_giu)
  return goi<Omit<KetQuaQuet, 'loai'>>('/api/toi/quet', { method: 'POST', body: form }).then(
    (kq): KetQuaQuet => ({ ...kq, loai: vao.loai }),
  )
}

// BR-43: xin vị trí lúc quét; từ chối hoặc quá 8 giây thì gửi không tọa độ (máy chủ gắn cờ thiếu GPS)
export const layGps = () =>
  new Promise<Gps | null>((xong) => {
    if (!navigator.geolocation) return xong(null)
    navigator.geolocation.getCurrentPosition(
      ({ coords: c }) => xong({ lat: c.latitude, lng: c.longitude, do_chinh_xac_m: c.accuracy }),
      () => xong(null),
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 30000 },
    )
  })

const TEN_KET_QUA: Record<string, string> = {
  DA_LAY: 'đã lấy',
  DA_GIAO: 'đã giao',
  THAT_BAI: 'đã báo thất bại',
}

const VIEC_XONG: Record<LoaiQuet, string> = {
  LAY: 'Đã lấy',
  KHONG_LAY: 'Đã báo không lấy được',
  GIAO: 'Đã giao',
  GIAO_THAT_BAI: 'Đã báo giao không được',
}
const CANH_BAO: Record<string, string> = {
  THIEU_GPS: 'Không lấy được vị trí GPS: lượt quét vẫn ghi nhận, gắn cờ thiếu GPS (BR-43)',
  GIAO_TRE: 'Giao sau hạn giao: đơn được đánh dấu giao trễ, cước giữ nguyên (BR-72)',
}

// Câu báo sau khi quét (UC-19, 20): "Đã lấy / Đã giao: mã đơn, số kiện" – số kiện lấy từ lịch trình UC-17
export function thongBaoQuet(kq: KetQuaQuet, c: ChuyenCuaToiChiTiet) {
  const kien = c.lich_trinh.find((p) => p.ma_don === kq.ma_don)?.so_kien
  const coKien = kq.loai === 'LAY' || kq.loai === 'GIAO'
  const xong = kq.lap_lai
    ? `Đơn ${kq.ma_don} ${TEN_KET_QUA[kq.trang_thai] ?? kq.trang_thai} từ trước, không ghi thêm (BR-45)`
    : `${VIEC_XONG[kq.loai]} ${kq.ma_don}${coKien && kien ? ` (${kien} kiện)` : ''}`
  return { xong, canhBao: kq.canh_bao.map((m) => CANH_BAO[m] ?? m) }
}
