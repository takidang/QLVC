import { Fragment, useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { useOutletContext } from 'react-router-dom'
import type { NguoiDung } from '../../api/auth'
import { TEN_LOAI_CHI, TEN_TRANG_THAI_CHI, type LoaiChi } from '../../api/chiPhi'
import ChonTep from '../../ChonTep'
import { nenAnh } from '../../nenAnh'
import { danhSachChuyen, type Chuyen } from '../../api/chuyen'
import { LoiApi, loiTheoTruong } from '../../api/goi'
import {
  bangQuyetToan,
  duyetChi,
  linkAnh,
  nhapChiPhiHo,
  quyetToan,
  TEN_XU_LY,
  tuChoiChi,
  type BangQuyetToan,
  type KhoanChiQt,
} from '../../api/quyetToan'
import { TEN_HINH_THUC, type HinhThuc } from '../../api/tamUng'
import { ngayGio } from '../../api/toi'
import { BienLaiNhietPixel, DongHoDinhMucPixel } from '../../HieuUngPixel'
import { dangHieuUngPixel, phongCachDaLuu } from '../../nen'
import { Nhan } from '../../nhan'
import { NoteLoi } from '../../NoteLoi'
import { ThongBao } from '../../thongBao'
import { useXacNhan } from '../../xacNhanKho'

const dong = (so: number) => `${so.toLocaleString('vi-VN')} đ`
const lit = (s: string | null) => (s === null ? '–' : `${Number(s).toLocaleString('vi-VN')} lít`)
const thongBaoLoi = (err: unknown) => {
  const truong = Object.values(loiTheoTruong(err))
  if (truong.length) return truong.join('; ')
  return err instanceof LoiApi ? err.message : 'Không lưu được, vui lòng thử lại'
}
// Giờ hiện tại cho ô datetime-local (giờ máy, không múi giờ)
const bayGio = () => {
  const d = new Date()
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset())
  return d.toISOString().slice(0, 16)
}

// UC-24: Kế toán (và Quản lý, D7 BR-100) duyệt từng khoản chi rồi khóa sổ chuyến; không tự duyệt khoản mình nhập hộ
export default function QuyetToan({ chiXem = false }: { chiXem?: boolean }) {
  const [loc, setLoc] = useState<'HOAN_THANH' | 'DA_QUYET_TOAN'>('HOAN_THANH')
  const [dsChuyen, setDsChuyen] = useState<Chuyen[]>([])
  const [chuyenId, setChuyenId] = useState('')
  const [bang, setBang] = useState<BangQuyetToan | null>(null)
  const [dangXet, setDangXet] = useState<number | null>(null)
  const [nhapHo, setNhapHo] = useState(false)
  const toi = useOutletContext<NguoiDung | undefined>()
  const [anh, setAnh] = useState<string | null>(null)
  const [thongBao, setThongBao] = useState('')
  const [loi, setLoi] = useState('')
  const [dangGui, setDangGui] = useState(false)
  // Hiệu ứng Pixel: tờ biên lai nhiệt trượt ra từ khe sau khi khóa sổ quyết toán thành công (≤ 1,5 s)
  const [bienLai, setBienLai] = useState<{
    lan: number
    maChuyen: string
    doanhThu: number
    tongChi: number
    lai: number
  } | null>(null)
  const chuyenDangXem = useRef(0)

  useEffect(() => {
    if (!bienLai) return
    const t = window.setTimeout(() => setBienLai(null), 1450)
    return () => window.clearTimeout(t)
  }, [bienLai])

  const taiDs = useCallback(() => {
    // shortcut: 100 chuyến mỗi lần, đủ cho nhà xe khoảng 10 xe
    danhSachChuyen({ trang_thai: loc, so_dong: 100 })
      .then((d) => setDsChuyen(d.du_lieu))
      .catch(() => setLoi('Không tải được danh sách chuyến'))
  }, [loc])
  useEffect(taiDs, [taiDs])

  const tai = useCallback((id: number) => {
    chuyenDangXem.current = id
    bangQuyetToan(id)
      .then((b) => chuyenDangXem.current === id && setBang(b))
      .catch(
        (e) =>
          chuyenDangXem.current === id &&
          setLoi(e instanceof LoiApi ? e.message : 'Không tải được bảng quyết toán'),
      )
  }, [])

  function chonChuyen(id: string) {
    setChuyenId(id)
    setBang(null)
    setDangXet(null)
    setThongBao('')
    setLoi('')
    if (id) tai(Number(id))
    else chuyenDangXem.current = 0
  }

  async function lam(viec: () => Promise<unknown>, xong: string) {
    if (dangGui) return false
    setThongBao('')
    setLoi('')
    setDangGui(true)
    try {
      await viec()
      setThongBao(xong)
      setDangXet(null)
      tai(Number(chuyenId))
      return true
    } catch (err) {
      setLoi(thongBaoLoi(err))
      return false
    } finally {
      setDangGui(false)
    }
  }

  async function xemAnh(tep_id: number) {
    try {
      setAnh((await linkAnh(tep_id)).url)
    } catch (e) {
      setLoi(e instanceof LoiApi ? e.message : 'Không mở được ảnh')
    }
  }

  const ghiDuoc = !chiXem && bang?.trang_thai === 'HOAN_THANH'
  const tamTinh = bang?.can_luong_tay && bang.trang_thai === 'HOAN_THANH'

  return (
    <section className="noi-dung quyet-toan">
      <h1>Quyết toán chuyến</h1>
      <p className="ghi-chu">
        Duyệt từng khoản chi tài xế khai, ghi cách xử lý chênh lệch tạm ứng rồi quyết toán. Quyết
        toán xong, mọi số tiền của chuyến chỉ còn xem (BR-29).
      </p>
      {/* Hiệu ứng Pixel: in biên lai nhiệt trượt ra từ khe sau khi khóa sổ quyết toán thành công */}
      {bienLai && dangHieuUngPixel() && (
        <BienLaiNhietPixel
          key={bienLai.lan}
          maChuyen={bienLai.maChuyen}
          doanhThu={bienLai.doanhThu}
          tongChi={bienLai.tongChi}
          lai={bienLai.lai}
        />
      )}
      <div className="qt-luoi">
        {/* Danh sách chuyến bên trái (thay ô chọn): bấm để mở bảng quyết toán bên phải */}
        <aside className="kinh qt-ds">
          <div className="vien-thuoc" role="group" aria-label="Lọc chuyến">
            {(['HOAN_THANH', 'DA_QUYET_TOAN'] as const).map((tt) => (
              <button
                key={tt}
                aria-pressed={loc === tt}
                onClick={() => {
                  setLoc(tt)
                  chonChuyen('')
                }}
              >
                {tt === 'HOAN_THANH' ? 'Chờ quyết toán' : 'Đã quyết toán'}
                {loc === tt && <em>{dsChuyen.length}</em>}
              </button>
            ))}
          </div>
          <ul>
            {dsChuyen.map((c) => (
              <li key={c.id}>
                <button
                  type="button"
                  aria-pressed={chuyenId === String(c.id)}
                  onClick={() => chonChuyen(String(c.id))}
                >
                  <strong>{c.ma_chuyen}</strong>
                  <span>{c.ten_tuyen}</span>
                  <small>
                    {c.bien_so} · {c.ten_tai_xe} · {ngayGio(c.khoi_hanh_du_kien)}
                  </small>
                </button>
              </li>
            ))}
            {dsChuyen.length === 0 && (
              <li className="ghi-chu">
                {loc === 'HOAN_THANH'
                  ? 'Không có chuyến nào chờ quyết toán'
                  : 'Chưa có chuyến nào đã quyết toán'}
              </li>
            )}
          </ul>
        </aside>

        <div className="qt-ct" key={bang?.chuyen_id ?? 'trong'}>
          <ThongBao chu={thongBao} />
          {loi &&
            (phongCachDaLuu() === 'pixel' ? (
              <NoteLoi noiDung={loi} kieu="nho" />
            ) : (
              <p role="alert" className="loi">
                {loi}
              </p>
            ))}

          {bang && (
            <>
              <div className="qt-dau">
                <h2>
                  {bang.ma_chuyen} · {bang.ten_tuyen}
                </h2>
                <span className="bien">{bang.bien_so}</span> {bang.ten_tai_xe}
              </div>
              <div className="kinh tq-so qt-so">
                <div>
                  <small>Doanh thu</small>
                  <b>{dong(bang.doanh_thu)}</b>
                </div>
                <div>
                  <small>Chi phí đã duyệt</small>
                  <b>{dong(bang.tong_chi)}</b>
                  <em>định mức {dong(bang.dinh_muc)}</em>
                </div>
                <div>
                  <small>Lương tài xế</small>
                  <b>{dong(bang.luong_tai_xe)}</b>
                </div>
                <div>
                  <small>Lãi chuyến{tamTinh ? ' (tạm tính)' : ''}</small>
                  <b className={bang.lai < 0 ? 'tq-am' : undefined}>{dong(bang.lai)}</b>
                  <em>
                    {bang.doanh_thu_ghi_sau.length > 0
                      ? `cộng ghi sau: ${dong(bang.lai_hien_thi)}`
                      : `dự kiến lúc chốt ${dong(bang.lai_du_kien)}`}
                  </em>
                </div>
                <div>
                  <small>Chênh lệch tạm ứng</small>
                  <b>{dong(Math.abs(bang.chenh_lech_tam_ung))}</b>
                  <em>
                    {bang.chenh_lech_tam_ung > 0
                      ? 'tài xế nộp lại'
                      : bang.chenh_lech_tam_ung < 0
                        ? 'công ty trả thêm'
                        : 'không chênh'}
                  </em>
                </div>
              </div>
              {bang.ket_thuc_bat_thuong && (
                <p className="canh-bao">
                  Chuyến kết thúc do sự cố: {bang.ly_do_ket_thuc ?? 'không ghi lý do'}. Lương tài xế
                  nhập tay (BR-68).
                </p>
              )}

              <section className="kinh qt-khoi">
                <h3>Doanh thu {dong(bang.doanh_thu)}</h3>
                <table>
                  <thead>
                    <tr>
                      <th>Đơn</th>
                      <th>Khách</th>
                      <th>Cước</th>
                      <th>Doanh thu ghi nhận</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[...bang.don_giao, ...bang.don_that_bai, ...bang.don_tra].map((d) => {
                      const giao = bang.don_giao.includes(d)
                      const tra = bang.don_tra.includes(d)
                      return (
                        <tr key={d.id}>
                          <td className="ma-don">{d.ma_don}</td>
                          <td>{d.ten_khach}</td>
                          <td>{dong(d.cuoc)}</td>
                          <td>
                            {giao ? (
                              dong(d.cuoc)
                            ) : tra ? (
                              '0 – trả hàng về kho gửi'
                            ) : (
                              <span className="loi">0 – giao thất bại</span>
                            )}
                          </td>
                        </tr>
                      )
                    })}
                    {bang.don_giao.length + bang.don_that_bai.length + bang.don_tra.length ===
                      0 && (
                      <tr>
                        <td colSpan={4} className="trong">
                          Chuyến chạy rỗng
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </section>

              <section className="kinh qt-khoi">
                <h3>Chi phí so với định mức</h3>
                {/* Hiệu ứng Pixel: đồng hồ định mức (chi thực tế so với định mức, kim + vạch) */}
                {dangHieuUngPixel() && (
                  <DongHoDinhMucPixel thucTe={bang.tong_chi} dinhMuc={bang.dinh_muc} />
                )}
                <table>
                  <thead>
                    <tr>
                      <th>Loại</th>
                      <th>Định mức</th>
                      <th>Thực tế (đã duyệt)</th>
                      <th>Chênh lệch</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bang.chi_theo_loai.map((x) => (
                      <tr key={x.loai}>
                        <td>{TEN_LOAI_CHI[x.loai]}</td>
                        <td>{dong(x.dinh_muc)}</td>
                        <td>{dong(x.thuc_te)}</td>
                        <td className={x.chenh_lech > 0 ? 'loi' : ''}>
                          {x.chenh_lech > 0 ? '+' : ''}
                          {dong(x.chenh_lech)}
                        </td>
                      </tr>
                    ))}
                    <tr>
                      <th>Tổng</th>
                      <th>{dong(bang.dinh_muc)}</th>
                      <th>{dong(bang.tong_chi)}</th>
                      <th>
                        {bang.tong_chi > bang.dinh_muc ? '+' : ''}
                        {dong(bang.tong_chi - bang.dinh_muc)}
                      </th>
                    </tr>
                  </tbody>
                </table>
                <p className="ghi-chu">
                  Dầu: {bang.km === null ? 'chưa có km' : `${bang.km} km`} · tham khảo{' '}
                  {lit(bang.dau_tham_khao_lit)} · thực tế {lit(bang.dau_thuc_te_lit)} (chỉ để xem)
                </p>
              </section>

              <section className="kinh qt-khoi">
                <h3>Khoản chi tài xế khai</h3>
                {ghiDuoc && (
                  <button className="phu" disabled={dangGui} onClick={() => setNhapHo(true)}>
                    Nhập chi phí hộ
                  </button>
                )}
                {nhapHo && (
                  <FormNhapHo
                    chuyenId={bang.chuyen_id}
                    onDong={() => setNhapHo(false)}
                    onXong={() => {
                      setNhapHo(false)
                      setThongBao('Đã nhập chi phí hộ, chờ người khác duyệt')
                      tai(Number(chuyenId))
                    }}
                  />
                )}
                {bang.so_cho_duyet > 0 && (
                  <p className="canh-bao">Còn {bang.so_cho_duyet} khoản chờ duyệt.</p>
                )}
                <table className="qt-khoan">
                  <thead>
                    <tr>
                      <th>Loại</th>
                      <th>Ghi chú</th>
                      <th>Số khai</th>
                      <th>Số duyệt</th>
                      <th>Trạng thái</th>
                      <th>Ảnh</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {bang.khoan.map((k, i) =>
                      dangXet === k.id ? (
                        <XetKhoan
                          key={k.id}
                          k={k}
                          dangGui={dangGui}
                          onDuyet={(so, lyDo) =>
                            lam(() => duyetChi(k.id, so, lyDo), `Đã duyệt ${dong(so)}`)
                          }
                          onTuChoi={(lyDo) =>
                            lam(() => tuChoiChi(k.id, lyDo), 'Đã từ chối khoản chi')
                          }
                          onThoi={() => setDangXet(null)}
                        />
                      ) : (
                        <Fragment key={k.id}>
                          <tr
                            className={
                              [k.nhap_ho_boi && 'co-nhap-ho', i % 2 === 1 && 'chan']
                                .filter(Boolean)
                                .join(' ') || undefined
                            }
                          >
                            <td>
                              {TEN_LOAI_CHI[k.loai]}
                              {k.so_lit !== null && ` · ${lit(k.so_lit)}`}
                            </td>
                            <td>{k.ghi_chu}</td>
                            <td className="qt-so">{dong(k.so_tien_khai)}</td>
                            <td className="qt-so">
                              {k.so_tien_duyet === null ? '–' : dong(k.so_tien_duyet)}
                            </td>
                            <td>
                              <Nhan loai={`CHI_${k.trang_thai}`}>
                                {TEN_TRANG_THAI_CHI[k.trang_thai]}
                              </Nhan>
                            </td>
                            <td className="hanh-dong">
                              {k.anh.map((t, i) => (
                                <button key={t} className="phu" onClick={() => void xemAnh(t)}>
                                  Ảnh {i + 1}
                                </button>
                              ))}
                            </td>
                            <td className="hanh-dong">
                              {ghiDuoc && k.nguoi_tao === toi?.id && (
                                <span className="ghi-chu">Bạn nhập hộ, người khác duyệt</span>
                              )}
                              {ghiDuoc && k.nguoi_tao !== toi?.id && (
                                <button
                                  className={k.trang_thai === 'CHO_DUYET' ? '' : 'phu'}
                                  disabled={dangGui}
                                  onClick={() => setDangXet(k.id)}
                                >
                                  {k.trang_thai === 'CHO_DUYET' ? 'Xét' : 'Đổi'}
                                </button>
                              )}
                            </td>
                          </tr>
                          {/* Review D7: dòng nhập hộ trải hết bề ngang, ô Ghi chú không bị chật */}
                          {k.nhap_ho_boi && (
                            <tr className={i % 2 === 1 ? 'qt-nhap-ho chan' : 'qt-nhap-ho'}>
                              <td colSpan={7}>
                                <small className="nhap-ho">
                                  Nhập hộ bởi {k.nhap_ho_boi}: {k.ly_do_nhap_ho}
                                </small>
                              </td>
                            </tr>
                          )}
                        </Fragment>
                      ),
                    )}
                    {bang.khoan.length === 0 && (
                      <tr>
                        <td colSpan={7} className="trong">
                          Tài xế không khai khoản chi nào
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </section>

              <section className="kinh qt-khoi">
                <h3>Kết quả</h3>
                <table>
                  <tbody>
                    <tr>
                      <td>Doanh thu</td>
                      <td>{dong(bang.doanh_thu)}</td>
                    </tr>
                    <tr>
                      <td>Chi phí đã duyệt</td>
                      <td>− {dong(bang.tong_chi)}</td>
                    </tr>
                    <tr>
                      <td>
                        Lương tài xế{' '}
                        {bang.luong_tai_xe !== bang.luong_chot ? '(nhập tay)' : '(đã chốt)'}
                        {bang.ly_do_luong_tay && ` – ${bang.ly_do_luong_tay}`}
                      </td>
                      <td>− {dong(bang.luong_tai_xe)}</td>
                    </tr>
                    {bang.ten_phu_xe && (
                      <tr>
                        <td>
                          Lương phụ xe {bang.ten_phu_xe}{' '}
                          {bang.luong_phu_xe !== bang.luong_phu_xe_chot
                            ? '(nhập tay)'
                            : '(đã chốt)'}
                          {bang.ly_do_luong_phu_xe_tay && ` – ${bang.ly_do_luong_phu_xe_tay}`}
                        </td>
                        <td>− {dong(bang.luong_phu_xe ?? 0)}</td>
                      </tr>
                    )}
                    <tr>
                      <th>
                        Lãi chuyến
                        {/* Kết thúc do sự cố: lương thật nhập lúc quyết toán (BR-68), giờ tạm lấy lương đã chốt */}
                        {tamTinh && (
                          <span className="ghi-chu"> (tạm tính, lương nhập lúc quyết toán)</span>
                        )}
                      </th>
                      <th className={bang.lai < 0 ? 'loi' : ''}>{dong(bang.lai)}</th>
                    </tr>
                    <tr>
                      <td>Lãi dự kiến lúc chốt</td>
                      <td>{dong(bang.lai_du_kien)}</td>
                    </tr>
                    {/* D6 BR-113: số đã khóa giữ nguyên, ghi sau là dòng thêm */}
                    {bang.doanh_thu_ghi_sau.map((g) => (
                      <tr key={g.don_hang_id}>
                        <td>
                          Doanh thu ghi sau: đơn {g.ma_don}, kho nhận lại{' '}
                          {new Date(g.ngay_giao).toLocaleString('vi-VN')}, {g.nguoi} ghi
                        </td>
                        <td>+ {dong(g.so_tien)}</td>
                      </tr>
                    ))}
                    {bang.doanh_thu_ghi_sau.length > 0 && (
                      <tr>
                        <th>Lãi chuyến hiển thị (đã khóa + ghi sau)</th>
                        <th className={bang.lai_hien_thi < 0 ? 'loi' : ''}>
                          {dong(bang.lai_hien_thi)}
                        </th>
                      </tr>
                    )}
                  </tbody>
                </table>
                {bang.ly_do_lech.length > 0 && (
                  <ul className="ghi-chu">
                    {bang.ly_do_lech.map((x) => (
                      <li key={x.mo_ta}>
                        {x.mo_ta}: {x.so_tien > 0 ? '+' : ''}
                        {dong(x.so_tien)}
                      </li>
                    ))}
                  </ul>
                )}
                <p>
                  Tạm ứng còn hiệu lực <strong>{dong(bang.tong_tam_ung_hieu_luc)}</strong> · Chênh
                  lệch <strong>{dong(bang.chenh_lech_tam_ung)}</strong>:{' '}
                  {bang.chenh_lech_tam_ung > 0
                    ? `tài xế nộp lại ${dong(bang.chenh_lech_tam_ung)}`
                    : bang.chenh_lech_tam_ung < 0
                      ? `công ty trả thêm ${dong(-bang.chenh_lech_tam_ung)}`
                      : 'không chênh'}
                </p>
              </section>

              {bang.trang_thai === 'DA_QUYET_TOAN' && (
                <p className="thanh-cong">
                  Đã quyết toán {bang.luc_quyet_toan && ngayGio(bang.luc_quyet_toan)} ·{' '}
                  {bang.xu_ly_chenh_lech && TEN_XU_LY[bang.xu_ly_chenh_lech]}
                  {bang.hinh_thuc && ` · ${TEN_HINH_THUC[bang.hinh_thuc]}`}
                  {bang.luc_xu_ly && ` lúc ${ngayGio(bang.luc_xu_ly)}`}
                </p>
              )}
              {ghiDuoc && (
                <FormQuyetToan
                  key={bang.chuyen_id}
                  bang={bang}
                  dangGui={dangGui}
                  onGui={(vao) =>
                    lam(
                      () => quyetToan(bang.chuyen_id, vao),
                      `Đã quyết toán ${bang.ma_chuyen}`,
                    ).then((xong) => {
                      if (!xong) return
                      // Hiệu ứng Pixel: kích hoạt in biên lai nhiệt sau khi API quyết toán thành công
                      if (dangHieuUngPixel()) {
                        setBienLai((cu) => ({
                          lan: (cu?.lan ?? 0) + 1,
                          maChuyen: bang.ma_chuyen,
                          doanhThu: bang.doanh_thu,
                          tongChi: bang.tong_chi,
                          lai:
                            bang.lai +
                            (vao.luong_tay !== undefined ? bang.luong_tai_xe - vao.luong_tay : 0) +
                            (vao.luong_phu_xe_tay !== undefined
                              ? (bang.luong_phu_xe ?? 0) - vao.luong_phu_xe_tay
                              : 0),
                        }))
                      }
                      taiDs()
                    })
                  }
                />
              )}
            </>
          )}
          {!bang && !loi && (
            <p className="kinh qt-trong">Chọn một chuyến bên trái để xem bảng quyết toán.</p>
          )}
        </div>
      </div>

      {anh && (
        <div className="nen-mo" onClick={() => setAnh(null)}>
          <div className="hop-thoai" onClick={(e) => e.stopPropagation()}>
            <img src={anh} alt="Ảnh chứng từ" style={{ maxWidth: '100%' }} />
            <button className="phu" onClick={() => setAnh(null)}>
              Đóng
            </button>
          </div>
        </div>
      )}
    </section>
  )
}

// Duyệt (số mặc định = số khai; giảm thì bắt buộc lý do – quyết định 3) hoặc từ chối (lý do bắt buộc)
function XetKhoan({
  k,
  dangGui,
  onDuyet,
  onTuChoi,
  onThoi,
}: {
  k: KhoanChiQt
  dangGui: boolean
  onDuyet: (so: number, lyDo: string) => Promise<boolean>
  onTuChoi: (lyDo: string) => Promise<boolean>
  onThoi: () => void
}) {
  const [so, setSo] = useState(String(k.so_tien_duyet ?? k.so_tien_khai))
  const [lyDo, setLyDo] = useState('')
  const canLyDo = Number(so) !== k.so_tien_khai
  return (
    <tr>
      <td>{TEN_LOAI_CHI[k.loai]}</td>
      <td>{k.ghi_chu}</td>
      <td>{dong(k.so_tien_khai)}</td>
      <td>
        <input
          type="number"
          min={1}
          max={k.so_tien_khai}
          step={1}
          aria-label="Số duyệt"
          value={so}
          onChange={(e) => setSo(e.target.value)}
        />
      </td>
      <td colSpan={2}>
        <input
          aria-label="Lý do"
          placeholder={canLyDo ? 'Lý do điều chỉnh (bắt buộc)' : 'Lý do (bắt buộc khi từ chối)'}
          maxLength={300}
          value={lyDo}
          onChange={(e) => setLyDo(e.target.value)}
        />
      </td>
      <td className="hanh-dong">
        <button
          disabled={dangGui || !so || (canLyDo && !lyDo.trim())}
          onClick={() => void onDuyet(Number(so), lyDo.trim())}
        >
          Duyệt
        </button>
        <button
          className="phu"
          disabled={dangGui || !lyDo.trim()}
          onClick={() => void onTuChoi(lyDo.trim())}
        >
          Từ chối
        </button>
        <button className="phu" onClick={onThoi}>
          Thôi
        </button>
      </td>
    </tr>
  )
}

// Khối khóa sổ: lương tay khi kết thúc do sự cố (BR-68), cách xử lý chênh lệch theo dấu (BR-55)
function FormQuyetToan({
  bang,
  dangGui,
  onGui,
}: {
  bang: BangQuyetToan
  dangGui: boolean
  onGui: (vao: Parameters<typeof quyetToan>[1]) => Promise<unknown>
}) {
  const [hinhThuc, setHinhThuc] = useState<HinhThuc>('TIEN_MAT')
  const [luc, setLuc] = useState(bayGio())
  const [luong, setLuong] = useState(String(bang.luong_chot))
  const [lyDoLuong, setLyDoLuong] = useState('')
  const [luongPx, setLuongPx] = useState(String(bang.luong_phu_xe_chot ?? 0))
  const [lyDoPx, setLyDoPx] = useState('')
  const chenh = bang.chenh_lech_tam_ung
  const hoi = useXacNhan()
  const thieu =
    bang.so_cho_duyet > 0
      ? `Còn ${bang.so_cho_duyet} khoản chờ duyệt`
      : bang.can_luong_tay && (!luong || !lyDoLuong.trim())
        ? 'Nhập lương tài xế và lý do'
        : bang.can_luong_phu_xe_tay && (!luongPx || !lyDoPx.trim())
          ? 'Phụ xe rời giữa đường: nhập lương phụ xe thực trả và lý do'
          : chenh !== 0 && !luc
            ? 'Nhập thời điểm xử lý chênh lệch'
            : ''

  async function gui() {
    const cau =
      chenh > 0
        ? `Tài xế đã nộp lại ${dong(chenh)}`
        : chenh < 0
          ? `Công ty đã trả thêm ${dong(-chenh)}`
          : 'Không có chênh lệch tạm ứng'
    const hoiCau = `Quyết toán ${bang.ma_chuyen}? ${cau}. Sau đó không sửa được nữa.`
    if (!(await hoi(hoiCau, 'Quyết toán'))) return
    void onGui({
      xu_ly_chenh_lech: bang.xu_ly_goi_y,
      ...(chenh !== 0 && { hinh_thuc: hinhThuc, luc_xu_ly: new Date(luc).toISOString() }),
      ...(bang.can_luong_tay && { luong_tay: Number(luong), ly_do_luong_tay: lyDoLuong.trim() }),
      ...(bang.can_luong_phu_xe_tay && {
        luong_phu_xe_tay: Number(luongPx),
        ly_do_luong_phu_xe_tay: lyDoPx.trim(),
      }),
    })
  }

  return (
    <div className="o-nhap">
      {bang.can_luong_tay && (
        <>
          <label>
            Lương tài xế (đồng)
            <input
              type="number"
              min={0}
              step={1}
              value={luong}
              onChange={(e) => setLuong(e.target.value)}
            />
          </label>
          <label>
            Lý do lương nhập tay
            <input
              maxLength={300}
              value={lyDoLuong}
              onChange={(e) => setLyDoLuong(e.target.value)}
            />
          </label>
        </>
      )}
      {bang.can_luong_phu_xe_tay && (
        <>
          <label>
            Lương phụ xe thực trả (đồng)
            <input
              type="number"
              min={0}
              step={1}
              value={luongPx}
              onChange={(e) => setLuongPx(e.target.value)}
            />
          </label>
          <label>
            Lý do (phụ xe rời giữa đường)
            <input maxLength={300} value={lyDoPx} onChange={(e) => setLyDoPx(e.target.value)} />
          </label>
        </>
      )}
      {chenh !== 0 && (
        <>
          <p>
            <strong>{TEN_XU_LY[bang.xu_ly_goi_y]}</strong> {dong(Math.abs(chenh))}
          </p>
          <label>
            Hình thức
            <select value={hinhThuc} onChange={(e) => setHinhThuc(e.target.value as HinhThuc)}>
              {Object.entries(TEN_HINH_THUC).map(([ma, ten]) => (
                <option key={ma} value={ma}>
                  {ten}
                </option>
              ))}
            </select>
          </label>
          <label>
            Lúc xử lý
            <input
              type="datetime-local"
              value={luc}
              max={bayGio()}
              onChange={(e) => setLuc(e.target.value)}
            />
          </label>
        </>
      )}
      {thieu && <p className="ghi-chu">{thieu}</p>}
      <button disabled={dangGui || !!thieu} onClick={() => void gui()}>
        {dangGui ? 'Đang lưu…' : 'Quyết toán'}
      </button>
    </div>
  )
}

// D7 BR-100: tài xế không tự ghi được (mất điện thoại…): Kế toán / Quản lý nhập hộ kèm ảnh chứng từ
// và lý do; khoản vào chờ duyệt, người nhập không tự duyệt (máy chủ trả 403 BR-100)
function FormNhapHo({
  chuyenId,
  onDong,
  onXong,
}: {
  chuyenId: number
  onDong: () => void
  onXong: () => void
}) {
  const [loai, setLoai] = useState<LoaiChi>('CAU_DUONG')
  const [soTien, setSoTien] = useState('')
  const [soLit, setSoLit] = useState('')
  const [ghiChu, setGhiChu] = useState('')
  const [lyDo, setLyDo] = useState('')
  const [anh, setAnh] = useState<File[]>([])
  const [loi, setLoi] = useState('')
  const [dangGui, setDangGui] = useState(false)

  async function gui(e: FormEvent) {
    e.preventDefault()
    if (!anh.length) return setLoi('Cần ít nhất 1 ảnh chứng từ')
    if (!lyDo.trim()) return setLoi('Cần ghi lý do nhập hộ')
    setLoi('')
    setDangGui(true)
    try {
      await nhapChiPhiHo(chuyenId, {
        loai,
        so_tien: Number(soTien),
        so_lit: loai === 'DAU' ? soLit : undefined,
        ghi_chu: ghiChu.trim(),
        ly_do: lyDo.trim(),
        anh: await Promise.all(anh.map(nenAnh)),
      })
      onXong()
    } catch (err) {
      setLoi(err instanceof LoiApi ? err.message : 'Không lưu được, vui lòng thử lại')
    } finally {
      setDangGui(false)
    }
  }

  return (
    <div className="nen-mo" onClick={onDong}>
      <form className="hop-thoai" onSubmit={gui} onClick={(e) => e.stopPropagation()}>
        <h2>Nhập chi phí hộ tài xế</h2>
        <p className="ghi-chu">
          Khoản vào hàng chờ duyệt; người khác phải duyệt, bạn không tự duyệt.
        </p>
        <label>
          Loại
          <select value={loai} onChange={(e) => setLoai(e.target.value as LoaiChi)}>
            {Object.entries(TEN_LOAI_CHI).map(([k, ten]) => (
              <option key={k} value={k}>
                {ten}
              </option>
            ))}
          </select>
        </label>
        <label>
          Số tiền (đ)
          <input
            required
            type="number"
            min={1}
            value={soTien}
            onChange={(e) => setSoTien(e.target.value)}
          />
        </label>
        {loai === 'DAU' && (
          <label>
            Số lít
            <input
              required
              type="number"
              min={0.01}
              step={0.01}
              value={soLit}
              onChange={(e) => setSoLit(e.target.value)}
            />
          </label>
        )}
        <label>
          Ghi chú
          <input
            required
            maxLength={500}
            value={ghiChu}
            onChange={(e) => setGhiChu(e.target.value)}
          />
        </label>
        <label>
          Lý do nhập hộ
          <input required maxLength={300} value={lyDo} onChange={(e) => setLyDo(e.target.value)} />
        </label>
        <ChonTep
          nhan="Ảnh chứng từ"
          accept="image/jpeg,image/png"
          multiple
          onChange={(e) => setAnh([...(e.target.files ?? [])])}
        />
        {loi && (
          <p role="alert" className="loi">
            {loi}
          </p>
        )}
        <div className="nut">
          <button type="button" className="phu" disabled={dangGui} onClick={onDong}>
            Thôi
          </button>
          <button disabled={dangGui}>{dangGui ? 'Đang lưu…' : 'Nhập hộ'}</button>
        </div>
      </form>
    </div>
  )
}
