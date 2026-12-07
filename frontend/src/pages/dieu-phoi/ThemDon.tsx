import { useEffect, useRef, useState } from 'react'
import {
  chiTietChuyen,
  goDonThem,
  goiYThem,
  khongThem,
  themDon,
  type ChuyenChiTiet,
  type GoiYDon,
  type GoiYThem,
} from '../../api/chuyen'
import { kemMaBr, LoiApi } from '../../api/goi'

const gio = (iso: string) =>
  new Date(iso).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })
const ngayGio = (iso: string) =>
  new Date(iso).toLocaleString('vi-VN', {
    hour: '2-digit',
    minute: '2-digit',
    day: '2-digit',
    month: '2-digit',
  })
const so = (s: string) => Number(s).toLocaleString('vi-VN')

const loiCua = (e: unknown) =>
  e instanceof LoiApi ? kemMaBr(e.message, e.ma) : 'Không gửi được, kiểm tra mạng rồi thử lại'

// Story D3 (Điều phối): điểm dừng (tới / rời, trễ BR-73), tải hiện tại (BR-97) và thêm đơn khi xe đang ở kho
// (BR-79…82): gợi ý, "Không thêm" (BR-80), lý do khi có cảnh báo trễ, gỡ đơn thêm chưa lấy (BR-99)
export default function KhoiThemDon({
  c,
  onDoi,
}: {
  c: ChuyenChiTiet
  onDoi: (c: ChuyenChiTiet) => void
}) {
  const [g, setG] = useState<GoiYThem | null>(null)
  const [loi, setLoi] = useState('')
  const [dangGui, setDangGui] = useState(false)
  const [hoiLyDo, setHoiLyDo] = useState<{ don: GoiYDon; ly_do: string } | null>(null)
  const [lanTai, setLanTai] = useState(0)
  // Giữ onDoi mới nhất cho bộ hẹn giờ mà không đưa vào phụ thuộc (đổi hàm thì không dựng lại hẹn giờ)
  const doi = useRef(onDoi)
  useEffect(() => {
    doi.current = onDoi
  })

  useEffect(() => {
    let bo = false
    const tai = () =>
      goiYThem(c.id)
        .then((r) => !bo && setG(r))
        .catch((e) => !bo && setLoi(loiCua(e)))
    tai()
    // BR-80: xe chỉ chờ 10′, khối phải tự thấy tài xế giao xong / rời kho mà không cần tải lại trang; danh sách
    // điểm dừng (giờ tới / rời, trễ) lấy từ chi tiết chuyến nên tải lại cùng lúc (review #133)
    const hen = setInterval(() => {
      tai()
      chiTietChuyen(c.id)
        .then((r) => !bo && doi.current(r))
        .catch(() => {}) // lỗi mạng thoáng qua: giữ số cũ, lượt sau tải lại
    }, 15_000)
    return () => {
      bo = true
      clearInterval(hen)
    }
  }, [c.id, lanTai])

  async function lam(viec: () => Promise<ChuyenChiTiet>) {
    setLoi('')
    setDangGui(true)
    try {
      onDoi(await viec())
      setHoiLyDo(null)
    } catch (e) {
      setLoi(loiCua(e))
    } finally {
      setDangGui(false)
      setLanTai((n) => n + 1) // gợi ý đổi theo tải mới
    }
  }

  const t = c.tai_hien_tai
  return (
    <section className="kinh ct-khoi them-don">
      <h2>
        Kho và thêm đơn
        <em>
          {g?.kho ? `Xe ở kho ${g.kho}${g.dang_o_kho ? '' : ' (chưa bấm tới)'}` : 'Xe giữa hai kho'}
        </em>
      </h2>
      {!!c.diem_dung?.length && (
        <ol className="lt">
          {c.diem_dung.map((p) => (
            <li key={p.nut_id} className={p.roi_luc ? 'xong' : p.toi_luc ? 'toi' : undefined}>
              <i aria-hidden="true" />
              <div>
                <strong>Kho {p.nut}</strong>
                <small>
                  {p.toi_luc ? `Tới ${gio(p.toi_luc)}` : `Dự kiến tới ${gio(p.gio_toi_moi)}`}
                  {p.roi_luc && ` · rời ${gio(p.roi_luc)}`}
                  {p.tre_phut !== null && p.tre_phut > 0 && (
                    <span className={p.tre ? 'ct-tre' : undefined}> · trễ {p.tre_phut}′</span>
                  )}
                </small>
              </div>
            </li>
          ))}
        </ol>
      )}
      {t && (
        <p className="ghi-chu">
          Trên xe {so(t.tren_xe_kg)} kg · {so(t.tren_xe_m3)} m³ · Giữ chỗ {so(t.giu_cho_kg)} kg ·
          Còn nhận {so(t.con_nhan_kg)} kg · {so(t.con_nhan_m3)} m³
        </p>
      )}
      {g?.cho_toi && (
        <div role="status" className="canh-bao">
          <p>Tài xế đang chờ Điều phối xét thêm đơn, tự rời được lúc {gio(g.cho_toi)} (BR-80).</p>
          <button
            type="button"
            className="phu"
            disabled={dangGui}
            onClick={() => lam(() => khongThem(c.id))}
          >
            Không thêm
          </button>
        </div>
      )}
      {!!g?.giao_cho.length && (
        <p className="ghi-chu">
          Kho còn đơn giao chưa xử lý ({g.giao_cho.join(', ')}): đơn lấy ở kho này chỉ xem trước,
          giao xong mới thêm (BR-80).
        </p>
      )}
      {g?.khong_nen_ghe && (
        <p className="canh-bao">Xe gần đầy, không nên ghé thêm (trống dưới mức cấu hình, BR-82).</p>
      )}
      {loi && (
        <p role="alert" className="loi">
          {loi}
        </p>
      )}
      {g?.kho && (
        <table>
          <thead>
            <tr>
              <th>Mã đơn</th>
              <th>Kho lấy → kho nhận</th>
              <th className="so">Hàng</th>
              <th>Hạn giao</th>
              <th className="so">Cước thêm (đ)</th>
              <th>Ảnh hưởng</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {g.don.map((x) => (
              <tr key={x.don_id}>
                <td className="ma-don">{x.ma_don}</td>
                <td>
                  {x.kho_lay} → {x.kho_nhan}
                  {x.them_diem_dung && <small> · thêm điểm dừng</small>}
                </td>
                <td className="so lien">
                  {so(x.kg)} kg, {so(x.m3)} m³
                </td>
                <td className="lien">{ngayGio(x.han_giao)}</td>
                <td className="so">{x.cuoc_them.toLocaleString('vi-VN')}</td>
                <td>
                  {x.tre_them_phut > 0 ? `Kho cuối +${x.tre_them_phut}′` : 'Không lùi giờ'}
                  {x.canh_bao.map((cb) => (
                    <div key={cb} className="ct-tre">
                      {cb}
                    </div>
                  ))}
                </td>
                <td>
                  {hoiLyDo?.don.don_id === x.don_id ? (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault()
                        lam(() => themDon(c.id, x.don_id, hoiLyDo.ly_do))
                      }}
                    >
                      <label>
                        Lý do ghé
                        <input
                          required
                          autoFocus
                          maxLength={300}
                          value={hoiLyDo.ly_do}
                          onChange={(e) => setHoiLyDo({ don: x, ly_do: e.target.value })}
                        />
                      </label>
                      <button disabled={dangGui || !hoiLyDo.ly_do.trim()}>Thêm</button>
                      <button type="button" className="phu" onClick={() => setHoiLyDo(null)}>
                        Thôi
                      </button>
                    </form>
                  ) : (
                    <button
                      type="button"
                      disabled={dangGui || x.chi_xem}
                      title={x.chi_xem ? 'Giao xong ở kho này mới thêm được' : undefined}
                      onClick={() =>
                        x.canh_bao.length
                          ? setHoiLyDo({ don: x, ly_do: '' })
                          : lam(() => themDon(c.id, x.don_id))
                      }
                    >
                      Thêm
                    </button>
                  )}
                </td>
              </tr>
            ))}
            {g.don.length === 0 && (
              <tr>
                <td colSpan={7} className="trong">
                  Không có đơn thêm được (hết chỗ, hoặc không có đơn chờ ghép hợp lộ trình)
                </td>
              </tr>
            )}
          </tbody>
        </table>
      )}
      {!!g?.don_them.length && (
        <div>
          <strong>Đơn đã thêm khi đang chạy</strong>
          <ul>
            {g.don_them.map((d) => (
              <li key={d.don_id}>
                <span className="ma-don">{d.ma_don}</span>
                {d.trang_thai === 'DA_GHEP' ? (
                  <button
                    type="button"
                    className="phu"
                    disabled={dangGui}
                    onClick={() => lam(() => goDonThem(c.id, d.don_id))}
                  >
                    Gỡ
                  </button>
                ) : (
                  <small> · đã lấy, không gỡ được</small>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
