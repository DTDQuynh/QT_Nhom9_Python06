import re


class KhachHang:
    def __init__(
        self,
        ma_kh,
        ten_kh,
        sdt,
        email="",
        no_show_flag=False,
        so_lan_no_show=0,
        tong_chi_tieu=0.0,
        mon_hay_goi=None,
        ghi_chu_dac_biet="",
        lich_su_hoa_don=None
    ):
        self.ma_kh = ma_kh
        self.ten_kh = ten_kh
        self.sdt = sdt
        self.email = email

        self.no_show_flag = bool(no_show_flag)
        self.so_lan_no_show = int(so_lan_no_show)
        self.tong_chi_tieu = float(tong_chi_tieu)
        self.mon_hay_goi = list(mon_hay_goi or [])
        self.ghi_chu_dac_biet = str(ghi_chu_dac_biet)
        self.lich_su_hoa_don = list(lich_su_hoa_don or [])

        if self.so_lan_no_show < 0:
            raise ValueError("Số lần không đến không được âm!")

        if self.tong_chi_tieu < 0:
            raise ValueError("Tổng chi tiêu không được âm!")

    @property
    def ma_kh(self):
        return self._ma_kh

    @ma_kh.setter
    def ma_kh(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Mã khách hàng không được để trống!")
        self._ma_kh = value.strip()

    @property
    def ten_kh(self):
        return self._ten_kh

    @ten_kh.setter
    def ten_kh(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Tên khách hàng không được để trống!")
        self._ten_kh = value.strip()

    @property
    def sdt(self):
        return self._sdt

    @sdt.setter
    def sdt(self, value):
        value = str(value).strip()

        if not re.fullmatch(r"0\d{9}", value):
            raise ValueError("Số điện thoại phải có 10 chữ số và bắt đầu bằng 0!")

        self._sdt = value

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        value = str(value or "").strip()

        if value and not re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            value
        ):
            raise ValueError("Email không đúng định dạng!")

        self._email = value

    def cap_nhat_no_show(self):
        """Cập nhật khi khách không đến nhận bàn."""
        self.so_lan_no_show += 1
        self.no_show_flag = True

    def tich_luy_doanh_thu(self, so_tien):
        """Cộng số tiền khách đã chi tiêu."""
        so_tien = float(so_tien)

        if so_tien < 0:
            raise ValueError("Số tiền chi tiêu không được âm!")

        self.tong_chi_tieu += so_tien

    def them_hoa_don(self, hoa_don):
        """Lưu lịch sử hóa đơn cho khách hàng."""
        if isinstance(hoa_don, dict):
            self.lich_su_hoa_don.append(hoa_don)

    def to_dict(self):
        return {
            "ma_kh": self.ma_kh,
            "ten_kh": self.ten_kh,
            "sdt": self.sdt,
            "email": self.email,
            "no_show_flag": self.no_show_flag,
            "so_lan_no_show": self.so_lan_no_show,
            "tong_chi_tieu": self.tong_chi_tieu,
            "mon_hay_goi": self.mon_hay_goi,
            "ghi_chu_dac_biet": self.ghi_chu_dac_biet,
            "lich_su_hoa_don": self.lich_su_hoa_don
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            ma_kh=data["ma_kh"],
            ten_kh=data["ten_kh"],
            sdt=data["sdt"],
            email=data.get("email", ""),
            no_show_flag=data.get("no_show_flag", False),
            so_lan_no_show=data.get("so_lan_no_show", 0),
            tong_chi_tieu=data.get("tong_chi_tieu", 0),
            mon_hay_goi=data.get("mon_hay_goi", []),
            ghi_chu_dac_biet=data.get("ghi_chu_dac_biet", ""),
            lich_su_hoa_don=data.get("lich_su_hoa_don", [])
        )

    def __str__(self):
        return (
            f"{self.ma_kh} - {self.ten_kh} - "
            f"{self.sdt} - {self.email}"
        )
