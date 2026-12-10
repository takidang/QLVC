import { useEffect, useState, type FormEvent } from 'react'
import { theoKho } from '../../lichTrinhTheoKho'
import { gioKho, khoHienTai } from '../../khoDangDung'
import { Link, useParams } from 'react-router-dom'
import { LoiApi } from '../../api/goi'
import ChonTep from '../../ChonTep'
import { Nhan } from '../../nhan'
import {
  TEN_TRANG_THAI,
  chuyenCuaToiChiTiet,
  ghiKm,
  khoangGio,
  layGps,
  roiKho,
  toiKho,
  tuChoi,
  ngayGio,
  thongBaoQuet,
  type ChuyenCuaToiChiTiet as ChiTiet,
  type KetQuaQuet,
} from '../../api/toi'
import { ConDauDaGiaoPixel, DangTaiPixel, DongHoKmPixel } from '../../HieuUngPixel'
import { dangHieuUngPixel, giamChuyenDong, phongCachDaLuu } from '../../nen'
import { nenAnh } from '../../nenAnh'
import { ChiPhi } from './ChiPhi'
import { SuCoChuyen } from './SuCo'
import { GiaoHang } from './GiaoHang'
import { KhongLay, QuetLay } from './QuetLay'
import { NutChep } from '../../NutChep'
import { useXacNhan } from '../../xacNhanKho'

const gio = (iso: string) =>
  new Date(iso).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })
// Nhãn theo việc của điểm: điểm Lấy của đơn đã giao vẫn là "Đã lấy", không phải "Đã giao"
const NHAN_DIEM: Record<'LAY' | 'GIAO', Record<string, string>> = {
  LAY: { DA_GHEP: 'Chờ lấy', DA_LAY: 'Đã lấy', DA_GIAO: 'Đã lấy', TRA_HANG: 'Đã lấy' },
  GIAO: { DA_GHEP: 'Chưa lấy hàng', DA_LAY: 'Chờ giao', DA_GIAO: 'Đã giao', TRA_HANG: 'Trả hàng' },
}
// Đơn thất bại: điểm Lấy là "Đã lấy" nếu chuyến này đã quét lấy (thất bại khi giao), không thì "Thất bại"
const nhanDiem = (viec: 'LAY' | 'GIAO', tt: string, daLay: boolean) =>
  NHAN_DIEM[viec][tt] ??
  (tt === 'THAT_BAI' ? (viec === 'LAY' && daLay ? 'Đã lấy' : 'Thất bại') : tt)
// Nhãn tính là điểm đã xong (chấm đặc trên dòng thời gian)
const XONG = ['Đã lấy', 'Đã giao', 'Trả hàng']

// UC-17: lịch trình cho tài xế – từng điểm dừng, đơn, địa chỉ, gọi điện. Không có cước (quyết định số 3)
// UC-18: chuyến chờ chạy có ô Bắt đầu, chuyến đang chạy có ô Kết thúc (km + ảnh đồng hồ)
// UC-19: chuyến đang chạy có khối Lấy hàng (quét QR / gõ mã); điểm lấy chưa lấy có nút Không lấy được
// UC-20: điểm giao của đơn đã lấy có Giao hàng (quét xác nhận, ảnh, tên, chữ ký) và Giao không được
export default function ChuyenCuaToiChiTiet() {
  const { id } = useParams()
  const [c, setC] = useState<ChiTiet | null>(null)
  const [loi, setLoi] = useState('')
  const [quet, setQuet] = useState<KetQuaQuet | null>(null)
  // Hiệu ứng Pixel: cờ hiện con dấu "ĐÃ GIAO" sau khi giao thành công (tự tắt sau ~1,4 s)
  const [dauGiao, setDauGiao] = useState(0)
  // Hiệu ứng Pixel: đồng hồ km xác nhận cuộn số sau khi ghi km thành công (tự tắt sau ~1,4 s)
  const [kmVuaGhi, setKmVuaGhi] = useState<{ lan: number; km: number } | null>(null)
  const tb = quet && c ? thongBaoQuet(quet, c) : null

  // Quét xong: giữ câu báo, tải lại lịch trình để trạng thái điểm đổi ngay
  const xongQuet = (kq: KetQuaQuet) => {
    setQuet(kq)
    // Hiệu ứng Pixel: kích hoạt con dấu "ĐÃ GIAO" khi máy chủ vừa ghi nhận giao thành công
    if (kq.loai === 'GIAO' && !kq.lap_lai && dangHieuUngPixel()) setDauGiao((n) => n + 1)
    chuyenCuaToiChiTiet(Number(id))
      .then(setC)
      .catch(() => setLoi('Đã ghi nhận nhưng không tải lại được lịch trình, kéo xuống để tải lại'))
  }

  useEffect(() => {
    if (dauGiao === 0) return
    const t = window.setTimeout(() => setDauGiao(0), 1400)
    return () => window.clearTimeout(t)
  }, [dauGiao])

  useEffect(() => {
    if (!kmVuaGhi) return
    const t = window.setTimeout(() => setKmVuaGhi(null), 1400)
    return () => window.clearTimeout(t)
  }, [kmVuaGhi])

  useEffect(() => {
    chuyenCuaToiChiTiet(Number(id))
      .then(setC)
      .catch((e) => setLoi(e instanceof LoiApi ? e.message : 'Không tải được chuyến'))
  }, [id])

  // Trạng thái từng điểm cho dòng thời gian: xong / thất bại / đang tới (điểm đầu chưa xong khi đang chạy)
  const nhan = (p: ChiTiet['lich_trinh'][number]) => nhanDiem(p.viec, p.trang_thai_don, p.da_lay)
  const xongDiem = (p: ChiTiet['lich_trinh'][number]) => XONG.includes(nhan(p))
  const keTiep =
    c?.trang_thai === 'DANG_CHAY'
      ? c.lich_trinh.find((p) => !xongDiem(p) && nhan(p) !== 'Thất bại')
      : undefined
  const soXong = c ? c.lich_trinh.filter(xongDiem).length : 0
  // Điểm chưa xong (chưa lấy / chưa giao, không tính điểm đã thất bại)
  const conDiem = c ? c.lich_trinh.filter((p) => !xongDiem(p) && nhan(p) !== 'Thất bại').length : 0
  // Còn điểm lấy chưa quét thì mới cần khối Lấy hàng (quét lấy); lấy hết rồi thì giao ở từng điểm
  const conLay = !!c?.lich_trinh.some((p) => p.viec === 'LAY' && p.trang_thai_don === 'DA_GHEP')
  const idDiem = (p: ChiTiet['lich_trinh'][number]) => `diem-${p.viec}-${p.don_id}`
  // D3 (BR-38): chỉ giao / báo không được ở kho xe đang đứng; chuyến chưa có điểm dừng thì như cũ
  const khoDang = c ? khoHienTai(c.diem_dung).dang : null
  const oKho = (nut: string) => !c?.diem_dung.length || khoDang?.nut === nut
  // Cuộn tới một khối rồi nháy viền một lần (.vua-toi) để mắt bắt đúng thẻ; giảm chuyển động thì nhảy thẳng, không nháy
  const toi = (id: string) => {
    const el = document.getElementById(id)
    if (!el) return
    const giam = giamChuyenDong()
    el.scrollIntoView({ behavior: giam ? 'auto' : 'smooth', block: 'start' })
    if (giam) return
    el.classList.remove('vua-toi')
    void el.offsetWidth // bấm lại lần nữa vẫn nháy: gỡ class, ép vẽ lại rồi gắn lại
    el.classList.add('vua-toi')
    el.addEventListener('animationend', () => el.classList.remove('vua-toi'), { once: true })
  }

  return (
    <section className="noi-dung dien-thoai">
      <Link to=".." relative="path" className="ct-ve">
        <span className="mui-ten-thuong">← </span>Chuyến của tôi
      </Link>
      {loi && (
        <p role="alert" className="loi">
          {loi}
        </p>
      )}
      {!c &&
        !loi &&
        (phongCachDaLuu() === 'pixel' ? (
          /* Hiệu ứng Pixel: màn tải kiểu Pixel thay chữ Đang tải… */
          <DangTaiPixel kieu="trang" />
        ) : (
          <p className="ghi-chu">Đang tải…</p>
        ))}
      {c && (
        <>
          {/* Khối chính: đậm khi đang chạy (điểm kế tiếp + tiến độ), nhạt khi chờ chạy / đã xong */}
          <section className={c.trang_thai === 'DANG_CHAY' ? 'the-chinh' : 'the-chinh nhat'}>
            <div className="dong">
              <span className="ma">{c.ma_chuyen}</span>
              <Nhan loai={c.trang_thai}>{TEN_TRANG_THAI[c.trang_thai] ?? c.trang_thai}</Nhan>
            </div>
            <div>
              <h1>{c.ten_tuyen}</h1>
              <div className="mo-chu">
                <span className="bien">{c.bien_so}</span>
                {khoangGio(c.khoi_hanh_du_kien, c.ket_thuc_du_kien)}
              </div>
              <div className="mo-chu">
                {c.so_don} đơn
                {c.luong_tai_xe_chot !== null &&
                  ` · Lương chuyến ${c.luong_tai_xe_chot.toLocaleString('vi-VN')} đ`}
              </div>
              {c.ten_phu_xe && (
                <div className="mo-chu">
                  Phụ xe {c.ten_phu_xe} · <a href={`tel:${c.sdt_phu_xe}`}>{c.sdt_phu_xe}</a>
                </div>
              )}
            </div>
            {c.lich_trinh.length > 0 && (
              <div>
                <div className="doan" aria-hidden="true">
                  {c.lich_trinh.map((p) => (
                    <i
                      key={`${p.viec}-${p.don_id}`}
                      className={
                        xongDiem(p)
                          ? 'x'
                          : nhan(p) === 'Thất bại'
                            ? 'f'
                            : p === keTiep
                              ? 'c'
                              : undefined
                      }
                    />
                  ))}
                </div>
                <div className="mo-chu">
                  Xong {soXong} / {c.lich_trinh.length} việc
                </div>
              </div>
            )}
            {keTiep && (
              <div className="ke">
                <div className="luc">
                  <span>Việc kế tiếp · {keTiep.viec === 'LAY' ? 'Nhận hàng' : 'Giao hàng'}</span>
                  <span>tới kho {gio(gioKho(c.diem_dung, keTiep.nut, keTiep.eta, null).toi)}</span>
                </div>
                <strong>Kho {keTiep.nut}</strong>
                <p>
                  {keTiep.so_kien} kiện · <span className="khong-ngat">{keTiep.ma_don}</span>
                </p>
                <div className="ke-nut">
                  <button type="button" className="nut-to" onClick={() => toi(idDiem(keTiep))}>
                    {keTiep.viec === 'LAY' ? 'Tới kho, nhận hàng' : 'Tới kho, giao hàng'}
                  </button>
                  <a className="nut-vien" href={`tel:${keTiep.sdt}`}>
                    Gọi {keTiep.nguoi_lien_he ?? keTiep.sdt}
                  </a>
                  <button type="button" className="nut-vien" onClick={() => toi('khoi-su-co')}>
                    Gặp sự cố trên đường
                  </button>
                </div>
              </div>
            )}
          </section>

          {/* Hiệu ứng Pixel: con dấu "ĐÃ GIAO" đóng xuống sau khi giao thành công */}
          {dauGiao > 0 && dangHieuUngPixel() && <ConDauDaGiaoPixel key={dauGiao} />}
          {/* Hiệu ứng Pixel: đồng hồ km cuộn số xác nhận sau khi ghi km thành công */}
          {kmVuaGhi && dangHieuUngPixel() && (
            <DongHoKmPixel key={kmVuaGhi.lan} giaTri={kmVuaGhi.km} vuaGhi />
          )}
          {tb && (
            <div role="status">
              <p className="thanh-cong">{tb.xong}</p>
              {tb.canhBao.map((x) => (
                <p key={x} className="canh-bao">
                  {x}
                </p>
              ))}
            </div>
          )}
          {c.trang_thai === 'DANG_CHAY' && c.diem_dung.length > 0 && (
            <KhoiKho c={c} onXong={setC} />
          )}
          {/* D3 (BR-38): chỉ quét được khi xe đang đứng ở kho */}
          {c.trang_thai === 'DANG_CHAY' && conLay && khoHienTai(c.diem_dung).dang && (
            <QuetLay onXong={xongQuet} />
          )}

          {/* Story D4 PR B (BR-87): từ chối chuyến chưa chạy, có lý do, chờ Điều phối xác nhận */}
          {c.trang_thai === 'DA_CHOT' && <TuChoiChuyen c={c} onXong={setC} />}
          {c.trang_thai === 'DA_CHOT' && (
            <FormKm
              key={c.trang_thai}
              c={c}
              onXong={setC}
              onGhiKm={(soKm) => setKmVuaGhi((cu) => ({ lan: (cu?.lan ?? 0) + 1, km: soKm }))}
            />
          )}

          <h2>Lịch trình</h2>
          {c.lich_trinh.length === 0 && <p className="trong">Chuyến chạy rỗng – không có đơn</p>}
          <ol className="lt lt-dt">
            {/* Story D2: mỗi kho một điểm dừng (dòng đầu kho), dưới là từng việc nhận / giao */}
            {theoKho(c.lich_trinh).flatMap((k) => {
              // Review #131: giờ theo điểm dừng (giờ thật / lùi theo trễ), khớp khối Kho
              const g = gioKho(c.diem_dung, k.nut, k.viec[0].eta, k.viec[0].roi)
              return [
                <li key={`kho-${k.viec[0].thu_tu}`} className="kho-dau">
                  <i aria-hidden="true" />
                  <div>
                    <strong>
                      {gio(g.toi)} · Kho {k.nut}
                    </strong>
                    {g.roi && (
                      <small>
                        dừng {k.viec[0].phut_dung}′ · rời {gio(g.roi)} · {k.viec.length} việc
                      </small>
                    )}
                  </div>
                </li>,
                ...k.viec.map((p) => (
                  <li
                    key={`${p.viec}-${p.don_id}`}
                    id={idDiem(p)}
                    className={
                      xongDiem(p)
                        ? 'xong'
                        : nhan(p) === 'Thất bại'
                          ? 'hong'
                          : p === keTiep
                            ? 'toi'
                            : undefined
                    }
                  >
                    <i aria-hidden="true" />
                    <div className="the">
                      <div className="the-dau">
                        <strong>{p.viec === 'LAY' ? 'Nhận hàng' : 'Giao hàng'}</strong>
                        <span className="nhan xam">{nhan(p)}</span>
                      </div>
                      <div>
                        <span className="bien-so">{p.ma_don}</span> · {p.ten_khach}
                        {p.mo_ta && ` · ${p.mo_ta}`}
                      </div>
                      <div className="ghi-chu">
                        {Number(p.kg).toLocaleString('vi-VN')} kg ·{' '}
                        {Number(p.m3).toLocaleString('vi-VN')} m³ · {p.so_kien} kiện
                      </div>
                      <div>
                        {p.nguoi_lien_he && `${p.nguoi_lien_he} · `}
                        <a href={`tel:${p.sdt}`}>{p.sdt}</a>
                        <NutChep chu={p.sdt} />
                      </div>
                      {p.viec === 'GIAO' && (p.tra_hang || p.han_giao) && (
                        <div className="ghi-chu">
                          {p.tra_hang
                            ? 'Trả hàng về kho gửi, không hạn'
                            : `Hạn giao ${ngayGio(p.han_giao!)}`}
                        </div>
                      )}
                      {c.trang_thai === 'DANG_CHAY' &&
                        oKho(k.nut) &&
                        p.viec === 'LAY' &&
                        p.trang_thai_don === 'DA_GHEP' && (
                          <KhongLay maDon={p.ma_don} onXong={xongQuet} />
                        )}
                      {c.trang_thai === 'DANG_CHAY' &&
                        oKho(k.nut) &&
                        p.viec === 'GIAO' &&
                        p.trang_thai_don === 'DA_LAY' && (
                          <div className="giao-nut">
                            <GiaoHang maDon={p.ma_don} onXong={xongQuet} />
                            {/* BR-90: đơn trả giao ở chính kho gửi, không ghi giao không được */}
                            {!p.tra_hang && (
                              <KhongLay maDon={p.ma_don} viec="GIAO" onXong={xongQuet} />
                            )}
                          </div>
                        )}
                    </div>
                  </li>
                )),
              ]
            })}
          </ol>

          {/* Các khối cuối: cách đều, canh cùng mép với thẻ lịch trình (Kiệt góp ý G3) */}
          <div className="dt-cuoi">
            {/* Kết thúc chỉ mở khi mọi điểm đã xong / báo không được (BR-28); còn điểm thì chỉ báo số (G2) */}
            {c.trang_thai === 'DANG_CHAY' &&
              (conDiem > 0 ? (
                <div className="the form-km khoa">
                  <strong>Kết thúc chuyến</strong>
                  <p className="ghi-chu">
                    Còn {conDiem} việc chưa xong. Giao hoặc báo không giao được hết rồi mới kết thúc
                    chuyến.
                  </p>
                </div>
              ) : (
                <FormKm
                  key={c.trang_thai}
                  c={c}
                  onXong={setC}
                  onGhiKm={(soKm) => setKmVuaGhi((cu) => ({ lan: (cu?.lan ?? 0) + 1, km: soKm }))}
                />
              ))}

            {['DANG_CHAY', 'HOAN_THANH', 'DA_QUYET_TOAN'].includes(c.trang_thai) && (
              <ChiPhi chuyenId={c.id} ghiDuoc={c.trang_thai !== 'DA_QUYET_TOAN'} />
            )}
            {['DANG_CHAY', 'HOAN_THANH', 'DA_QUYET_TOAN'].includes(c.trang_thai) && (
              <div id="khoi-su-co" className="neo">
                <SuCoChuyen chuyenId={c.id} baoDuoc={c.trang_thai === 'DANG_CHAY'} />
              </div>
            )}
          </div>
        </>
      )}
    </section>
  )
}

const so = (x: string) => Number(x).toLocaleString('vi-VN')

// Story D3: tới / rời kho (BR-98, giờ máy chủ, GPS nếu có), trễ (BR-73), tải hiện tại ba số (BR-97)
function TuChoiChuyen({ c, onXong }: { c: ChiTiet; onXong: (c: ChiTiet) => void }) {
  const [lyDo, setLyDo] = useState<string | null>(null) // null: chưa mở ô lý do
  const [loi, setLoi] = useState('')
  const [dangGui, setDangGui] = useState(false)
  if (c.tu_choi_cho)
    return <p className="ghi-chu">Bạn đã báo từ chối chuyến này, đang chờ Điều phối xác nhận.</p>
  if (lyDo === null)
    return (
      <p>
        <button className="phu" onClick={() => setLyDo('')}>
          Từ chối chuyến
        </button>
      </p>
    )

  async function gui(e: FormEvent) {
    e.preventDefault()
    setDangGui(true)
    try {
      await tuChoi(c.id, lyDo!)
      onXong(await chuyenCuaToiChiTiet(c.id))
      setLyDo(null)
    } catch (e) {
      setLoi(e instanceof LoiApi ? e.message : 'Không gửi được, thử lại')
    } finally {
      setDangGui(false)
    }
  }

  return (
    <form className="the" onSubmit={gui}>
      <label>
        Lý do từ chối (ốm, mệt…)
        <input required maxLength={300} value={lyDo} onChange={(e) => setLyDo(e.target.value)} />
      </label>
      {loi && (
        <p role="alert" className="loi">
          {loi}
        </p>
      )}
      <div className="nut">
        <button type="button" className="phu" onClick={() => setLyDo(null)}>
          Thôi
        </button>
        <button disabled={dangGui || !lyDo.trim()}>Gửi từ chối</button>
      </div>
    </form>
  )
}

function KhoiKho({ c, onXong }: { c: ChiTiet; onXong: (c: ChiTiet) => void }) {
  const { dang, ke } = khoHienTai(c.diem_dung)
  const [loi, setLoi] = useState<string[]>([])
  const [dangGui, setDangGui] = useState(false)
  const hoi = useXacNhan()
  const t = c.tai_hien_tai
  // BR-99: kho kế tiếp chỉ còn việc nhận đơn Điều phối thêm thì được bỏ, tới thẳng kho sau
  const sau = ke?.bo_qua_duoc ? c.diem_dung[c.diem_dung.indexOf(ke) + 1] : undefined

  async function boQua() {
    const cau = `Không ghé kho ${ke!.nut}? Đơn nhận ở đó trả về Điều phối xếp chuyến khác.`
    if (await hoi(cau, `Tới ${sau!.nut}`)) bam(sau!.nut_id)
  }

  async function bam(nutId?: number) {
    const gps = layGps() // xin vị trí ngay lúc bấm (Safari iPhone)
    setLoi([])
    setDangGui(true)
    try {
      onXong(
        dang ? await roiKho(c.id, await gps) : await toiKho(c.id, nutId ?? ke!.nut_id, await gps),
      )
    } catch (err) {
      // Review #131: lỗi BR-98 đã liệt kê mã đơn trong câu chính, không lặp mỗi đơn một dòng
      setLoi(err instanceof LoiApi ? [err.message] : dongLoi(err))
    } finally {
      setDangGui(false)
    }
  }

  return (
    <div className="the form-km">
      <strong>
        {dang ? `Đang ở kho ${dang.nut}` : ke ? `Kho kế tiếp: ${ke.nut}` : 'Đã rời kho cuối'}
      </strong>
      {dang && (
        <p className="ghi-chu">
          Tới {gio(dang.toi_luc!)}
          {dang.tre_phut !== null && dang.tre_phut > 0 && ` · trễ ${dang.tre_phut}′`}
          {dang.tre && ' (quá ngưỡng)'}. Giao trước, nhận sau; quét hoặc báo không được hết đơn của
          kho rồi mới rời.
        </p>
      )}
      {ke && <p className="ghi-chu">Dự kiến tới {gio(ke.gio_toi_moi)}</p>}
      {t && (
        <p className="ghi-chu">
          Trên xe {so(t.tren_xe_kg)} kg · {so(t.tren_xe_m3)} m³ · Giữ chỗ {so(t.giu_cho_kg)} kg ·
          Còn nhận {so(t.con_nhan_kg)} kg · {so(t.con_nhan_m3)} m³
        </p>
      )}
      {loi.length > 0 && (
        <ul role="alert" className="loi">
          {loi.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      )}
      {(dang || ke) && (
        <button type="button" disabled={dangGui} onClick={() => bam()}>
          {dangGui ? 'Đang gửi…' : dang ? 'Rời kho' : `Đã tới kho ${ke!.nut}`}
        </button>
      )}
      {sau && (
        <button type="button" className="nut-vien" disabled={dangGui} onClick={boQua}>
          Không ghé {ke!.nut}, tới {sau.nut}
        </button>
      )}
    </div>
  )
}

// Lỗi nghiệp vụ có danh sách (BR-11…15 giấy tờ, BR-28 đơn còn lại): hiện từng dòng kèm mã BR
const dongLoi = (e: unknown): string[] => {
  if (!(e instanceof LoiApi)) return ['Không gửi được, kiểm tra mạng rồi thử lại']
  const ds = (e.chiTiet as { ma?: string; thong_diep?: string }[]).filter((x) => x.thong_diep)
  return ds.length ? [e.message, ...ds.map((x) => `${x.thong_diep} (${x.ma})`)] : [e.message]
}

function FormKm({
  c,
  onXong,
  onGhiKm,
}: {
  c: ChiTiet
  onXong: (c: ChiTiet) => void
  onGhiKm?: (soKm: number) => void
}) {
  const batDau = c.trang_thai === 'DA_CHOT'
  const [km, setKm] = useState('')
  const [anh, setAnh] = useState<File | null>(null)
  const [loi, setLoi] = useState<string[]>([])
  const [dangGui, setDangGui] = useState(false)

  async function gui(e: FormEvent) {
    e.preventDefault()
    if (!anh) return setLoi(['Chụp ảnh đồng hồ km trước khi gửi'])
    setLoi([])
    setDangGui(true)
    try {
      const soKm = Number(km)
      onXong(await ghiKm(c.id, batDau ? 'bat-dau' : 'ket-thuc', soKm, await nenAnh(anh)))
      // Hiệu ứng Pixel: kích hoạt đồng hồ km xác nhận sau khi API ghi km thành công
      if (dangHieuUngPixel()) onGhiKm?.(soKm)
    } catch (err) {
      setLoi(err instanceof Error && !(err instanceof LoiApi) ? [err.message] : dongLoi(err))
    } finally {
      setDangGui(false)
    }
  }

  return (
    <form className="the form-km" onSubmit={gui}>
      <strong>{batDau ? 'Bắt đầu chuyến' : 'Kết thúc chuyến'}</strong>
      <label>
        Km đồng hồ {batDau ? 'lúc xuất phát' : 'lúc về'}
        <input
          type="number"
          inputMode="numeric"
          min={0}
          required
          value={km}
          onChange={(e) => setKm(e.target.value)}
        />
      </label>
      {/* Hiệu ứng Pixel: đồng hồ km cuộn số (odometer) theo giá trị đang nhập */}
      {dangHieuUngPixel() && <DongHoKmPixel giaTri={km} />}
      <ChonTep
        nhan="Ảnh đồng hồ km"
        accept="image/jpeg,image/png"
        capture="environment"
        required
        onChange={(e) => setAnh(e.target.files?.[0] ?? null)}
      />
      {loi.length > 0 && (
        <ul role="alert" className="loi">
          {loi.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      )}
      <button disabled={dangGui}>{dangGui ? 'Đang gửi…' : batDau ? 'Bắt đầu' : 'Kết thúc'}</button>
    </form>
  )
}
