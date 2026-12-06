import type { DiemDung } from './api/toi'

// Story D3 (BR-98): kho xe đang đứng (đã tới, chưa rời) và kho kế tiếp phải tới (chưa tới, theo thứ tự lộ trình)
export function khoHienTai(ds: DiemDung[]): { dang: DiemDung | null; ke: DiemDung | null } {
  const dang = ds.find((p) => p.toi_luc && !p.roi_luc) ?? null
  return { dang, ke: dang ? null : (ds.find((p) => !p.toi_luc) ?? null) }
}
