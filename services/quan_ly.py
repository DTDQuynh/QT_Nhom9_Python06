from datetime import datetime, timedelta
import hashlib
from models.ban import BanThuong, BanVIP
from models.khach_hang import KhachHang
from models.phieu_dat import PhieuDatBan
from models.nguoi_dung import NguoiDung
from services.io_ban import load_ban_json, save_ban_json
from services.io_khach_phieu import (
    load_khach_json,
    save_khach_json,
    load_phieu_json,
    save_phieu_json,
    load_users_json,
    save_users_json,
)

DANH_SACH_NGAY_LE = {
    "01/01", "14/02", "08/03", "30/04", "01/05", "02/09", "20/10", "24/12"
}
TY_LE_COC_MAC_DINH = 0.20
THOI_GIAN_KHOA_TAM_PHUT = 20
THOI_LUONG_LUOT_PHUT = 90
THOI_GIAN_DEM_PHUT = 15
CHECKIN_SOM_TOI_DA_PHUT = 30
TRE_CANH_BAO_PHUT = 15
TRE_NO_SHOW_PHUT = 30
TIEN_TO_MAT_KHAU = "sha256$"


def bam_mat_khau(mat_khau):
    ma_bam = hashlib.sha256(mat_khau.encode("utf-8")).hexdigest()
    return TIEN_TO_MAT_KHAU + ma_bam


class QuanLyDatBan:
    def __init__(self):
        self.ds_ban = []
        self.ds_khach = []
        self.ds_phieu = []
        self.ds_users = []
        self.load_tat_ca_du_lieu()

    # 1. ĐỌC VÀ LƯU DỮ LIỆU ĐỒNG BỘ JSON
    def load_tat_ca_du_lieu(self):
        self.ds_ban = load_ban_json()
        self.ds_khach = load_khach_json()
        self.ds_phieu = load_phieu_json()
        self.ds_users = load_users_json()
        for p in self.ds_phieu:
            ban_goc = self.tim_ban_theo_ma(p.ban.ma_ban)
            if ban_goc:
                p.ban = ban_goc
            kh_goc = self.tim_khach_theo_sdt(p.khach_hang.sdt)
            if kh_goc:
                p.khach_hang = kh_goc
        self.dong_bo_tat_ca_ban()

    def luu_tat_ca_du_lieu(self):
        save_ban_json(self.ds_ban)
        save_khach_json(self.ds_khach)
        save_phieu_json(self.ds_phieu)
        save_users_json(self.ds_users)

    # 2. XỬ LÝ ĐĂNG NHẬP & TÀI KHOẢN
    def dang_nhap(self, ten_dang_nhap, mat_khau):
        for u in self.ds_users:
            if u.ten_dang_nhap != ten_dang_nhap:
                continue
            if u.mat_khau == bam_mat_khau(mat_khau):
                return u
            # Tài khoản cũ lưu mật khẩu thô: đối chiếu rồi nâng cấp sang dạng băm
            if (
                not u.mat_khau.startswith(TIEN_TO_MAT_KHAU)
                and u.mat_khau == mat_khau
            ):
                u.mat_khau = bam_mat_khau(mat_khau)
                self.luu_tat_ca_du_lieu()
                return u
        return None

    def tao_tai_khoan(self, ten_dang_nhap, mat_khau, vai_tro="LeTan"):
        for u in self.ds_users:
            if u.ten_dang_nhap == ten_dang_nhap.strip():
                raise ValueError(f"Tên đăng nhập '{ten_dang_nhap}' đã tồn tại!")

        nguoi_dung_moi = NguoiDung(ten_dang_nhap, mat_khau, vai_tro)
        nguoi_dung_moi.mat_khau = bam_mat_khau(nguoi_dung_moi.mat_khau)
        self.ds_users.append(nguoi_dung_moi)
        self.luu_tat_ca_du_lieu()
        return nguoi_dung_moi

    def doi_mat_khau(self, ten_dang_nhap, mat_khau_cu, mat_khau_moi):
        for u in self.ds_users:
            if u.ten_dang_nhap == ten_dang_nhap:
                dung_mat_khau_cu = u.mat_khau == bam_mat_khau(mat_khau_cu) or (
                    not u.mat_khau.startswith(TIEN_TO_MAT_KHAU)
                    and u.mat_khau == mat_khau_cu
                )
                if not dung_mat_khau_cu:
                    raise ValueError("Mật khẩu hiện tại không chính xác!")
                if len(str(mat_khau_moi).strip()) < 6:
                    raise ValueError("Mật khẩu mới phải có ít nhất 6 ký tự!")
                u.mat_khau = bam_mat_khau(str(mat_khau_moi).strip())
                self.luu_tat_ca_du_lieu()
                return True
        raise ValueError("Không tìm thấy tài khoản người dùng!")

    def cap_nhat_tai_khoan(self, ten_dang_nhap_cu, ten_dang_nhap_moi, mat_khau_moi="", vai_tro_moi=None):
        ten_cu = str(ten_dang_nhap_cu).strip()
        ten_moi = str(ten_dang_nhap_moi).strip()

        if not ten_moi:
            raise ValueError("Tên đăng nhập không được để trống!")

        user_can_sua = next((u for u in self.ds_users if u.ten_dang_nhap == ten_cu), None)
        if not user_can_sua:
            raise ValueError(f"Không tìm thấy tài khoản '{ten_cu}'!")

        if ten_moi != ten_cu:
            if any(u.ten_dang_nhap == ten_moi for u in self.ds_users):
                raise ValueError(f"Tên đăng nhập '{ten_moi}' đã tồn tại!")

        if vai_tro_moi:
            vai_tro_moi = str(vai_tro_moi).strip()
            if vai_tro_moi not in NguoiDung.VAI_TRO_HOP_LE:
                raise ValueError("Vai trò không hợp lệ!")
            if user_can_sua.vai_tro == "QuanLy" and vai_tro_moi != "QuanLy":
                so_quan_ly = sum(1 for u in self.ds_users if u.vai_tro == "QuanLy")
                if so_quan_ly <= 1:
                    raise ValueError("Hệ thống phải có ít nhất 1 tài khoản Quản lý!")
            user_can_sua.vai_tro = vai_tro_moi

        user_can_sua.ten_dang_nhap = ten_moi
        if user_can_sua.ho_ten == ten_cu:
            user_can_sua.ho_ten = ten_moi

        mk_moi_str = str(mat_khau_moi).strip()
        if mk_moi_str:
            if len(mk_moi_str) < 6:
                raise ValueError("Mật khẩu mới phải có ít nhất 6 ký tự!")
            user_can_sua.mat_khau = bam_mat_khau(mk_moi_str)

        self.luu_tat_ca_du_lieu()
        return user_can_sua

    def xoa_tai_khoan(self, ten_dang_nhap, ten_dang_nhap_hien_tai=None):
        ten_xoa = str(ten_dang_nhap).strip()
        if ten_dang_nhap_hien_tai and ten_xoa == str(ten_dang_nhap_hien_tai).strip():
            raise ValueError("Không thể xóa tài khoản đang đăng nhập!")

        user_can_xoa = next((u for u in self.ds_users if u.ten_dang_nhap == ten_xoa), None)
        if not user_can_xoa:
            raise ValueError(f"Không tìm thấy tài khoản '{ten_xoa}'!")

        if user_can_xoa.vai_tro == "QuanLy":
            so_quan_ly = sum(1 for u in self.ds_users if u.vai_tro == "QuanLy")
            if so_quan_ly <= 1:
                raise ValueError("Không thể xóa tài khoản Quản lý duy nhất của hệ thống!")

        self.ds_users.remove(user_can_xoa)
        self.luu_tat_ca_du_lieu()
        return True

    # 3. QUẢN LÝ BÀN ĂN & TÌM KIẾM
    def tim_ban_theo_ma(self, ma_ban):
        ma_chuan = str(ma_ban).strip().lower()
        for b in self.ds_ban:
            if str(b.ma_ban).strip().lower() == ma_chuan:
                return b
        return None

    def tim_ban_trong(self):
        return [b for b in self.ds_ban if b.trang_thai == "Trong"]

    def cap_nhat_vi_tri_ban(self, ma_ban, x, y, khu_vuc):
        ban = self.tim_ban_theo_ma(ma_ban)
        if ban is None:
            raise ValueError(f"Không tìm thấy bàn '{ma_ban}'!")
        if not isinstance(x, int) or isinstance(x, bool) or x < 0:
            raise ValueError("Tọa độ x phải là số nguyên không âm!")
        if not isinstance(y, int) or isinstance(y, bool) or y < 0:
            raise ValueError("Tọa độ y phải là số nguyên không âm!")
        if khu_vuc not in ("Tầng 1", "Tầng 2", "Phòng VIP"):
            raise ValueError("Khu vực bàn không hợp lệ!")

        ban.x = x
        ban.y = y
        ban.khu_vuc = khu_vuc
        save_ban_json(self.ds_ban)
        return True

    def tim_phieu_theo_ma(self, ma_phieu):
        ma_chuan = str(ma_phieu).strip().lower()
        for p in self.ds_phieu:
            if str(p.ma_phieu).strip().lower() == ma_chuan:
                return p
        return None

    TRANG_THAI_PHIEU_HOAT_DONG = ("Cho coc", "Da dat", "Da xac nhan", "Dang phuc vu")

    def _ma_ban_cua_phieu(self, phieu):
        ds_ma = {str(phieu.ban.ma_ban).strip().lower()}
        for mb in getattr(phieu, "ds_ban_gop", []) or []:
            ds_ma.add(str(mb).strip().lower())
        return ds_ma

    def _phieu_hoat_dong_cua_ban(self, ma_ban):
        """Các phiếu còn hiệu lực (chưa hủy/thanh toán) của một bàn, sắp theo thời gian."""
        ma_chuan = str(ma_ban).strip().lower()
        ket_qua = []
        for p in self.ds_phieu:
            if getattr(p, "da_thanh_toan", False):
                continue
            tt = getattr(p, "trang_thai_phieu", getattr(p, "trang_thai", ""))
            if tt not in self.TRANG_THAI_PHIEU_HOAT_DONG:
                continue
            if ma_chuan in self._ma_ban_cua_phieu(p):
                ket_qua.append(p)

        def moc_thoi_gian(p):
            try:
                return datetime.strptime(f"{p.ngay_dat} {p.gio_dat}", "%d/%m/%Y %H:%M")
            except ValueError:
                return datetime.max

        ket_qua.sort(key=moc_thoi_gian)
        return ket_qua

    def dong_bo_trang_thai_ban(self, ban):
        """Suy trạng thái bàn từ toàn bộ phiếu của bàn đó (một bàn có thể có nhiều phiếu)."""
        if ban is None or ban.trang_thai == "Bao tri":
            return
        ds_phieu = self._phieu_hoat_dong_cua_ban(ban.ma_ban)

        if any(
            getattr(p, "trang_thai_phieu", "") == "Dang phuc vu" for p in ds_phieu
        ):
            ban.trang_thai = "Dang phuc vu"
        elif ban.trang_thai in ("Dang don", "Cho thanh toan"):
            return
        elif ds_phieu:
            sap_toi = getattr(ds_phieu[0], "trang_thai_phieu", "")
            ban.trang_thai = "Cho coc" if sap_toi == "Cho coc" else "Da dat"
        else:
            ban.trang_thai = "Trong"

    def dong_bo_tat_ca_ban(self):
        for ban in self.ds_ban:
            self.dong_bo_trang_thai_ban(ban)

    def tong_tien_phieu(self, phieu):
        """Tổng hóa đơn của phiếu, tính cả giá các bàn được gộp thêm."""
        ds_ban_phu = [
            b for b in (
                self.tim_ban_theo_ma(ma)
                for ma in getattr(phieu, "ds_ban_gop", []) or []
            )
            if b is not None and b is not phieu.ban
        ]
        return float(phieu.tinh_tong_tien_phieu(ds_ban_phu))

    def ban_dang_ranh_luc(self, ma_ban, moc=None):
        """Bàn có thể dùng ngay tại thời điểm moc (không phục vụ/dọn/bảo trì, không trùng lịch)."""
        ban = self.tim_ban_theo_ma(ma_ban)
        if ban is None or ban.trang_thai in (
            "Bao tri", "Dang phuc vu", "Dang don", "Cho thanh toan"
        ):
            return False
        moc = moc or datetime.now()
        return not self.kiem_tra_trung_lich(
            ban.ma_ban, moc.strftime("%d/%m/%Y"), moc.strftime("%H:%M")
        )

    def kiem_tra_gio_dat_hop_le(self, ngay_dat, gio_dat):
        try:
            moc = datetime.strptime(f"{str(ngay_dat).strip()} {str(gio_dat).strip()}", "%d/%m/%Y %H:%M")
        except ValueError:
            raise ValueError(f"Định dạng ngày/giờ không hợp lệ: '{ngay_dat} {gio_dat}'.")
        if moc <= datetime.now():
            raise ValueError("Thời điểm đặt bàn phải ở tương lai!")
        gio_mo = datetime.strptime(PhieuDatBan.GIO_MO_CUA, "%H:%M").time()
        gio_dong = datetime.strptime(PhieuDatBan.GIO_DONG_CUA, "%H:%M").time()
        if not (gio_mo <= moc.time() <= gio_dong):
            raise ValueError(
                f"Giờ đặt phải trong giờ mở cửa ({PhieuDatBan.GIO_MO_CUA}–{PhieuDatBan.GIO_DONG_CUA})!"
            )

    def _cap_nhat_trang_thai_cum_ban(self, phieu):
        self.dong_bo_trang_thai_ban(phieu.ban)
        for ma_ban_phu in getattr(phieu, "ds_ban_gop", []) or []:
            self.dong_bo_trang_thai_ban(self.tim_ban_theo_ma(ma_ban_phu))

    # 4. QUẢN LÝ KHÁCH HÀNG
    def tim_khach_theo_sdt(self, sdt):
        sdt_chuan = str(sdt).strip()
        for k in self.ds_khach:
            if str(k.sdt).strip() == sdt_chuan:
                return k
        return None

    def them_khach_hang_moi(self, ma_kh, ten_kh, sdt, email=""):
        kh_cu = self.tim_khach_theo_sdt(sdt)
        if kh_cu:
            return kh_cu
        kh_moi = KhachHang(ma_kh, ten_kh, sdt, email)
        self.ds_khach.append(kh_moi)
        save_khach_json(self.ds_khach)
        return kh_moi

    # 5. KIỂM TRA TRÙNG LỊCH (INTERVAL OVERLAP)
    def kiem_tra_trung_lich(self, ma_ban, ngay_dat, gio_dat, ma_phieu_bo_qua=None, turn_time=THOI_LUONG_LUOT_PHUT, buffer_time=THOI_GIAN_DEM_PHUT):
        ma_ban_chuan = str(ma_ban).strip().lower()
        ngay_chuan = str(ngay_dat).strip()
        gio_chuan = str(gio_dat).strip()

        try:
            start_moi = datetime.strptime(f"{ngay_chuan} {gio_chuan}", "%d/%m/%Y %H:%M")
            end_moi = start_moi + timedelta(minutes=turn_time + buffer_time)
        except ValueError:
            raise ValueError(f"Định dạng ngày/giờ không hợp lệ: '{ngay_dat} {gio_dat}'. Yêu cầu dạng 'DD/MM/YYYY HH:MM'")

        for p in self.ds_phieu:
            if ma_phieu_bo_qua and p.ma_phieu == ma_phieu_bo_qua:
                continue

            ds_ma_ban_cua_phieu = {str(p.ban.ma_ban).strip().lower()}
            for mb in getattr(p, "ds_ban_gop", []):
                ds_ma_ban_cua_phieu.add(str(mb).strip().lower())
            if ma_ban_chuan not in ds_ma_ban_cua_phieu:
                continue

            if str(p.ngay_dat).strip() != ngay_chuan:
                continue
            if getattr(p, 'da_thanh_toan', False) or getattr(p, 'trang_thai', '') in ["Da thanh toan", "Hoan tat", "Da huy", "Bung keo", "Huy/No-show"]:
                continue

            try:
                start_cu = datetime.strptime(f"{str(p.ngay_dat).strip()} {str(p.gio_dat).strip()}", "%d/%m/%Y %H:%M")
                end_cu = start_cu + timedelta(minutes=turn_time + buffer_time)

                if max(start_moi, start_cu) < min(end_moi, end_cu):
                    return True
            except ValueError:
                continue

        return False

    # 6. PHÂN LUỒNG CỌC TỰ ĐỘNG
    def kiem_tra_dieu_kien_coc(self, so_khach, ban, ngay_dat, khach_hang=None):
        if so_khach > 8:
            return True

        loai_ban = getattr(ban, 'loai_ban', '')
        khu_vuc = getattr(ban, 'khu_vuc', '')
        if loai_ban in ["BanVIP", "VIP"] or ban.__class__.__name__ == "BanVIP" or khu_vuc == "Phòng VIP":
            return True

        ngay_thang_str = ngay_dat.strip()[:5] if isinstance(ngay_dat, str) else ""
        if ngay_thang_str in DANH_SACH_NGAY_LE:
            return True

        if khach_hang and getattr(khach_hang, 'no_show_flag', False):
            return True

        return False

    def tinh_coc_va_han_thanh_toan(self, ban, ds_mon_dat_truoc=None, thoi_gian_tao=None):
        if ds_mon_dat_truoc is None:
            ds_mon_dat_truoc = []

        don_gia_ban = float(getattr(ban, 'don_gia_ban', 0) or 0)
        phu_phi_vip = float(getattr(ban, 'phu_phi', 0) or 0)
        tong_tien_mon = sum(
            float(item.get('don_gia', item.get('gia', 0)) or 0) * int(item.get('so_luong', 1) or 1)
            for item in ds_mon_dat_truoc
        )

        tong_du_kien = don_gia_ban + phu_phi_vip + tong_tien_mon
        tien_coc = int(round(tong_du_kien * TY_LE_COC_MAC_DINH, -3))

        moc_hien_tai = thoi_gian_tao if thoi_gian_tao else datetime.now()
        han_thanh_toan_dt = moc_hien_tai + timedelta(minutes=THOI_GIAN_KHOA_TAM_PHUT)

        return {
            "tong_du_kien": tong_du_kien,
            "tien_coc": tien_coc,
            "han_thanh_toan": han_thanh_toan_dt.strftime("%Y-%m-%d %H:%M:%S")
        }

    # 7. NGHIỆP VỤ ĐẶT BÀN, BẮT CỌC & XỬ LÝ VÒNG ĐỜI BÀN
    def dat_ban_moi(self, ma_phieu, ten_kh, sdt, email, ma_ban, ngay_dat, gio_dat, so_khach=2, ds_mon_dat=None):
        ban = self.tim_ban_theo_ma(ma_ban)
        if not ban:
            raise ValueError(f"Không tìm thấy bàn có mã '{ma_ban}'!")
        if ban.trang_thai == "Bao tri":
            raise ValueError(f"Bàn '{ma_ban}' hiện đang '{ban.trang_thai}', không thể đặt!")
        self.kiem_tra_gio_dat_hop_le(ngay_dat, gio_dat)
        if self.kiem_tra_trung_lich(ma_ban, ngay_dat, gio_dat):
            raise ValueError(f"Bàn '{ma_ban}' đã có người đặt vào khung giờ {gio_dat} ngày {ngay_dat}!")

        khach = self.tim_khach_theo_sdt(sdt)
        if not khach:
            ds_so = [
                int(k.ma_kh[2:])
                for k in self.ds_khach
                if k.ma_kh.startswith("KH") and k.ma_kh[2:].isdigit()
            ]
            ma_kh_moi = f"KH{max(ds_so or [0]) + 1:02d}"
            khach = self.them_khach_hang_moi(ma_kh_moi, ten_kh, sdt, email)

        can_coc = self.kiem_tra_dieu_kien_coc(so_khach, ban, ngay_dat, khach)
        if can_coc:
            thong_tin = self.tinh_coc_va_han_thanh_toan(ban, ds_mon_dat)
            tien_coc = thong_tin["tien_coc"]
            han_thanh_toan = thong_tin["han_thanh_toan"]
            trang_thai_phieu = "Cho coc"
        else:
            tien_coc = 0.0
            han_thanh_toan = None
            trang_thai_phieu = "Da dat"

        phieu = PhieuDatBan(
            ma_phieu, khach, ban, ngay_dat, gio_dat,
            ds_mon_dat=ds_mon_dat or [],
            tien_coc=tien_coc,
            trang_thai_phieu=trang_thai_phieu,
            so_khach=so_khach,
            han_thanh_toan=han_thanh_toan
        )
        self.ds_phieu.append(phieu)
        self._cap_nhat_trang_thai_cum_ban(phieu)
        self.luu_tat_ca_du_lieu()
        return phieu

    def xac_nhan_da_coc(self, ma_phieu, so_tien_nhan):
        phieu = self.tim_phieu_theo_ma(ma_phieu)
        if not phieu:
            raise ValueError(f"Không tìm thấy phiếu '{ma_phieu}'!")
        if float(so_tien_nhan) <= 0:
            raise ValueError("Số tiền cọc nhận được phải lớn hơn 0!")
        if getattr(phieu, "trang_thai_phieu", "") != "Cho coc":
            raise ValueError(f"Phiếu '{ma_phieu}' không ở trạng thái chờ cọc!")
        tien_coc_yeu_cau = float(getattr(phieu, "tien_coc", 0) or 0)
        if float(so_tien_nhan) < tien_coc_yeu_cau:
            raise ValueError(
                f"Số tiền nhận ({float(so_tien_nhan):,.0f}đ) chưa đủ tiền cọc yêu cầu "
                f"({tien_coc_yeu_cau:,.0f}đ)!"
            )
        phieu.tien_coc = float(so_tien_nhan)
        setattr(phieu, 'trang_thai_phieu', 'Da dat')
        setattr(phieu, 'trang_thai', 'Da dat')
        setattr(phieu, 'han_thanh_toan', None)
        self._cap_nhat_trang_thai_cum_ban(phieu)

        self.luu_tat_ca_du_lieu()
        return True

    def xac_nhan_don_xong(self, ma_ban):
        ban = self.tim_ban_theo_ma(ma_ban)
        if not ban:
            raise ValueError(f"Không tìm thấy bàn '{ma_ban}'!")
        ban.trang_thai = "Trong"
        self.dong_bo_trang_thai_ban(ban)
        self.luu_tat_ca_du_lieu()
        return True

    def gia_han_giu_cho_coc(self, ma_phieu, so_phut_them=15):
        """Kéo dài hạn nộp cọc của phiếu chờ cọc (không đổi giờ hẹn)."""
        phieu = self.tim_phieu_theo_ma(ma_phieu)
        if not phieu:
            raise ValueError(f"Không tìm thấy phiếu '{ma_phieu}'!")
        if getattr(phieu, "trang_thai_phieu", "") != "Cho coc":
            raise ValueError("Chỉ gia hạn giữ chỗ cho phiếu đang chờ cọc!")
        if int(so_phut_them) <= 0:
            raise ValueError("Số phút gia hạn phải lớn hơn 0!")

        han_cu = self._doc_han_thanh_toan(phieu.han_thanh_toan) or datetime.now()
        han_moi = max(han_cu, datetime.now()) + timedelta(minutes=int(so_phut_them))
        phieu.han_thanh_toan = han_moi.strftime("%Y-%m-%d %H:%M:%S")
        self.luu_tat_ca_du_lieu()
        return True

    @staticmethod
    def _doc_han_thanh_toan(han_str):
        if not han_str:
            return None
        for dinh_dang in ("%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"):
            try:
                return datetime.strptime(str(han_str).strip(), dinh_dang)
            except ValueError:
                continue
        return None

    def xu_ly_tu_dong_het_han(self):
        """Tự hủy phiếu quá hạn nộp cọc và đánh dấu no-show phiếu trễ quá hạn. Trả về True nếu có thay đổi."""
        bay_gio = datetime.now()
        co_thay_doi = False

        for p in list(self.ds_phieu):
            if getattr(p, "trang_thai_phieu", "") != "Cho coc":
                continue
            han = self._doc_han_thanh_toan(getattr(p, "han_thanh_toan", None))
            if han is not None and han <= bay_gio:
                self.huy_phieu_dat(p.ma_phieu, la_no_show=False)
                co_thay_doi = True

        ket_qua = self.kiem_tra_tre_gio_va_no_show(
            bay_gio.strftime("%d/%m/%Y"), bay_gio.strftime("%H:%M")
        )
        return co_thay_doi or bool(ket_qua["no_show"])

    def gia_han_gio_hen(self, ma_phieu, so_phut_them=15):
        phieu = self.tim_phieu_theo_ma(ma_phieu)
        if not phieu:
            raise ValueError(f"Không tìm thấy phiếu '{ma_phieu}'!")
        if int(so_phut_them) <= 0:
            raise ValueError("Số phút gia hạn phải lớn hơn 0!")

        try:
            moc_cu = datetime.strptime(f"{phieu.ngay_dat.strip()} {phieu.gio_dat.strip()}", "%d/%m/%Y %H:%M")
        except ValueError:
            raise ValueError("Định dạng ngày/giờ hiện tại của phiếu không hợp lệ!")

        moc_moi = moc_cu + timedelta(minutes=int(so_phut_them))
        ngay_moi = moc_moi.strftime("%d/%m/%Y")
        gio_moi = moc_moi.strftime("%H:%M")

        if self.kiem_tra_trung_lich(phieu.ban.ma_ban, ngay_moi, gio_moi, ma_phieu_bo_qua=phieu.ma_phieu):
            raise ValueError(f"Không thể gia hạn thêm {so_phut_them} phút vì trùng lịch đặt kế tiếp của bàn {phieu.ban.ma_ban}!")

        phieu.ngay_dat = ngay_moi
        phieu.gio_dat = gio_moi
        self.luu_tat_ca_du_lieu()
        return True

    def gop_ban(self, ma_phieu_chinh, ma_phieu_phu):
        p_chinh = self.tim_phieu_theo_ma(ma_phieu_chinh)
        p_phu = self.tim_phieu_theo_ma(ma_phieu_phu)

        if not p_chinh or not p_phu:
            raise ValueError("Không tìm thấy một trong hai phiếu đặt!")
        if p_chinh.ma_phieu == p_phu.ma_phieu:
            raise ValueError("Không thể gộp cùng một phiếu đặt bàn!")
        for p in (p_chinh, p_phu):
            if getattr(p, "trang_thai_phieu", "") != "Dang phuc vu":
                raise ValueError(f"Phiếu '{p.ma_phieu}' phải đang phục vụ mới gộp được!")

        for mon_phu in getattr(p_phu, 'ds_mon_dat', []):
            da_co = next(
                (m for m in p_chinh.ds_mon_dat if m.get("ten_mon") == mon_phu.get("ten_mon")),
                None
            )
            if da_co:
                da_co["so_luong"] = da_co.get("so_luong", 1) + mon_phu.get("so_luong", 1)
                da_co["thanh_tien"] = da_co["so_luong"] * da_co.get("don_gia", 0.0)
            else:
                p_chinh.ds_mon_dat.append(dict(mon_phu))

        p_chinh.tien_coc += p_phu.tien_coc
        if hasattr(p_chinh, "so_khach") and hasattr(p_phu, "so_khach"):
            p_chinh.so_khach += p_phu.so_khach

        ds_gop = getattr(p_chinh, "ds_ban_gop", [])
        for ma in [p_phu.ban.ma_ban] + list(getattr(p_phu, "ds_ban_gop", []) or []):
            if ma != p_chinh.ban.ma_ban and ma not in ds_gop:
                ds_gop.append(ma)
        setattr(p_chinh, "ds_ban_gop", ds_gop)

        self.ds_phieu.remove(p_phu)
        self._cap_nhat_trang_thai_cum_ban(p_chinh)
        self.luu_tat_ca_du_lieu()
        return p_chinh

    def gop_them_ban_trong(self, ma_phieu, ma_ban_them):
        """Gộp thêm một bàn đang rảnh vào phiếu đang phục vụ."""
        phieu = self.tim_phieu_theo_ma(ma_phieu)
        ban = self.tim_ban_theo_ma(ma_ban_them)
        if not phieu or not ban:
            raise ValueError("Không tìm thấy phiếu hoặc bàn cần gộp!")
        if getattr(phieu, "trang_thai_phieu", "") != "Dang phuc vu":
            raise ValueError("Chỉ gộp thêm bàn cho phiếu đang phục vụ!")
        if ban.ma_ban in self._ma_ban_cua_phieu(phieu) or ban is phieu.ban:
            raise ValueError("Bàn đã thuộc phiếu này!")
        if not self.ban_dang_ranh_luc(ban.ma_ban):
            raise ValueError(f"Bàn '{ban.ma_ban}' không rảnh để gộp (đang dùng/đã có lịch)!")
        phieu.ds_ban_gop = list(getattr(phieu, "ds_ban_gop", []) or []) + [ban.ma_ban]
        self._cap_nhat_trang_thai_cum_ban(phieu)
        self.luu_tat_ca_du_lieu()
        return phieu

    def tach_ban(self, ma_phieu_goc, ds_mon_tach, ma_ban_moi, so_khach_tach=None):
        p_goc = self.tim_phieu_theo_ma(ma_phieu_goc)
        ban_moi = self.tim_ban_theo_ma(ma_ban_moi)
        if not p_goc or not ban_moi:
            raise ValueError("Dữ liệu phiếu gốc hoặc bàn mới không hợp lệ!")

        ds_gop = getattr(p_goc, "ds_ban_gop", [])
        la_ban_gop = ban_moi.ma_ban in ds_gop
        if not la_ban_gop and not self.ban_dang_ranh_luc(ban_moi.ma_ban):
            raise ValueError(f"Bàn '{ban_moi.ma_ban}' hiện đang '{ban_moi.trang_thai}' hoặc có lịch, không thể tách sang!")

        if not ds_mon_tach:
            raise ValueError("Danh sách món cần tách không được để trống!")

        if so_khach_tach is None:
            so_khach_tach = 1
        so_khach_tach = int(so_khach_tach)
        if so_khach_tach < 1 or so_khach_tach >= p_goc.so_khach:
            raise ValueError("Số khách tách phải từ 1 và nhỏ hơn số khách của phiếu gốc!")
        if so_khach_tach > ban_moi.so_ghe:
            raise ValueError(f"Bàn '{ban_moi.ma_ban}' chỉ có {ban_moi.so_ghe} chỗ!")

        ds_mon_moi_cho_phieu_tach = []
        for item_tach in ds_mon_tach:
            ten_mon = item_tach.get("ten_mon")
            sl_tach = int(item_tach.get("so_luong", 1))

            mon_goc = next((m for m in p_goc.ds_mon_dat if m.get("ten_mon") == ten_mon), None)
            if not mon_goc:
                raise ValueError(f"Món '{ten_mon}' không có trong phiếu gốc '{ma_phieu_goc}'!")
            if sl_tach <= 0 or sl_tach > mon_goc.get("so_luong", 1):
                raise ValueError(f"Số lượng tách của món '{ten_mon}' không hợp lệ!")

            don_gia = mon_goc.get("don_gia", 0.0)
            ds_mon_moi_cho_phieu_tach.append({
                "ma_mon": mon_goc.get("ma_mon", ""),
                "ten_mon": ten_mon,
                "don_gia": don_gia,
                "so_luong": sl_tach,
                "thanh_tien": don_gia * sl_tach
            })

            sl_con_lai = mon_goc.get("so_luong", 1) - sl_tach
            if sl_con_lai == 0:
                p_goc.ds_mon_dat.remove(mon_goc)
            else:
                mon_goc["so_luong"] = sl_con_lai
                mon_goc["thanh_tien"] = don_gia * sl_con_lai

        stt = 1
        while self.tim_phieu_theo_ma(f"{p_goc.ma_phieu}_T{stt}"):
            stt += 1
        ma_phieu_moi = f"{p_goc.ma_phieu}_T{stt}"

        p_moi = PhieuDatBan(ma_phieu_moi, p_goc.khach_hang, ban_moi, p_goc.ngay_dat, p_goc.gio_dat, ds_mon_moi_cho_phieu_tach, 0.0, so_khach=so_khach_tach)
        p_moi.trang_thai_phieu = "Dang phuc vu"
        p_goc.so_khach -= so_khach_tach

        if ban_moi.ma_ban in ds_gop:
            ds_gop.remove(ban_moi.ma_ban)

        self.ds_phieu.append(p_moi)
        self._cap_nhat_trang_thai_cum_ban(p_moi)
        self._cap_nhat_trang_thai_cum_ban(p_goc)
        self.luu_tat_ca_du_lieu()
        return p_goc, p_moi

    def xac_nhan_check_in(self, ma_phieu):
        phieu = self.tim_phieu_theo_ma(ma_phieu)

        if not phieu:
            raise ValueError(f"Không tìm thấy phiếu '{ma_phieu}'!")

        if getattr(phieu, "trang_thai_phieu", "") not in ("Da dat", "Da xac nhan"):
            raise ValueError(
                f"Phiếu '{phieu.ma_phieu}' hiện không ở trạng thái 'Da dat'!"
            )

        try:
            gio_hen = datetime.strptime(
                f"{phieu.ngay_dat} {phieu.gio_dat}", "%d/%m/%Y %H:%M"
            )
            if gio_hen - datetime.now() > timedelta(minutes=CHECKIN_SOM_TOI_DA_PHUT):
                raise ValueError(
                    f"Chưa đến giờ hẹn ({phieu.gio_dat} {phieu.ngay_dat}); "
                    f"chỉ check-in sớm tối đa {CHECKIN_SOM_TOI_DA_PHUT} phút!"
                )
        except ValueError as loi:
            if "Chưa đến giờ" in str(loi):
                raise

        for ma_ban in self._ma_ban_cua_phieu(phieu):
            for p_khac in self._phieu_hoat_dong_cua_ban(ma_ban):
                if p_khac is not phieu and p_khac.trang_thai_phieu == "Dang phuc vu":
                    raise ValueError(
                        f"Bàn '{ma_ban}' đang phục vụ phiếu '{p_khac.ma_phieu}', "
                        "chưa thể check-in phiếu này!"
                    )

        phieu.trang_thai = "Dang phuc vu"
        phieu.trang_thai_phieu = "Dang phuc vu"

        self._cap_nhat_trang_thai_cum_ban(phieu)

        self.luu_tat_ca_du_lieu()
        return True

    def cap_nhat_mon_an(self, ma_phieu, ds_mon_moi):
        phieu = self.tim_phieu_theo_ma(ma_phieu)
        if not phieu:
            raise ValueError(f"Không tìm thấy phiếu '{ma_phieu}'!")

        phieu.ds_mon_dat = ds_mon_moi
        self.luu_tat_ca_du_lieu()
        return True

    def huy_phieu_dat(self, ma_phieu, la_no_show=False):
        phieu = self.tim_phieu_theo_ma(ma_phieu)
        if not phieu:
            raise ValueError(f"Không tìm thấy phiếu '{ma_phieu}'!")

        trang_thai_huy = "Bung keo" if la_no_show else "Da huy"
        phieu.trang_thai = trang_thai_huy
        setattr(phieu, "trang_thai_phieu", trang_thai_huy)
        self._cap_nhat_trang_thai_cum_ban(phieu)
        if la_no_show:
            if hasattr(phieu.khach_hang, "cap_nhat_no_show"):
                phieu.khach_hang.cap_nhat_no_show()
            else:
                setattr(phieu.khach_hang, "no_show_flag", True)

        self.luu_tat_ca_du_lieu()
        return True

    def chuyen_ban(self, ma_phieu, ma_ban_moi):
        phieu = self.tim_phieu_theo_ma(ma_phieu)
        if not phieu:
            raise ValueError(f"Không tìm thấy phiếu '{ma_phieu}'!")

        ban_moi = self.tim_ban_theo_ma(ma_ban_moi)
        if not ban_moi:
            raise ValueError(f"Bàn mới '{ma_ban_moi}' không tồn tại!")
        if self.kiem_tra_trung_lich(ma_ban_moi, phieu.ngay_dat, phieu.gio_dat, ma_phieu_bo_qua=phieu.ma_phieu):
            raise ValueError(f"Bàn '{ma_ban_moi}' bị trùng lịch!")

        if ban_moi.trang_thai == "Bao tri":
            raise ValueError(f"Bàn '{ma_ban_moi}' đang bảo trì!")

        ban_cu = phieu.ban
        phieu.ban = ban_moi
        self.dong_bo_trang_thai_ban(ban_cu)
        self.dong_bo_trang_thai_ban(ban_moi)
        self.luu_tat_ca_du_lieu()
        return True

    def thanh_toan_phieu(self, ma_phieu, phuong_thuc_tt="Tien mat"):
        phieu = self.tim_phieu_theo_ma(ma_phieu)
        if not phieu:
            raise ValueError(f"Không tìm thấy phiếu '{ma_phieu}'!")

        if getattr(phieu, "trang_thai_phieu", "") != "Dang phuc vu":
            raise ValueError("Chỉ thanh toán được phiếu đang phục vụ!")

        tong_bill = self.tong_tien_phieu(phieu)
        coc = float(getattr(phieu, "tien_coc", 0.0) or 0.0)
        so_tien_con_tra = max(tong_bill - coc, 0.0)

        setattr(phieu, 'da_thanh_toan', True)
        setattr(phieu, 'phuong_thuc_tt', phuong_thuc_tt)
        phieu.trang_thai = "Da thanh toan"
        setattr(phieu, 'trang_thai_phieu', "Da thanh toan")
        # Bàn chuyển sang chờ dọn; nhân viên xác nhận dọn xong mới về Trống
        for ma in self._ma_ban_cua_phieu(phieu):
            ban = self.tim_ban_theo_ma(ma)
            if ban is not None and ban.trang_thai != "Bao tri":
                ban.trang_thai = "Dang don"
                self.dong_bo_trang_thai_ban(ban)

        if hasattr(phieu.khach_hang, "tich_luy_doanh_thu"):
            phieu.khach_hang.tich_luy_doanh_thu(tong_bill)
        if hasattr(phieu.khach_hang, "them_hoa_don"):
            phieu.khach_hang.them_hoa_don({
                "ma_phieu": phieu.ma_phieu,
                "ngay_dat": phieu.ngay_dat,
                "gio_dat": phieu.gio_dat,
                "ma_ban": phieu.ban.ma_ban,
                "tong_tien": tong_bill,
                "tien_coc": coc,
                "so_tien_con_tra": so_tien_con_tra,
                "phuong_thuc_tt": phuong_thuc_tt,
            })

        self.luu_tat_ca_du_lieu()
        return so_tien_con_tra

    def kiem_tra_tre_gio_va_no_show(self, ngay_hien_tai_str, gio_hien_tai_str):
        danh_sach_canh_bao = []
        danh_sach_no_show = []

        try:
            now_dt = datetime.strptime(
                f"{ngay_hien_tai_str} {gio_hien_tai_str}", "%d/%m/%Y %H:%M"
            )
        except ValueError:
            return {"canh_bao": [], "no_show": []}

        for p in self.ds_phieu:
            if getattr(p, "da_thanh_toan", False):
                continue

            if getattr(p, "trang_thai_phieu", "") != "Da dat":
                continue

            if True:
                try:
                    booking_dt = datetime.strptime(
                        f"{p.ngay_dat} {p.gio_dat}", "%d/%m/%Y %H:%M"
                    )
                    phut_tre = (
                        now_dt - booking_dt
                    ).total_seconds() / 60.0

                    if phut_tre >= TRE_NO_SHOW_PHUT:
                        p.trang_thai = "Bung keo"
                        p.trang_thai_phieu = "Bung keo"
                        self._cap_nhat_trang_thai_cum_ban(p)

                        if hasattr(p.khach_hang, "cap_nhat_no_show"):
                            p.khach_hang.cap_nhat_no_show()
                        else:
                            setattr(p.khach_hang, "no_show_flag", True)

                        danh_sach_no_show.append(p)

                    elif phut_tre >= TRE_CANH_BAO_PHUT:
                        danh_sach_canh_bao.append({
                            "phieu": p,
                            "phut_tre": int(phut_tre)
                        })

                except ValueError:
                    continue

        if danh_sach_no_show:
            self.luu_tat_ca_du_lieu()

        return {
            "canh_bao": danh_sach_canh_bao,
            "no_show": danh_sach_no_show
        }

    # 8. TÌM KIẾM & THỐNG KÊ DOANH THU (CHUẨN 7 TRẠNG THÁI)
    def tim_phieu_theo_sdt_khach(self, sdt):
        return [p for p in self.ds_phieu if p.khach_hang.sdt == sdt]

    def tim_phieu_theo_ngay(self, ngay_str):
        return [p for p in self.ds_phieu if p.ngay_dat == ngay_str]

    def thong_ke_ty_le_ban(self):
        tong_so_ban = len(self.ds_ban)
        dem = {
            "Trong": 0,
            "Cho coc": 0,
            "Da dat": 0,
            "Dang phuc vu": 0,
            "Cho thanh toan": 0,
            "Dang don": 0,
            "Bao tri": 0
        }
        if tong_so_ban == 0:
            return {"tong_so_ban": 0, "so_luong": dem, "ty_le_trong": 0, "ty_le_da_dat": 0}

        for b in self.ds_ban:
            tt = getattr(b, 'trang_thai', 'Trong')
            dem[tt] = dem.get(tt, 0) + 1

        return {
            "tong_so_ban": tong_so_ban,
            "so_luong": dem,
            "ty_le_trong": (dem["Trong"] / tong_so_ban) * 100,
            "ty_le_da_dat": (dem["Da dat"] / tong_so_ban) * 100
        }

    def thong_ke_doanh_thu(self, ds_phieu_loc=None):
        nguon_du_lieu = ds_phieu_loc if ds_phieu_loc is not None else self.ds_phieu

        doanh_thu_thuc_thu = 0.0
        tien_coc_dang_giu = 0.0
        tien_coc_phat_no_show = 0.0
        so_phieu_hoan_thanh = 0
        so_phieu_huy_no_show = 0

        for p in nguon_du_lieu:
            tt = getattr(p, "trang_thai", getattr(p, "trang_thai_phieu", ""))
            coc = float(getattr(p, "tien_coc", 0.0))

            if getattr(p, "da_thanh_toan", False) or tt in ("Da thanh toan", "Hoan tat"):
                doanh_thu_thuc_thu += self.tong_tien_phieu(p)
                so_phieu_hoan_thanh += 1
            elif tt in ("Da dat", "Da xac nhan", "Dang phuc vu"):
                tien_coc_dang_giu += coc
            elif tt in ("Da huy", "Bung keo", "Huy/No-show"):
                so_phieu_huy_no_show += 1
                if tt in ("Bung keo", "Huy/No-show"):
                    tien_coc_phat_no_show += coc

        tong_phieu = len(nguon_du_lieu)
        ty_le_huy = (so_phieu_huy_no_show / tong_phieu * 100) if tong_phieu > 0 else 0.0

        return {
            "tong_so_phieu": tong_phieu,
            "so_phieu_hoan_thanh": so_phieu_hoan_thanh,
            "so_phieu_huy_no_show": so_phieu_huy_no_show,
            "ty_le_huy": ty_le_huy,
            "doanh_thu_thuc_thu": doanh_thu_thuc_thu,
            "tien_coc_dang_giu": tien_coc_dang_giu,
            "tien_coc_phat_no_show": tien_coc_phat_no_show,
            "tong_tien_coc": tien_coc_dang_giu,
            "tong_gia_tri_phieu": doanh_thu_thuc_thu
        }

    def thong_ke_chi_tiet(self, ds_phieu_loc=None):
        nguon_du_lieu = ds_phieu_loc if ds_phieu_loc is not None else self.ds_phieu

        khung_gio = {
            "Sáng (08:00-11:00)": 0,
            "Trưa (11:00-14:00)": 0,
            "Chiều (14:00-17:00)": 0,
            "Tối (17:00-22:00)": 0
        }
        nguon_khach = {"Dat truoc": 0, "Walk-in": 0}
        ds_hoa_don = []
        thong_ke_mon = {}
        thong_ke_ban = {}

        for p in nguon_du_lieu:
            tt = getattr(p, "trang_thai", getattr(p, "trang_thai_phieu", ""))
            if tt in ("Da huy", "Bung keo", "Huy/No-show"):
                continue

            nk = getattr(p, "nguon_khach", "Dat truoc")
            if nk == "Walk-in":
                nguon_khach["Walk-in"] += 1
            else:
                nguon_khach["Dat truoc"] += 1

            try:
                gio = int(str(p.gio_dat).strip().split(":")[0])
                if 8 <= gio < 11:
                    khung_gio["Sáng (08:00-11:00)"] += 1
                elif 11 <= gio < 14:
                    khung_gio["Trưa (11:00-14:00)"] += 1
                elif 14 <= gio < 17:
                    khung_gio["Chiều (14:00-17:00)"] += 1
                else:
                    khung_gio["Tối (17:00-22:00)"] += 1
            except (ValueError, IndexError):
                pass

            if getattr(p, "da_thanh_toan", False) or tt in ("Da thanh toan", "Hoan tat"):
                tien_mon = p.tinh_tong_tien_mon()
                tong_bill = p.tinh_tong_tien_phieu()
                phu_phi_vip = float(getattr(p.ban, "phu_phi", 0.0))
                tien_ban_goc = float(getattr(p.ban, "don_gia_ban", 0.0)) + phu_phi_vip
                coc = float(getattr(p, "tien_coc", 0.0))
                thu_them = max(0.0, tong_bill - coc)

                loai_ban = "VIP" if (p.ban.__class__.__name__ == "BanVIP" or phu_phi_vip > 0) else "Thường"
                pttt = getattr(p, "phuong_thuc_tt", "") or "Tiền mặt"

                ds_hoa_don.append({
                    "ma_phieu": p.ma_phieu,
                    "thoi_gian": f"{p.ngay_dat} {p.gio_dat}",
                    "khach_hang": f"{p.khach_hang.ten_kh} ({p.khach_hang.sdt})",
                    "ban": f"{p.ban.ma_ban} ({loai_ban})",
                    "tien_mon": tien_mon,
                    "phi_ban_vip": tien_ban_goc,
                    "tien_coc": coc,
                    "thu_them": thu_them,
                    "tong_thuc_thu": tong_bill,
                    "pttt": pttt
                })

                ma_b = p.ban.ma_ban
                if ma_b not in thong_ke_ban:
                    thong_ke_ban[ma_b] = {"ma_ban": ma_b, "loai": loai_ban, "so_luot": 0, "doanh_thu": 0.0}
                thong_ke_ban[ma_b]["so_luot"] += 1
                thong_ke_ban[ma_b]["doanh_thu"] += tong_bill

                for mon in getattr(p, "ds_mon_dat", []):
                    ten_m = mon.get("ten_mon", "Món khác")
                    sl = int(mon.get("so_luong", 1))
                    tt_mon = float(mon.get("thanh_tien", mon.get("don_gia", 0) * sl))
                    if ten_m not in thong_ke_mon:
                        thong_ke_mon[ten_m] = {"ten_mon": ten_m, "so_luong": 0, "doanh_thu": 0.0}
                    thong_ke_mon[ten_m]["so_luong"] += sl
                    thong_ke_mon[ten_m]["doanh_thu"] += tt_mon

        top_mon = sorted(thong_ke_mon.values(), key=lambda x: x["so_luong"], reverse=True)
        hieu_suat_ban = sorted(thong_ke_ban.values(), key=lambda x: x["doanh_thu"], reverse=True)

        return {
            "khung_gio": khung_gio,
            "nguon_khach": nguon_khach,
            "ds_hoa_don": ds_hoa_don,
            "top_mon": top_mon,
            "hieu_suat_ban": hieu_suat_ban
        }
