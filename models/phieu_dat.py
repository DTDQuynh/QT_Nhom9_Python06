import re
from datetime import datetime

from models.ban import BanThuong, BanVIP
from models.khach_hang import KhachHang


class PhieuDatBan:
    CAC_TRANG_THAI = (
        "Cho coc",
        "Da dat",
        "Da xac nhan",
        "Dang phuc vu",
        "Da thanh toan",
        "Hoan tat",
        "Da huy",
        "Bung keo",
        "Huy/No-show"
    )

    GIO_MO_CUA = "08:00"
    GIO_DONG_CUA = "22:00"

    def __init__(
        self,
        ma_phieu,
        khach_hang,
        ban,
        ngay_dat,
        gio_dat,
        ds_mon_dat=None,
        tien_coc=None,
        trang_thai_phieu="Da dat",
        so_khach=2,
        ma_qr_coc=None,
        nguon_khach="Dat truoc",
        phuong_thuc_tt="",
        han_thanh_toan=None,
        da_thanh_toan=False,
        ds_ban_gop=None
    ):
        if not isinstance(ma_phieu, str) or not ma_phieu.strip():
            raise ValueError("Mã phiếu không được để trống!")

        if not isinstance(khach_hang, KhachHang):
            raise TypeError("Khách hàng phải là đối tượng KhachHang!")

        if not isinstance(ban, (BanThuong, BanVIP)):
            raise TypeError("Bàn phải là BanThuong hoặc BanVIP!")

        if not isinstance(ds_mon_dat or [], list):
            raise TypeError("Danh sách món đặt phải là list!")

        if trang_thai_phieu not in self.CAC_TRANG_THAI:
            raise ValueError("Trạng thái phiếu không hợp lệ!")

        if (
            not isinstance(so_khach, int)
            or isinstance(so_khach, bool)
            or so_khach <= 0
        ):
            raise ValueError("Số khách phải là số nguyên dương!")

        if so_khach > ban.so_ghe:
            raise ValueError("Số khách vượt quá sức chứa của bàn!")

        self.ma_phieu = ma_phieu.strip()
        self.khach_hang = khach_hang
        self.ban = ban
        self.ngay_dat = ngay_dat
        self.gio_dat = gio_dat
        self.ds_mon_dat = ds_mon_dat or []

        self.trang_thai_phieu = trang_thai_phieu
        self.so_khach = so_khach
        self.ma_qr_coc = ma_qr_coc
        self.nguon_khach = nguon_khach
        self.phuong_thuc_tt = phuong_thuc_tt
        self.han_thanh_toan = han_thanh_toan
        self.da_thanh_toan = bool(da_thanh_toan)
        self.ds_ban_gop = list(ds_ban_gop or [])

        self._kiem_tra_dinh_dang_ngay_gio()

        if tien_coc is None:
            self.tien_coc = self.tinh_tien_coc_yeu_cau()
        else:
            self.tien_coc = float(tien_coc)

        if self.tien_coc < 0:
            raise ValueError("Tiền cọc không được âm!")

    @property
    def trang_thai(self):
        return self.trang_thai_phieu

    @trang_thai.setter
    def trang_thai(self, gia_tri):
        if gia_tri not in self.CAC_TRANG_THAI:
            raise ValueError("Trạng thái phiếu không hợp lệ!")

        self.trang_thai_phieu = gia_tri

    def _kiem_tra_dinh_dang_ngay_gio(self):
        try:
            datetime.strptime(self.ngay_dat, "%d/%m/%Y")
        except (ValueError, TypeError):
            raise ValueError("Ngày đặt phải có định dạng DD/MM/YYYY!")

        if not re.fullmatch(r"\d{2}:\d{2}", str(self.gio_dat)):
            raise ValueError("Giờ đặt phải có định dạng HH:MM!")

        try:
            datetime.strptime(self.gio_dat, "%H:%M")
        except (ValueError, TypeError):
            raise ValueError("Giờ đặt không hợp lệ!")

    def tinh_tong_tien_mon(self):
        tong = 0

        for mon in self.ds_mon_dat:
            if isinstance(mon, dict):
                if "thanh_tien" in mon:
                    tong += float(mon["thanh_tien"])
                else:
                    don_gia = float(
                        mon.get("don_gia", mon.get("gia", 0))
                    )
                    so_luong = int(mon.get("so_luong", 1))
                    tong += don_gia * so_luong

            elif hasattr(mon, "tinh_thanh_tien"):
                tong += float(mon.tinh_thanh_tien())

            elif hasattr(mon, "thanh_tien"):
                tong += float(mon.thanh_tien)

            else:
                don_gia = float(
                    getattr(mon, "don_gia", getattr(mon, "gia", 0))
                )
                so_luong = int(getattr(mon, "so_luong", 1))
                tong += don_gia * so_luong

        return tong

    def tinh_tong_tien_phieu(self, ds_ban_phu=None):
        # Bàn không tính tiền; chỉ cộng phụ phí phòng VIP (nếu có) và tiền món
        tien_ban = 0.0

        if isinstance(self.ban, BanVIP):
            tien_ban += float(self.ban.phu_phi)

        for ban_phu in ds_ban_phu or []:
            if isinstance(ban_phu, BanVIP):
                tien_ban += float(ban_phu.phu_phi)

        return tien_ban + self.tinh_tong_tien_mon()

    def tinh_tien_coc_yeu_cau(self):
        return float(self.ban.tinh_tien_coc())

    def tinh_thanh_toan_du_kien(self):
        return max(
            0,
            self.tinh_tong_tien_phieu() - self.tien_coc
        )

    def la_phieu_hop_le(self):
        try:
            thoi_diem_dat = datetime.strptime(
                f"{self.ngay_dat} {self.gio_dat}",
                "%d/%m/%Y %H:%M"
            )

            if thoi_diem_dat <= datetime.now():
                return False

            gio_mo = datetime.strptime(
                self.GIO_MO_CUA, "%H:%M"
            ).time()

            gio_dong = datetime.strptime(
                self.GIO_DONG_CUA, "%H:%M"
            ).time()

            gio_dat = datetime.strptime(
                self.gio_dat, "%H:%M"
            ).time()

            return gio_mo <= gio_dat <= gio_dong

        except (ValueError, TypeError):
            return False

    def cap_nhat_trang_thai(self, trang_thai):
        if trang_thai not in self.CAC_TRANG_THAI:
            raise ValueError("Trạng thái phiếu không hợp lệ!")

        self.trang_thai_phieu = trang_thai

    def them_mon_dat(self, mon):
        if not isinstance(mon, dict):
            raise TypeError("Món đặt phải có dạng Dictionary!")

        self.ds_mon_dat.append(mon)

    def hoan_tat_phieu(self):
        if self.trang_thai != "Hoan tat":
            self.trang_thai = "Hoan tat"
            self.khach_hang.tich_luy_doanh_thu(
                self.tinh_tong_tien_phieu()
            )

    def to_dict(self):
        return {
            "ma_phieu": self.ma_phieu,
            "khach_hang": self.khach_hang.to_dict(),
            "ban": self.ban.to_dict(),
            "ngay_dat": self.ngay_dat,
            "gio_dat": self.gio_dat,
            "ds_mon_dat": self.ds_mon_dat,
            "tien_coc": self.tien_coc,
            "trang_thai_phieu": self.trang_thai,
            "trang_thai": self.trang_thai,
            "so_khach": self.so_khach,
            "ma_qr_coc": self.ma_qr_coc,
            "nguon_khach": self.nguon_khach,
            "phuong_thuc_tt": self.phuong_thuc_tt,
            "han_thanh_toan": self.han_thanh_toan,
            "da_thanh_toan": self.da_thanh_toan,
            "ds_ban_gop": self.ds_ban_gop
        }

    def __str__(self):
        return (
            f"Phiếu {self.ma_phieu} | "
            f"Khách: {self.khach_hang.ten_kh} | "
            f"Bàn: {self.ban.ma_ban} | "
            f"Ngày: {self.ngay_dat} {self.gio_dat}"
        )
