import { useEffect, useRef, useState, type FormEvent, type InputHTMLAttributes } from 'react'
import { LoiApi, loiTheoTruong } from '../../api/goi'
import { danhSachPhuXe, nghiPhuXe, suaPhuXe, themPhuXe, type PhuXe } from '../../api/phuXe'
import { danhSachNut, type Nut } from '../../api/tuyen'
import { DauDanhMuc, LocTrangThai, NhanHoatDong, OTim } from '../danh-muc'
import { useXacNhan } from '../../xacNhanKho'
import { NutChep } from '../../NutChep'

// D5 UC-43: danh mục phụ xe (BR-104), nghỉ / sẵn sàng hộ (BR-105). Quản lý, Điều phối.
const SO_DONG = 20

type Form = Record<'ma' | 'ho_ten' | 'sdt' | 'cccd' | 'ngay_vao_lam' | 'kho_goc_id', string>
const FORM_TRONG: Form = { ma: '', ho_ten: '', sdt: '', cccd: '', ngay_vao_lam: '', kho_goc_id: '' }
const NHAN: Record<keyof Form, string> = {
  ma: 'Mã phụ xe',
  ho_ten: 'Họ tên',
  sdt: 'Số điện thoại',
  cccd: 'CCCD (12 số)',
  ngay_vao_lam: 'Ngày vào làm',
  kho_goc_id: 'Kho gốc (vị trí ban đầu)',
}

const gio = (s: string) =>
  new Date(s).toLocaleString('vi-VN', {
    hour: '2-digit',
    minute: '2-digit',
    day: '2-digit',
    month: '2-digit',
  })

/** Đã bấm Nghỉ mà chưa bấm Sẵn sàng sau đó; nghỉ còn tự hết sau CFG-32 giờ (máy chủ xét khi xếp chuyến). */
const dangNghi = (p: PhuXe) =>
  !!p.nghi_tu && (!p.san_sang_luc || new Date(p.san_sang_luc) < new Date(p.nghi_tu))

export default function PhuXeDanhSach() {
  const [tim, setTim] = useState('')
  const [trangThai, setTrangThai] = useState('')
  const [trang, setTrang] = useState(1)
  const [ds, setDs] = useState<{ du_lieu: PhuXe[]; tong: number } | null>(null)
  const [nut, setNut] = useState<Nut[]>([])
  const [loiTai, setLoiTai] = useState('')
  const [dangSua, setDangSua] = useState<PhuXe | 'moi' | null>(null)
  const [lanTai, setLanTai] = useState(0)
  const tai = () => setLanTai((n) => n + 1)
  const hoi = useXacNhan()
  const dangDoi = useRef(new Set<number>())

  useEffect(() => {
    danhSachNut({ so_dong: 100 })
      .then((r) => setNut(r.du_lieu))
      .catch(() => setNut([]))
  }, [])

  useEffect(() => {
    let bo = false
    danhSachPhuXe({ tim, trang_thai: trangThai, trang, so_dong: SO_DONG })
      .then((r) => {
        if (bo) return
        setDs(r)
        setLoiTai('')
      })
      .catch((e) => {
        if (!bo) setLoiTai(e instanceof LoiApi ? e.message : 'Không tải được danh sách phụ xe')
      })
    return () => {
      bo = true
    }
  }, [tim, trangThai, trang, lanTai])

  async function lam(p: PhuXe, viec: () => Promise<unknown>) {
    if (dangDoi.current.has(p.id)) return
    dangDoi.current.add(p.id)
    try {
      await viec()
      tai()
    } catch (e) {
      setLoiTai(e instanceof LoiApi ? e.message : 'Không lưu được')
    } finally {
      dangDoi.current.delete(p.id)
    }
  }

  async function doiTrangThai(p: PhuXe) {
    const ngung = p.trang_thai === 'HOAT_DONG'
    if (
      ngung &&
      !(await hoi(`Ngừng phụ xe ${p.ho_ten}? Không xếp vào chuyến mới được nữa.`, 'Ngừng'))
    )
      return
    lam(p, () => suaPhuXe(p.id, { trang_thai: ngung ? 'NGUNG' : 'HOAT_DONG' }))
  }

  const tenKho = (id: number | null) =>
    id == null ? 'Bãi xe' : (nut.find((n) => n.id === id)?.ten ?? '–')
  const duLieu = ds?.du_lieu ?? []
  const soTrang = Math.max(1, Math.ceil((ds?.tong ?? 0) / SO_DONG))
  return (
    <section className="noi-dung">
      <DauDanhMuc
        tieuDe="Phụ xe"
        phu={`${ds ? `${ds.tong} phụ xe` : '–'} · không có tài khoản: Điều phối bấm Nghỉ / Sẵn sàng hộ`}
        nut="Thêm phụ xe"
        onNut={() => setDangSua('moi')}
      />

      {loiTai && (
        <p role="alert" className="loi">
          {loiTai}
        </p>
      )}

      <div className="kinh bang-khung dm">
        <div className="cong-cu">
          <LocTrangThai
            chon={trangThai}
            onChon={(ma) => {
              setTrangThai(ma)
              setTrang(1)
            }}
          />
          <OTim
            giaTri={tim}
            goiY="Tìm họ tên, mã, SĐT"
            onDoi={(v) => {
              setTim(v)
              setTrang(1)
            }}
          />
        </div>
        <table>
          <thead>
            <tr>
              <th>Phụ xe</th>
              <th>SĐT</th>
              <th>Kho gốc</th>
              <th>Nhận chuyến</th>
              <th>Trạng thái</th>
              <th>
                <span className="an-chu">Thao tác</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {duLieu.map((p) => (
              <tr key={p.id} className={p.trang_thai === 'NGUNG' ? 'mo' : undefined}>
                <td>
                  <span className="tuyen">{p.ho_ten}</span>
                  <small>
                    {p.ma} · CCCD {p.cccd}
                  </small>
                </td>
                <td className="ma">
                  {p.sdt}
                  <NutChep chu={p.sdt} />
                </td>
                <td>{tenKho(p.kho_goc_id)}</td>
                <td>
                  {dangNghi(p) ? (
                    <span className="nhan tre">Nghỉ từ {gio(p.nghi_tu!)}</span>
                  ) : (
                    <span className="nhan xong">Sẵn sàng</span>
                  )}
                </td>
                <td>
                  <NhanHoatDong trangThai={p.trang_thai} />
                </td>
                <td className="hanh-dong so">
                  <button className="phu" onClick={() => setDangSua(p)}>
                    Sửa
                  </button>
                  {p.trang_thai === 'HOAT_DONG' && (
                    <button
                      className="phu"
                      onClick={() => lam(p, () => nghiPhuXe(p.id, !dangNghi(p)))}
                    >
                      {dangNghi(p) ? 'Sẵn sàng' : 'Nghỉ'}
                    </button>
                  )}
                  <button className="phu" onClick={() => doiTrangThai(p)}>
                    {p.trang_thai === 'HOAT_DONG' ? 'Ngừng' : 'Hoạt động lại'}
                  </button>
                </td>
              </tr>
            ))}
            {duLieu.length === 0 && (ds || !loiTai) && (
              <tr>
                <td colSpan={6} className="trong">
                  {ds ? 'Chưa có phụ xe nào phù hợp' : 'Đang tải…'}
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
          Trang {trang}/{soTrang} · {ds ? `${ds.tong} phụ xe` : '–'}
        </span>
        <button className="phu" disabled={trang >= soTrang} onClick={() => setTrang(trang + 1)}>
          Sau
        </button>
      </div>

      {dangSua && (
        <FormPhuXe
          px={dangSua === 'moi' ? null : dangSua}
          nut={nut}
          onDong={() => setDangSua(null)}
          onLuu={() => {
            setDangSua(null)
            tai()
          }}
        />
      )}
    </section>
  )
}

function FormPhuXe({
  px,
  nut,
  onDong,
  onLuu,
}: {
  px: PhuXe | null
  nut: Nut[]
  onDong: () => void
  onLuu: () => void
}) {
  const [f, setF] = useState<Form>(
    px
      ? {
          ma: px.ma,
          ho_ten: px.ho_ten,
          sdt: px.sdt,
          cccd: px.cccd,
          ngay_vao_lam: px.ngay_vao_lam,
          kho_goc_id: px.kho_goc_id == null ? '' : String(px.kho_goc_id),
        }
      : FORM_TRONG,
  )
  const [loiTruong, setLoiTruong] = useState<Record<string, string>>({})
  const [loiChung, setLoiChung] = useState('')
  const [dangGui, setDangGui] = useState(false)

  async function gui(e: FormEvent) {
    e.preventDefault()
    setLoiTruong({})
    setLoiChung('')
    setDangGui(true)
    const vao = {
      ho_ten: f.ho_ten,
      sdt: f.sdt,
      cccd: f.cccd,
      ngay_vao_lam: f.ngay_vao_lam,
      kho_goc_id: f.kho_goc_id ? Number(f.kho_goc_id) : null,
    }
    try {
      if (px) await suaPhuXe(px.id, vao)
      else await themPhuXe({ ...vao, ma: f.ma })
      onLuu()
    } catch (err) {
      const theoTruong = loiTheoTruong(err)
      const oCuaMa: Record<string, keyof Form> = {
        SDT_TRUNG: 'sdt',
        CCCD_TRUNG: 'cccd',
        MA_TRUNG: 'ma',
      }
      if (err instanceof LoiApi && oCuaMa[err.ma]) theoTruong[oCuaMa[err.ma]] = err.message
      setLoiTruong(theoTruong)
      if (Object.keys(theoTruong).length === 0)
        setLoiChung(err instanceof LoiApi ? err.message : 'Không lưu được, vui lòng thử lại')
    } finally {
      setDangGui(false)
    }
  }

  const o = (k: keyof Form, props: InputHTMLAttributes<HTMLInputElement>) => (
    <label key={k}>
      {NHAN[k]}
      <input
        value={f[k]}
        onChange={(e) => setF({ ...f, [k]: e.target.value })}
        aria-invalid={!!loiTruong[k]}
        {...props}
      />
      {loiTruong[k] && <span className="loi">{loiTruong[k]}</span>}
    </label>
  )

  return (
    <div className="nen-mo" onClick={onDong}>
      <form className="hop-thoai" onSubmit={gui} onClick={(e) => e.stopPropagation()}>
        <h2>{px ? `Sửa phụ xe ${px.ho_ten}` : 'Thêm phụ xe'}</h2>
        <div className="hai-cot">
          {px ? <p className="ghi-chu">Mã: {px.ma}</p> : o('ma', { required: true, maxLength: 20 })}
          {o('ho_ten', { required: true, maxLength: 100 })}
          {o('sdt', { required: true, inputMode: 'tel' })}
          {o('cccd', { required: true, inputMode: 'numeric', minLength: 12, maxLength: 12 })}
          {o('ngay_vao_lam', { type: 'date', required: true })}
          <label>
            {NHAN.kho_goc_id}
            <select
              value={f.kho_goc_id}
              onChange={(e) => setF({ ...f, kho_goc_id: e.target.value })}
              aria-invalid={!!loiTruong.kho_goc_id}
            >
              <option value="">Bãi xe</option>
              {nut.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.ten}
                </option>
              ))}
            </select>
            {loiTruong.kho_goc_id && <span className="loi">{loiTruong.kho_goc_id}</span>}
          </label>
        </div>
        {loiChung && (
          <p role="alert" className="loi">
            {loiChung}
          </p>
        )}
        <div className="nut">
          <button type="button" className="phu" onClick={onDong}>
            Hủy
          </button>
          <button disabled={dangGui}>{dangGui ? 'Đang lưu…' : 'Lưu'}</button>
        </div>
      </form>
    </div>
  )
}
