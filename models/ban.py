
import math
from abc import ABC, abstractmethod


def _la_so(value):
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    return isinstance(value, float) and math.isfinite(value)


class Ban(ABC):
    # Danh sach 7 trang thai hop le
    TRANG_THAI_HOP_LE = (
        "Trong",
        "Cho coc",
        "Da dat",
        "Dang phuc vu",
        "Cho thanh toan",
        "Dang don",
        "Bao tri"
    )

    def __init__(
        self, ma_ban, so_ghe, trang_thai, don_gia_ban,
        x=None, y=None, khu_vuc="Tầng 1"
    ):
        self.ma_ban = ma_ban
        self.so_ghe = so_ghe
        self.trang_thai = trang_thai
        self.don_gia_ban = don_gia_ban
        self.x = x
        self.y = y
        self.khu_vuc = khu_vuc

    @property
    def ma_ban(self):
        return self.__ma_ban

    @ma_ban.setter
    def ma_ban(self, value):
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            raise TypeError("Ma ban phai la chuoi hoac so")

        value = str(value).strip()

        if not value:
            raise ValueError("Ma ban khong duoc de trong")

        self.__ma_ban = value

    @property
    def so_ghe(self):
        return self.__so_ghe

    @so_ghe.setter
    def so_ghe(self, value):
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError("So ghe phai la so nguyen")

        if value <= 0:
            raise ValueError("So ghe phai lon hon 0")

        self.__so_ghe = value

    @property
    def trang_thai(self):
        return self.__trang_thai

    @trang_thai.setter
    def trang_thai(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Trang thai khong duoc de trong")

        chuan_hoa = {
            tt.lower(): tt for tt in self.TRANG_THAI_HOP_LE
        }

        khoa = " ".join(value.split()).lower()

        if khoa not in chuan_hoa:
            raise ValueError(
                "Trang thai khong hop le, chi chap nhan: "
                + ", ".join(self.TRANG_THAI_HOP_LE)
            )

        self.__trang_thai = chuan_hoa[khoa]

    # Kiem tra ban co dang trong hay khong
    def la_ban_trong(self):
        return self.trang_thai == "Trong"

    # Kiem tra ban co the dat cho hay khong
    def co_the_dat_cho(self):
        return self.trang_thai in ("Trong", "Cho coc")

    # Chuyen trang thai ban mot cach an toan
    def chuyen_trang_thai(self, trang_thai_moi):
        self.trang_thai = trang_thai_moi

    @property
    def don_gia_ban(self):
        return self.__don_gia_ban

    @don_gia_ban.setter
    def don_gia_ban(self, value):
        if not _la_so(value):
            raise TypeError("Don gia ban phai la so")

        if value < 0:
            raise ValueError("Don gia ban khong duoc am")

        self.__don_gia_ban = value

    @property
    def x(self):
        return self.__x

    @x.setter
    def x(self, value):
        if value is not None:
            if not isinstance(value, int) or isinstance(value, bool):
                raise TypeError("Toa do x phai la so nguyen")

            if value < 0:
                raise ValueError("Toa do x khong duoc am")

        self.__x = value

    @property
    def y(self):
        return self.__y

    @y.setter
    def y(self, value):
        if value is not None:
            if not isinstance(value, int) or isinstance(value, bool):
                raise TypeError("Toa do y phai la so nguyen")

            if value < 0:
                raise ValueError("Toa do y khong duoc am")

        self.__y = value

    @property
    def khu_vuc(self):
        return self.__khu_vuc

    @khu_vuc.setter
    def khu_vuc(self, value):
        cac_khu_vuc = ("Tầng 1", "Tầng 2", "Phòng VIP")

        if value not in cac_khu_vuc:
            raise ValueError("Khu vuc khong hop le")

        self.__khu_vuc = value

    @abstractmethod
    def tinh_tien_coc(self):
        raise NotImplementedError

    def to_dict(self):
        return {
            "loai_ban": self.__class__.__name__,
            "ma_ban": self.ma_ban,
            "so_ghe": self.so_ghe,
            "trang_thai": self.trang_thai,
            "don_gia_ban": self.don_gia_ban,
            "tien_coc": self.tinh_tien_coc(),
            "x": self.x,
            "y": self.y,
            "khu_vuc": self.khu_vuc
        }

    def __str__(self):
        return (
            f"{self.__class__.__name__}(ma_ban={self.ma_ban}, "
            f"so_ghe={self.so_ghe}, trang_thai={self.trang_thai}, "
            f"don_gia_ban={self.don_gia_ban}, "
            f"tien_coc={self.tinh_tien_coc()})"
        )

    def __repr__(self):
        return self.__str__()


class BanThuong(Ban):
    TY_LE_COC = 0.1

    def tinh_tien_coc(self):
        # Bàn thường không có phí bàn nên không có tiền cọc cố định
        return 0.0


class BanVIP(Ban):
    TY_LE_COC = 0.2

    def __init__(
        self, ma_ban, so_ghe, trang_thai, don_gia_ban,
        phu_phi, x=None, y=None, khu_vuc="Phòng VIP"
    ):
        super().__init__(
            ma_ban, so_ghe, trang_thai, don_gia_ban,
            x, y, khu_vuc
        )
        self.phu_phi = phu_phi

    @property
    def phu_phi(self):
        return self.__phu_phi

    @phu_phi.setter
    def phu_phi(self, value):
        if not _la_so(value):
            raise TypeError("Phu phi phai la so")

        if value < 0:
            raise ValueError("Phu phi khong duoc am")

        self.__phu_phi = value

    def tinh_tien_coc(self):
        return self.phu_phi * self.TY_LE_COC

    def to_dict(self):
        data = super().to_dict()
        data["phu_phi"] = self.phu_phi
        return data
