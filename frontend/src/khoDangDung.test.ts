import { describe, expect, it } from 'vitest'
import type { DiemDung } from './api/toi'
import { gioKho, khoHienTai } from './khoDangDung'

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

describe('gioKho (review #131, BR-73)', () => {
  const eta = '2030-10-22T08:45:00+07:00'
  const roi = '2030-10-22T09:05:00+07:00'
  const tg = (toi: string | null, roiLuc: string | null): DiemDung => ({
    ...diem('Tiền Giang', toi, roiLuc),
    gio_du_kien: eta,
    gio_toi_moi: '2030-10-22T09:01:00+07:00', // kho trước trễ 16′
  })
  it('chưa tới: giờ tới mới, giờ rời lùi theo cùng độ trễ', () => {
    expect(gioKho([tg(null, null)], 'Tiền Giang', eta, roi)).toEqual({
      toi: '2030-10-22T09:01:00+07:00',
      roi: new Date('2030-10-22T09:21:00+07:00').toISOString(),
    })
  })
  it('đã tới và rời: giờ thật', () => {
    const t = '2030-10-22T09:03:00+07:00'
    const r = '2030-10-22T09:30:00+07:00'
    expect(gioKho([tg(t, r)], 'Tiền Giang', eta, roi)).toEqual({ toi: t, roi: r })
  })
  it('chuyến chưa có điểm dừng: giờ kế hoạch', () => {
    expect(gioKho([], 'Tiền Giang', eta, roi)).toEqual({ toi: eta, roi })
  })
})
