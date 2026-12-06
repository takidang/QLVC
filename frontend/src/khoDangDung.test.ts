import { describe, expect, it } from 'vitest'
import type { DiemDung } from './api/toi'
import { khoHienTai } from './khoDangDung'

const diem = (nut: string, toi: string | null, roi: string | null): DiemDung => ({
  nut_id: nut.length,
  nut,
  thu_tu: 1,
  gio_du_kien: '2030-10-22T06:00:00+07:00',
  gio_toi_moi: '2030-10-22T06:00:00+07:00',
  toi_luc: toi,
  roi_luc: roi,
  tre_phut: null,
  tre: false,
})

describe('khoHienTai (D3, BR-98)', () => {
  it('chưa tới kho nào: kho kế tiếp là kho đầu', () => {
    const ds = [diem('TP.HCM', null, null), diem('Long An', null, null)]
    expect(khoHienTai(ds)).toEqual({ dang: null, ke: ds[0] })
  })
  it('đang đứng ở kho: chưa có kho kế tiếp (phải rời trước)', () => {
    const ds = [diem('TP.HCM', 'x', 'y'), diem('Long An', 'x', null), diem('Cần Thơ', null, null)]
    expect(khoHienTai(ds)).toEqual({ dang: ds[1], ke: null })
  })
  it('đã rời kho trước: kho kế tiếp là kho chưa tới đầu tiên', () => {
    const ds = [diem('TP.HCM', 'x', 'y'), diem('Long An', null, null)]
    expect(khoHienTai(ds)).toEqual({ dang: null, ke: ds[1] })
  })
  it('rời hết: không còn kho nào', () => {
    expect(khoHienTai([diem('TP.HCM', 'x', 'y')])).toEqual({ dang: null, ke: null })
  })
})
