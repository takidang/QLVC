import { useEffect, useRef, useState, type FormEvent, type InputHTMLAttributes } from 'react'
import { Link } from 'react-router-dom'
import {
  danhSachDon,
  donCanXuLy,
  ghepLaiDon,
  ghiKhoNhanHang,
  huyDon,
  khoNhanLai,
  khoVanTuChoi,
  suaDon,
  taoDon,
  tinhCuoc,
  traHangDon,
  TEN_TRANG_THAI_DON,
  type BaoGia,
  type Don,
  type DonThatBai,
} from '../../api/don'
import { kemMaBr, LoiApi, loiTheoTruong } from '../../api/goi'
import { danhSachKhachHang, type KhachHang } from '../../api/khachHang'
import { danhSachNut, type Nut } from '../../api/tuyen'
import { Nhan } from '../../nhan'
import { DangTaiPixel, HopCartonGapNapPixel, KimCanPixel } from '../../HieuUngPixel'
import { dangHieuUngPixel, phongCachDaLuu } from '../../nen'
import { NoteCanhBao } from '../../NoteCanhBao'
import { NoteLoi } from '../../NoteLoi'
import { DauDanhMuc, LocTrangThai, OTim } from '../danh-muc'
import { ThongBao } from '../../thongBao'
import { useXacNhan } from '../../xacNhanKho'
import { nenAnh } from '../../nenAnh'
import ChonTep from '../../ChonTep'
import { KyTen } from '../tai-xe/GiaoHang'

const SO_DONG = 20
const dong = (n: number) => n.toLocaleString('vi-VN')
const lucVN = (iso: string) =>
  new Date(iso).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' })
// Ô datetime-local không có múi giờ; nhà xe ở Việt Nam nên gắn +07:00 (API bắt buộc có múi giờ)
const coMuiGio = (v: string) => (v ? `${v}:00+07:00` : null)
// Ngược lại: giờ ISO → giá trị ô datetime-local theo giờ Việt Nam
const oGio = (iso: string | null) =>
  iso
    ? new Date(iso)
        .toLocaleString('sv-SE', { timeZone: 'Asia/Ho_Chi_Minh' })
        .slice(0, 16)
        .replace(' ', 'T')
    : ''
// UC-10: sửa / hủy khi hàng chưa lấy (BR-33, 34)
const SUA_DUOC = ['CHO_GHEP', 'DA_GHEP']
// Nhãn đơn dùng lại hình của nhãn chuyến (nhan.tsx): mỗi trạng thái một hình, không chỉ dựa vào màu
const NHAN_DON: Record<string, string> = {
  CHO_GHEP: 'LAP',
  DA_GHEP: 'DA_CHOT',
  DA_LAY: 'DANG_CHAY',
  DA_GIAO: 'HOAN_THANH',
  THAT_BAI: 'THAT_BAI',
  TRA_HANG: 'HUY',
  HUY: 'HUY',
}
const LOC_DON: [string, string][] = [['', 'Tất cả'], ...Object.entries(TEN_TRANG_THAI_DON)]
// Chưa giao mà đã qua hạn giao: tô cam như giờ đến trễ ở màn Chuyến
const quaHan = (d: Don) =>
  !d.chieu_tra &&
  ['CHO_GHEP', 'DA_GHEP', 'DA_LAY'].includes(d.trang_thai) &&
  new Date(d.han_giao).getTime() < Date.now()

export default function DonDanhSach() {
  const [tim, setTim] = useState('')
  const [trangThai, setTrangThai] = useState('')
  const [trang, setTrang] = useState(1)
  const [ds, setDs] = useState<{ du_lieu: Don[]; tong: number } | null>(null) // null = đang tải
  const [loiTai, setLoiTai] = useState('')
  const [moForm, setMoForm] = useState(false)
  const [vuaTao, setVuaTao] = useState<Don | null>(null)
  const [dangSua, setDangSua] = useState<Don | null>(null)
  const [dangHuy, setDangHuy] = useState<Don | null>(null)
  const [thongBao, setThongBao] = useState('')
  const [lanTai, setLanTai] = useState(0)
  // Hiệu ứng Pixel: cờ hiện hộp carton gấp nắp sau khi tạo đơn thành công (tự tắt ≤ 1,4 s)
  const [hopDong, setHopDong] = useState(0)

  useEffect(() => {
    if (hopDong === 0) return
    const t = window.setTimeout(() => setHopDong(0), 1400)
    return () => window.clearTimeout(t)
  }, [hopDong])

  useEffect(() => {
    let bo = false // yêu cầu cũ về muộn thì bỏ
    danhSachDon({ tim, trang_thai: trangThai, trang, so_dong: SO_DONG })
      .then((r) => {
        if (bo) return
        setDs(r)
        setLoiTai('')
      })
      .catch((e) => {
        if (!bo) setLoiTai(e instanceof LoiApi ? e.message : 'Không tải được danh sách đơn')
      })
    return () => {
      bo = true
    }
  }, [tim, trangThai, trang, lanTai])

  const duLieu = ds?.du_lieu ?? []
  const soTrang = Math.max(1, Math.ceil((ds?.tong ?? 0) / SO_DONG))
  return (
    <section className="noi-dung">
      <DauDanhMuc
        tieuDe="Đơn hàng"
        phu={`${ds ? `${ds.tong} đơn${trangThai ? ` ${(TEN_TRANG_THAI_DON[trangThai] ?? '').toLowerCase()}` : ''}` : '–'} · bấm mã đơn để in phiếu QR`}
        nut="Tạo đơn"
        onNut={() => setMoForm(true)}
      />
      <ThongBao
        chu={
          vuaTao ? `Đã tạo đơn ${vuaTao.ma_don}, cước ${dong(vuaTao.cuoc_tinh)} đ (đã chốt)` : ''
        }
      />
      <ThongBao chu={thongBao} />
      {/* Hiệu ứng Pixel: hộp carton gấp nắp đóng gói sau khi tạo đơn thành công */}
      {hopDong > 0 && dangHieuUngPixel() && <HopCartonGapNapPixel key={hopDong} />}
      <DonThatBaiCanXuLy
        lanTai={lanTai}
        san={ds !== null || !!loiTai}
        onHuy={setDangHuy}
        onXong={(cau) => {
          setVuaTao(null)
          setThongBao(cau)
          setLanTai((n) => n + 1)
        }}
      />
      {loiTai && (
        <p role="alert" className="loi">
          {loiTai}
        </p>
      )}

      <div className="kinh bang-khung dm">
        <div className="cong-cu">
          <LocTrangThai
            ds={LOC_DON}
            chon={trangThai}
            onChon={(ma) => {
              setTrangThai(ma)
              setTrang(1)
            }}
          />
          <OTim
            giaTri={tim}
            goiY="Tìm mã đơn"
            onDoi={(v) => {
              setTim(v)
              setTrang(1)
            }}
          />
        </div>
        <table>
          <thead>
            <tr>
              <th>Mã đơn · Khách</th>
              <th>Kho gửi → kho nhận</th>
              <th className="so">Hàng</th>
              <th>Hạn giao</th>
              <th className="so">Cước (đ)</th>
              <th>Trạng thái</th>
              <th>
                <span className="an-chu">Thao tác</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {duLieu.map((d) => (
              <tr key={d.id} className={d.trang_thai === 'HUY' ? 'mo huy' : undefined}>
                <td>
                  <Link className="ma-don" to={`${d.id}/phieu`} title="Mở phiếu in QR">
                    {d.ma_don}
                  </Link>
                  <small>{d.ten_khach}</small>
                </td>
                <td className="tuyen">
                  {/* D6 BR-90: đơn trả lấy ở kho giữ, giao về kho gửi (review #138) */}
                  {d.chieu_tra
                    ? `${d.ten_kho_lay} (kho giữ) → ${d.ten_kho_giao} · trả hàng`
                    : `${d.ten_kho_lay} → ${d.ten_kho_giao}`}
                  {SUA_DUOC.includes(d.trang_thai) && !d.chieu_tra && !d.kho_nhan_hang_luc && (
                    <small>kho chưa ghi nhận hàng</small>
                  )}
                </td>
                <td className="so">
                  {Number(d.kg).toLocaleString('vi-VN')} kg
                  <small>
                    {Number(d.m3).toLocaleString('vi-VN')} m³ · {d.so_kien} kiện
                  </small>
                </td>
                <td className="gio">
                  {d.chieu_tra ? 'không hạn' : lucVN(d.han_giao)}
                  {quaHan(d) && <small className="tre">quá hạn</small>}
                </td>
                <td className="so">{dong(d.cuoc_tinh)}</td>
                <td>
                  <Nhan loai={NHAN_DON[d.trang_thai] ?? 'LAP'}>
                    {TEN_TRANG_THAI_DON[d.trang_thai] ?? d.trang_thai}
                  </Nhan>
                </td>
                <td className="hanh-dong so">
                  {SUA_DUOC.includes(d.trang_thai) &&
                  d.trang_thai_chuyen &&
                  d.trang_thai_chuyen !== 'LAP' ? (
                    <span
                      className="ghi-chu"
                      title="Chỉ sửa / hủy được khi chuyến Đang lập (BR-33, 34)"
                    >
                      {d.trang_thai_chuyen === 'DA_CHOT' ? 'Chuyến đã chốt' : 'Chuyến đã chạy'}
                    </span>
                  ) : (
                    SUA_DUOC.includes(d.trang_thai) &&
                    !d.chieu_tra && ( // đơn trả không sửa / hủy (BR-90)
                      <>
                        <button className="phu" onClick={() => setDangSua(d)}>
                          Sửa
                        </button>
                        <button className="phu" onClick={() => setDangHuy(d)}>
                          Hủy
                        </button>
                      </>
                    )
                  )}
                </td>
              </tr>
            ))}
            {duLieu.length === 0 && (ds || !loiTai) && (
              <tr>
                <td colSpan={7} className="trong">
                  {ds ? (
                    'Chưa có đơn nào phù hợp'
                  ) : phongCachDaLuu() === 'pixel' ? (
                    /* Hiệu ứng Pixel: màn tải bảng kiểu Pixel thay chữ Đang tải… */
                    <DangTaiPixel kieu="bang" soCot={6} />
                  ) : (
                    'Đang tải…'
                  )}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="phan-trang">
        <button className="phu" disabled={trang <= 1} onClick={() => setTrang(trang - 1)}>
          Trước
        </button>
        <span>
          Trang {trang}/{soTrang} · {ds ? `${ds.tong} đơn` : '–'}
        </span>
        <button className="phu" disabled={trang >= soTrang} onClick={() => setTrang(trang + 1)}>
          Sau
        </button>
      </div>

      {moForm && (
        <FormTaoDon
          onDong={() => setMoForm(false)}
          onLuu={(d) => {
            setMoForm(false)
            setVuaTao(d)
            setThongBao('')
            setLanTai((n) => n + 1)
            // Hiệu ứng Pixel: hộp carton gấp nắp sau khi API tạo đơn trả thành công
            if (dangHieuUngPixel()) setHopDong((n) => n + 1)
          }}
        />
      )}
      {dangSua && (
        <FormTaoDon
          goc={dangSua}
          onDong={() => setDangSua(null)}
          onLuu={(d) => {
            setDangSua(null)
            setVuaTao(null)
            setThongBao(`Đã sửa đơn ${d.ma_don}, cước ${dong(d.cuoc_tinh)} đ.`)
            setLanTai((n) => n + 1)
          }}
        />
      )}
      {dangHuy && (
        <FormHuyDon
          d={dangHuy}
          onDong={() => setDangHuy(null)}
          onXong={(d) => {
            setDangHuy(null)
            setVuaTao(null)
            setThongBao(`Đã hủy đơn ${d.ma_don}.`)
            setLanTai((n) => n + 1)
          }}
        />
      )}
    </section>
  )
}

const FORM_TRONG = {
  khach_hang_id: '',
  mo_ta: '',
  kg: '',
  m3: '',
  so_kien: '1',
  nut_lay_id: '',
  nguoi_lien_he_lay: '',
  sdt_lay: '',
  nut_giao_id: '',
  nguoi_nhan: '',
  sdt_nhan: '',
  han_giao: '',
  kho_nhan_hang_luc: '', // BR-112: ghi riêng, không gửi kèm khi sửa đơn
  nguoi_nhan_tai_kho: '',
}
type Form = typeof FORM_TRONG

const tuDon = (d: Don): Form => ({
  khach_hang_id: String(d.khach_hang_id),
  mo_ta: d.mo_ta ?? '',
  kg: String(Number(d.kg)),
  m3: String(Number(d.m3)),
  so_kien: String(d.so_kien),
  nut_lay_id: String(d.nut_lay_id),
  nguoi_lien_he_lay: d.nguoi_lien_he_lay ?? '',
  sdt_lay: d.sdt_lay,
  nut_giao_id: String(d.nut_giao_id),
  nguoi_nhan: d.nguoi_nhan,
  sdt_nhan: d.sdt_nhan,
  han_giao: oGio(d.han_giao),
  kho_nhan_hang_luc: oGio(d.kho_nhan_hang_luc),
  nguoi_nhan_tai_kho: d.nguoi_nhan_tai_kho ?? '',
})
const TRUONG_KHO_NHAN: (keyof Form)[] = ['kho_nhan_hang_luc', 'nguoi_nhan_tai_kho']

// Tạo đơn (UC-08); có `goc` thì là sửa đơn (UC-10): khách, kho khóa, chỉ gửi trường đã đổi,
// cước máy chủ tính lại từ giá đã chốt trên đơn nên không hiện báo giá theo giá hiện tại
function FormTaoDon({
  goc,
  onDong,
  onLuu,
}: {
  goc?: Don
  onDong: () => void
  onLuu: (d: Don) => void
}) {
  const [f, setF] = useState<Form>(() => (goc ? tuDon(goc) : FORM_TRONG))
  const [dsKhach, setDsKhach] = useState<KhachHang[]>([])
  const [dsNut, setDsNut] = useState<Nut[]>([])
  // Kết quả báo giá gắn với đúng bộ dữ liệu đã tính, dữ liệu đổi thì không hiện số cũ
  const [ketQuaGia, setKetQuaGia] = useState<{ khoa: string; gia: BaoGia | null; loi: string }>()
  const [loiTruong, setLoiTruong] = useState<Record<string, string>>({})
  const [loiChung, setLoiChung] = useState<string[]>([])
  const [dangGui, setDangGui] = useState(false)
  // Hộp cao hơn màn hình: có lỗi chung (vd. BR-06) thì cuộn tới, không bắt người dùng tự tìm ở đáy
  const oLoi = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (loiChung.length) oLoi.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
  }, [loiChung])

  useEffect(() => {
    // shortcut: tối đa 100 khách và 100 nút, đủ cho nhà xe nhỏ; nhiều hơn thì thêm ô tìm
    danhSachKhachHang({ trang_thai: 'HOAT_DONG', so_dong: 100 })
      .then((r) => setDsKhach(r.du_lieu))
      .catch(() => setLoiChung(['Không tải được danh sách khách']))
    danhSachNut({ so_dong: 100 })
      .then((r) => setDsNut(r.du_lieu))
      .catch(() => setLoiChung(['Không tải được danh sách kho']))
  }, [])

  // Cước tạm tính: đủ kho gửi, kho nhận, kg, m³ thì hỏi máy chủ (BR-46…48); kết quả cũ về muộn thì bỏ
  const { nut_lay_id, nut_giao_id, kg, m3 } = f
  const khoaGia = [nut_lay_id, nut_giao_id, kg, m3].join('|')
  const duDeTinh = !goc && !!nut_lay_id && !!nut_giao_id && Number(kg) > 0 && Number(m3) > 0
  useEffect(() => {
    if (!duDeTinh) return
    let bo = false
    tinhCuoc({ nut_lay_id: Number(nut_lay_id), nut_giao_id: Number(nut_giao_id), kg, m3 })
      .then((gia) => {
        if (!bo) setKetQuaGia({ khoa: khoaGia, gia, loi: '' })
      })
      .catch((e) => {
        if (!bo)
          setKetQuaGia({
            khoa: khoaGia,
            gia: null,
            loi: e instanceof LoiApi && e.status !== 400 ? e.message : '',
          })
      })
    return () => {
      bo = true
    }
  }, [duDeTinh, khoaGia, nut_lay_id, nut_giao_id, kg, m3])
  const hienTai = duDeTinh && ketQuaGia?.khoa === khoaGia ? ketQuaGia : undefined
  const baoGia = hienTai?.gia ?? null
  const loiGia = hienTai?.loi ?? ''

  async function gui(e: FormEvent) {
    e.preventDefault()
    setLoiTruong({})
    setLoiChung([])
    setDangGui(true)
    const khoNhan = f.kho_nhan_hang_luc
      ? {
          kho_nhan_hang_luc: coMuiGio(f.kho_nhan_hang_luc)!,
          nguoi_nhan_tai_kho: f.nguoi_nhan_tai_kho,
        }
      : null
    const vao = {
      ...f,
      khach_hang_id: Number(f.khach_hang_id),
      so_kien: Number(f.so_kien),
      nut_lay_id: Number(f.nut_lay_id),
      nut_giao_id: Number(f.nut_giao_id),
      mo_ta: f.mo_ta.trim() || null,
      nguoi_lien_he_lay: f.nguoi_lien_he_lay.trim() || null,
      han_giao: coMuiGio(f.han_giao)!,
      kho_nhan_hang_luc: khoNhan?.kho_nhan_hang_luc ?? null,
      nguoi_nhan_tai_kho: khoNhan?.nguoi_nhan_tai_kho ?? null,
    }
    try {
      if (!goc) return onLuu(await taoDon(vao))
      const cu = tuDon(goc)
      const khoa: (keyof Form)[] = [
        'khach_hang_id',
        'nut_lay_id',
        'nut_giao_id',
        ...TRUONG_KHO_NHAN,
      ]
      const doi = (Object.keys(f) as (keyof Form)[]).filter(
        (k) => !khoa.includes(k) && f[k] !== cu[k],
      )
      // BR-112: kho nhận hàng ghi qua lệnh riêng (đơn đã ghép vẫn ghi được)
      const doiKho = khoNhan && TRUONG_KHO_NHAN.some((k) => f[k] !== cu[k])
      if (!doi.length && !doiKho) return onDong()
      let d = goc
      if (doiKho) d = await ghiKhoNhanHang(goc.id, khoNhan)
      if (doi.length) d = await suaDon(goc.id, Object.fromEntries(doi.map((k) => [k, vao[k]])))
      onLuu(d)
    } catch (err) {
      const theoTruong = loiTheoTruong(err)
      setLoiTruong(theoTruong)
      if (err instanceof LoiApi && ['BR-31', 'VI_PHAM_SUA'].includes(err.ma))
        setLoiChung(
          (err.chiTiet as { ma?: string; thong_diep?: string }[]).map((c) =>
            kemMaBr(c.thong_diep ?? '', c.ma ?? err.ma),
          ),
        )
      else if (Object.keys(theoTruong).length === 0)
        setLoiChung([err instanceof LoiApi ? err.message : 'Không lưu được, vui lòng thử lại'])
    } finally {
      setDangGui(false)
    }
  }

  const sua = (k: keyof Form) => (e: { target: { value: string } }) =>
    setF({ ...f, [k]: e.target.value })
  const o = (k: keyof Form, nhan: string, props: InputHTMLAttributes<HTMLInputElement> = {}) => (
    <label>
      {nhan}
      <input value={f[k]} onChange={sua(k)} aria-invalid={!!loiTruong[k]} {...props} />
      {loiTruong[k] && <span className="loi">{loiTruong[k]}</span>}
    </label>
  )
  // 0.6: đơn kho → kho; kho ngừng không nhận đơn mới (BR-60) nên không có trong danh sách khi tạo
  const chonKho = (k: 'nut_lay_id' | 'nut_giao_id', nhan: string) => (
    <label>
      {nhan}
      <select value={f[k]} onChange={sua(k)} required disabled={!!goc}>
        <option value="">– Chọn kho –</option>
        {dsNut
          .filter((n) => goc || n.trang_thai !== 'NGUNG')
          .map((n) => (
            <option key={n.id} value={n.id}>
              Kho {n.ten} ({n.tinh})
            </option>
          ))}
      </select>
    </label>
  )

  return (
    <div className="nen-mo" onClick={onDong}>
      <form className="hop-thoai rong" onSubmit={gui} onClick={(e) => e.stopPropagation()}>
        <h2>{goc ? `Sửa đơn ${goc.ma_don}` : 'Tạo đơn'}</h2>
        <div className="hai-cot">
          <label>
            Khách hàng
            <select
              value={f.khach_hang_id}
              onChange={sua('khach_hang_id')}
              required
              disabled={!!goc}
            >
              <option value="">{goc ? goc.ten_khach : '– Chọn khách –'}</option>
              {dsKhach.map((k) => (
                <option key={k.id} value={k.id}>
                  {k.ten} ({k.sdt})
                </option>
              ))}
            </select>
          </label>
          {o('mo_ta', 'Mô tả hàng')}
          <div className="px-o-kg">
            {o('kg', 'Khối lượng thực (kg)', {
              type: 'number',
              min: 0.01,
              step: 0.01,
              required: true,
            })}
            {/* Hiệu ứng Pixel: kim cân minh hoạ nhảy theo số kg đang nhập (không kiểm giới hạn) */}
            {dangHieuUngPixel() && <KimCanPixel kg={f.kg} />}
          </div>
          {o('m3', 'Thể tích (m³)', { type: 'number', min: 0.01, step: 0.01, required: true })}
          {o('so_kien', 'Số kiện', { type: 'number', min: 1, required: true })}
        </div>

        <h3>Gửi</h3>
        <p className="ghi-chu">Khách mang hàng tới kho gửi; người nhận tới kho nhận lấy hàng.</p>
        <div className="hai-cot">
          {chonKho('nut_lay_id', 'Kho gửi')}
          {o('nguoi_lien_he_lay', 'Người gửi')}
          {o('sdt_lay', 'SĐT người gửi', { required: true })}
        </div>

        <h3>Nhận</h3>
        <div className="hai-cot">
          {chonKho('nut_giao_id', 'Kho nhận')}
          {o('nguoi_nhan', 'Người nhận', { required: true })}
          {o('sdt_nhan', 'SĐT nhận', { required: true })}
          {o('han_giao', 'Hạn giao', { type: 'datetime-local', required: true })}
        </div>

        <h3>Kho đã nhận hàng</h3>
        <p className="ghi-chu">
          Ghi khi kho gửi đã nhận hàng của khách (BR-112). Khách chưa mang tới thì bỏ trống, ghi sau
          bằng Sửa đơn.
        </p>
        <div className="hai-cot">
          {o('kho_nhan_hang_luc', 'Kho nhận lúc', {
            type: 'datetime-local',
            required: !!f.nguoi_nhan_tai_kho,
          })}
          {o('nguoi_nhan_tai_kho', 'Người nhận tại kho', {
            required: !!f.kho_nhan_hang_luc,
            maxLength: 100,
          })}
        </div>

        <div className="canh-bao">
          {goc ? (
            <>
              Cước hiện tại <strong>{dong(goc.cuoc_tinh)} đ</strong>. Đổi kg, m³ thì cước tính lại
              theo giá đã chốt khi tạo đơn (BR-33). Đổi khách hoặc kho: hủy đơn và tạo đơn mới.
            </>
          ) : baoGia ? (
            <>
              <strong>Cước: {dong(baoGia.cuoc)} đ</strong> (KL tính cước{' '}
              {Number(baoGia.kl_tinh_cuoc).toLocaleString('vi-VN')} kg × {dong(baoGia.don_gia_kg)}{' '}
              đ/kg, tối thiểu {dong(baoGia.cuoc_toi_thieu)} đ). Cước chốt khi lưu đơn.
            </>
          ) : loiGia ? (
            <span className="loi">{loiGia}</span>
          ) : (
            'Chọn kho gửi, kho nhận và nhập kg, m³ để xem cước.'
          )}
        </div>

        {loiChung.length > 0 && (
          <div ref={oLoi}>
            {phongCachDaLuu() === 'pixel' ? (
              <NoteLoi noiDung={loiChung.join('\n')} kieu="nho" />
            ) : (
              <ul role="alert" className="loi">
                {loiChung.map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
            )}
          </div>
        )}
        <div className="nut">
          <button type="button" className="phu" onClick={onDong}>
            Hủy
          </button>
          <button disabled={dangGui || (!goc && !baoGia)}>
            {dangGui ? 'Đang lưu…' : 'Lưu đơn'}
          </button>
        </div>
      </form>
    </div>
  )
}

// UC-10: hủy đơn chưa lấy hàng, lý do bắt buộc (BR-34); đơn đang ghép máy chủ tự gỡ khỏi chuyến
function FormHuyDon({
  d,
  onDong,
  onXong,
}: {
  d: Don
  onDong: () => void
  onXong: (d: Don) => void
}) {
  const [lyDo, setLyDo] = useState('')
  const [loi, setLoi] = useState('')
  const [dangGui, setDangGui] = useState(false)

  async function gui(e: FormEvent) {
    e.preventDefault()
    setLoi('')
    setDangGui(true)
    try {
      onXong(await huyDon(d.id, lyDo.trim()))
    } catch (err) {
      setLoi(err instanceof LoiApi ? err.message : 'Không hủy được, vui lòng thử lại')
    } finally {
      setDangGui(false)
    }
  }

  return (
    <div className="nen-mo" onClick={onDong}>
      <form className="hop-thoai" onSubmit={gui} onClick={(e) => e.stopPropagation()}>
        <h2>Hủy đơn {d.ma_don}</h2>
        {d.trang_thai === 'DA_GHEP' && (
          <p className="canh-bao">Đơn đang ghép vào chuyến: hủy sẽ gỡ đơn khỏi chuyến trước.</p>
        )}
        <label>
          Lý do hủy
          <input value={lyDo} maxLength={300} required onChange={(e) => setLyDo(e.target.value)} />
        </label>
        {loi && (
          <p role="alert" className="loi">
            {loi}
          </p>
        )}
        <div className="nut">
          <button type="button" className="phu" disabled={dangGui} onClick={onDong}>
            Thôi
          </button>
          <button disabled={dangGui || !lyDo.trim()}>
            {dangGui ? 'Đang hủy…' : 'Xác nhận hủy'}
          </button>
        </div>
      </form>
    </div>
  )
}

// UC-22: đơn thất bại. Ghép lại (khóa khi đạt ngưỡng BR-37; đã lấy thì nơi giữ là kho đã ký giữ BR-69, 88),
// trả hàng bằng chuyến về (chỉ khi đã lấy, BR-90), hủy (chỉ khi chưa lấy, dùng hộp hủy của UC-10).
// D6 BR-89: hàng ở kho nhận thì Điều phối ghi kho nhận lại, hoặc kho vẫn từ chối (đếm một lần)
function DonThatBaiCanXuLy({
  lanTai,
  san,
  onHuy,
  onXong,
}: {
  lanTai: number
  san: boolean
  onHuy: (d: Don) => void
  onXong: (cau: string) => void
}) {
  const [ds, setDs] = useState<DonThatBai[]>([])
  const [loi, setLoi] = useState('')
  const [dangGhep, setDangGhep] = useState<DonThatBai | null>(null)
  const [nhanLai, setNhanLai] = useState<DonThatBai | null>(null)
  // BR-37: đơn đang ghi "kho vẫn từ chối" và lý do (ô nhập trong trang, không dùng hộp của trình duyệt)
  const [tuChoi, setTuChoi] = useState<{ d: DonThatBai; lyDo: string } | null>(null)
  const [canTuyenVe, setCanTuyenVe] = useState(false)
  const [dangGui, setDangGui] = useState(false)
  const hoi = useXacNhan()

  useEffect(() => {
    let bo = false
    donCanXuLy()
      .then((r) => !bo && setDs(r))
      .catch((e) => !bo && setLoi(e instanceof LoiApi ? e.message : 'Không tải được đơn thất bại'))
    return () => {
      bo = true
    }
  }, [lanTai])

  async function traHang(d: DonThatBai) {
    const cau = `Trả hàng đơn ${d.ma_don} về kho ${d.ten_kho_lay}? Đơn đổi chiều, chờ ghép chuyến về, không thu thêm cước.`
    if (!(await hoi(cau, 'Trả hàng'))) return
    setLoi('')
    setCanTuyenVe(false)
    setDangGui(true)
    try {
      await traHangDon(d.id)
      onXong(`Đơn ${d.ma_don} đổi chiều trả về kho ${d.ten_kho_lay}, đang chờ ghép.`)
    } catch (e) {
      setLoi(e instanceof LoiApi ? e.message : 'Không lưu được, vui lòng thử lại')
      setCanTuyenVe(
        e instanceof LoiApi &&
          (e.chiTiet as { goi_y?: string }[]).some((c) => c.goi_y === 'TAO_TUYEN_VE'),
      )
    } finally {
      setDangGui(false)
    }
  }

  async function vanTuChoi() {
    if (!tuChoi?.lyDo.trim()) return
    const { d, lyDo } = tuChoi
    setLoi('')
    setDangGui(true)
    try {
      await khoVanTuChoi(d.id, lyDo.trim())
      setTuChoi(null)
      onXong(`Đã ghi kho vẫn từ chối đơn ${d.ma_don}.`)
    } catch (e) {
      setLoi(e instanceof LoiApi ? e.message : 'Không lưu được, vui lòng thử lại')
    } finally {
      setDangGui(false)
    }
  }

  // chờ bảng chính về rồi hiện cùng lúc, trang không nhảy hai lần
  if (!san || (!ds.length && !loi)) return null
  return (
    <>
      <NoteCanhBao tieuDe="Đơn thất bại" soMuc={ds.length > 0 ? ds.length : undefined}>
        <div className="kinh dm-chu-y">
          <div className="dm-chu-y-dau">
            <h2>
              <Nhan loai="THAT_BAI">Đơn thất bại cần xử lý</Nhan>
            </h2>
            <span>{ds.length} đơn</span>
          </div>
          {loi && (
            <p role="alert" className="loi">
              {loi}
              {canTuyenVe && (
                <>
                  {' '}
                  <Link to="../tuyen">Tạo tuyến về</Link>
                </>
              )}
            </p>
          )}
          <table>
            <thead>
              <tr>
                <th>Mã đơn</th>
                <th>Kho gửi → kho nhận</th>
                <th>Lý do gần nhất</th>
                <th>Hàng</th>
                <th className="so">Lần giao không được</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {ds.map((d) => {
                const datNguong = d.so_lan_giao_tb_khach >= d.nguong
                return (
                  <tr key={d.id}>
                    <td className="ma-don">{d.ma_don}</td>
                    <td className="tuyen">
                      {d.ten_kho_lay} → {d.ten_kho_giao}
                    </td>
                    <td>{d.ly_do_cuoi ?? '–'}</td>
                    <td>
                      <span className="bien">
                        {!d.da_lay
                          ? 'Chưa lấy'
                          : d.tren_xe_su_co
                            ? 'Trên xe sự cố'
                            : d.o_kho_nhan
                              ? 'Ở kho nhận'
                              : 'Ở kho giữ'}
                      </span>
                    </td>
                    <td
                      className="so"
                      title={
                        datNguong
                          ? 'Chỉ còn trả hàng (BR-37)'
                          : `Còn ${d.nguong - d.so_lan_giao_tb_khach} lần`
                      }
                    >
                      {d.so_lan_giao_tb_khach}/{d.nguong}
                    </td>
                    <td className="hanh-dong so">
                      {d.cho_chuyen_xong ? (
                        <span className="ghi-chu">Chờ chuyến kết thúc</span>
                      ) : (
                        <>
                          {d.o_kho_nhan && (
                            <>
                              <button
                                className="phu"
                                disabled={dangGui || datNguong}
                                title={
                                  datNguong ? `Đạt ${d.nguong} lần giao không được (BR-37)` : ''
                                }
                                onClick={() => setNhanLai(d)}
                              >
                                Kho nhận lại
                              </button>
                              <button
                                className="phu"
                                disabled={dangGui || datNguong}
                                title={
                                  datNguong ? `Đạt ${d.nguong} lần giao không được (BR-37)` : ''
                                }
                                onClick={() => setTuChoi({ d, lyDo: '' })}
                              >
                                Kho vẫn từ chối
                              </button>
                            </>
                          )}
                          {!d.o_kho_nhan && (
                            // BR-89: hàng đã ở kho nhận thì không chuyến nào chở tiếp được
                            <button
                              className="phu"
                              disabled={dangGui || datNguong || d.tren_xe_su_co}
                              title={
                                datNguong
                                  ? `Đạt ${d.nguong} lần giao không được (BR-37)`
                                  : d.tren_xe_su_co
                                    ? 'Dỡ hàng ở kho trước (BR-69)'
                                    : ''
                              }
                              onClick={() => setDangGhep(d)}
                            >
                              Giao lại
                            </button>
                          )}
                          {d.da_lay ? (
                            <button
                              className="phu"
                              disabled={dangGui || d.tren_xe_su_co}
                              onClick={() => traHang(d)}
                            >
                              Trả hàng
                            </button>
                          ) : (
                            <button className="phu" disabled={dangGui} onClick={() => onHuy(d)}>
                              Hủy
                            </button>
                          )}
                        </>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          {tuChoi && (
            <form
              className="thanh-cong-cu canh-bao"
              onSubmit={(e) => {
                e.preventDefault()
                vanTuChoi()
              }}
            >
              <label>
                Kho {tuChoi.d.ten_kho_giao} vẫn từ chối đơn {tuChoi.d.ma_don}: lý do (đếm 1 lần,
                BR-37)
                <input
                  required
                  autoFocus
                  maxLength={300}
                  value={tuChoi.lyDo}
                  onChange={(e) => setTuChoi({ ...tuChoi, lyDo: e.target.value })}
                />
              </label>
              <button disabled={dangGui || !tuChoi.lyDo.trim()}>Xác nhận</button>
              <button
                type="button"
                className="phu"
                disabled={dangGui}
                onClick={() => setTuChoi(null)}
              >
                Thôi
              </button>
            </form>
          )}
        </div>
      </NoteCanhBao>
      {nhanLai && (
        <FormKhoNhanLai
          d={nhanLai}
          onDong={() => setNhanLai(null)}
          onXong={(x) => {
            setNhanLai(null)
            onXong(`Kho nhận lại đơn ${x.ma_don}: Đã giao.`)
          }}
        />
      )}
      {dangGhep && (
        <FormGhepLai
          d={dangGhep}
          onDong={() => setDangGhep(null)}
          onXong={(x) => {
            setDangGhep(null)
            onXong(`Đã đưa đơn ${x.ma_don} về Chờ ghép.`)
          }}
        />
      )}
    </>
  )
}

// D6 BR-89: Điều phối ghi kho nhận lại – ảnh biên nhận hoặc chữ ký, tên người nhận
function FormKhoNhanLai({
  d,
  onDong,
  onXong,
}: {
  d: DonThatBai
  onDong: () => void
  onXong: (d: Don) => void
}) {
  const [ten, setTen] = useState('')
  const [anh, setAnh] = useState<File[]>([])
  const [oKy, setOKy] = useState<HTMLCanvasElement | null>(null)
  const [loi, setLoi] = useState('')
  const [dangGui, setDangGui] = useState(false)

  async function gui(e: FormEvent) {
    e.preventDefault()
    if (!anh.length && !oKy) return setLoi('Cần ảnh biên nhận hoặc chữ ký người nhận')
    if (!ten.trim()) return setLoi('Cần tên người nhận')
    setLoi('')
    setDangGui(true)
    try {
      const chuKy = oKy
        ? await new Promise<Blob | null>((xong) => oKy.toBlob(xong, 'image/png'))
        : null
      onXong(
        await khoNhanLai(d.id, {
          ten_nguoi_nhan: ten.trim(),
          anh: await Promise.all(anh.map(nenAnh)),
          chu_ky: chuKy,
        }),
      )
    } catch (err) {
      setLoi(err instanceof LoiApi ? err.message : 'Không lưu được, vui lòng thử lại')
    } finally {
      setDangGui(false)
    }
  }

  return (
    <div className="nen-mo" onClick={onDong}>
      <form className="hop-thoai" onSubmit={gui} onClick={(e) => e.stopPropagation()}>
        <h2>
          Kho {d.ten_kho_giao} nhận lại đơn {d.ma_don}
        </h2>
        <p className="ghi-chu">
          Đơn thành Đã giao, doanh thu tính cho chuyến đã chở tới; chuyến đã quyết toán thì ghi thêm
          dòng doanh thu ghi sau.
        </p>
        <ChonTep
          nhan="Ảnh biên nhận"
          accept="image/jpeg,image/png"
          multiple
          onChange={(e) => setAnh([...(e.target.files ?? [])])}
        />
        <KyTen onKy={setOKy} />
        <label>
          Tên người nhận
          <input required maxLength={100} value={ten} onChange={(e) => setTen(e.target.value)} />
        </label>
        {loi && (
          <p role="alert" className="loi">
            {loi}
          </p>
        )}
        <div className="nut">
          <button type="button" className="phu" disabled={dangGui} onClick={onDong}>
            Thôi
          </button>
          <button disabled={dangGui}>{dangGui ? 'Đang lưu…' : 'Kho nhận lại'}</button>
        </div>
      </form>
    </div>
  )
}

function FormGhepLai({
  d,
  onDong,
  onXong,
}: {
  d: DonThatBai
  onDong: () => void
  onXong: (d: Don) => void
}) {
  const [dsNut, setDsNut] = useState<Nut[]>([])
  const [nutGiu, setNutGiu] = useState(d.nut_giu_id ? String(d.nut_giu_id) : '') // BR-88: kho đã ký giữ
  const [han, setHan] = useState('')
  const [loi, setLoi] = useState<string[]>([])
  const [dangGui, setDangGui] = useState(false)

  useEffect(() => {
    if (!d.da_lay) return
    danhSachNut({ so_dong: 100 })
      .then((r) => setDsNut(r.du_lieu))
      .catch(() => setLoi(['Không tải được danh sách kho']))
  }, [d.da_lay])

  async function gui(e: FormEvent) {
    e.preventDefault()
    setLoi([])
    setDangGui(true)
    try {
      onXong(
        await ghepLaiDon(d.id, {
          ...(han ? { han_giao: coMuiGio(han)! } : {}),
          ...(d.da_lay ? { nut_giu_id: Number(nutGiu) } : {}),
        }),
      )
    } catch (err) {
      setLoi(
        err instanceof LoiApi && err.chiTiet.length
          ? (err.chiTiet as { ma?: string; thong_diep?: string }[]).map((c) =>
              kemMaBr(c.thong_diep ?? '', c.ma ?? err.ma),
            )
          : [err instanceof LoiApi ? err.message : 'Không lưu được, vui lòng thử lại'],
      )
    } finally {
      setDangGui(false)
    }
  }

  return (
    <div className="nen-mo" onClick={onDong}>
      <form className="hop-thoai" onSubmit={gui} onClick={(e) => e.stopPropagation()}>
        <h2>Giao lại đơn {d.ma_don}</h2>
        <p className="ghi-chu">
          Đơn về Chờ ghép, cước giữ nguyên. Hạn giao hiện tại {lucVN(d.han_giao)}.
        </p>
        {d.da_lay && (
          <>
            <p>Hàng đã lấy: chuyến sau nhận hàng tại kho đang giữ (BR-69).</p>
            <label>
              Kho giữ hàng
              <select
                value={nutGiu}
                onChange={(e) => setNutGiu(e.target.value)}
                required
                disabled={!!d.nut_giu_id}
              >
                <option value="">– Chọn kho –</option>
                {dsNut.map((n) => (
                  <option key={n.id} value={n.id}>
                    Kho {n.ten} ({n.tinh})
                  </option>
                ))}
              </select>
            </label>
          </>
        )}
        <label>
          Hạn giao mới (bỏ trống: giữ hạn cũ)
          <input type="datetime-local" value={han} onChange={(e) => setHan(e.target.value)} />
        </label>
        {loi.length > 0 && (
          <ul role="alert" className="loi">
            {loi.map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ul>
        )}
        <div className="nut">
          <button type="button" className="phu" disabled={dangGui} onClick={onDong}>
            Thôi
          </button>
          <button disabled={dangGui}>{dangGui ? 'Đang lưu…' : 'Giao lại'}</button>
        </div>
      </form>
    </div>
  )
}
