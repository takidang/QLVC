import type { DiemDung } from './api/toi'

// Story D3 (BR-98): kho xe đang đứng (đã tới, chưa rời) và kho kế tiếp phải tới (chưa tới, theo thứ tự lộ trình)
export function khoHienTai(ds: DiemDung[]): { dang: DiemDung | null; ke: DiemDung | null } {
  const dang = ds.find((p) => p.toi_luc && !p.roi_luc) ?? null
  return { dang, ke: dang ? null : (ds.find((p) => !p.toi_luc) ?? null) }
}

// Review #131 (BR-73): giờ ở dòng đầu kho của lịch trình theo điểm dừng, khớp "Dự kiến tới" ở khối Kho. Đã tới / rời thì
// lấy giờ thật; chưa thì giờ kế hoạch lùi theo độ trễ (gio_toi_moi − gio_du_kien). Chuyến chưa có điểm dừng giữ giờ kế hoạch
export function gioKho(
  ds: DiemDung[],
  nut: string,
  eta: string,
  roi: string | null,
): { toi: string; roi: string | null } {
  const p = ds.find((x) => x.nut === nut)
  if (!p) return { toi: eta, roi }
  const lui = Date.parse(p.gio_toi_moi) - Date.parse(p.gio_du_kien)
  const roiMoi = roi && new Date(Date.parse(roi) + lui).toISOString()
  return { toi: p.toi_luc ?? p.gio_toi_moi, roi: p.roi_luc ?? roiMoi }
}
