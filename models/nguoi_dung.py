class NguoiDung:
    VAI_TRO_HOP_LE = ["QuanLy", "LeTan", "ThuNgan", "PhucVu"]

    QUYEN_HAN = {
        "QuanLy": "all",
        "ThuNgan": {
            "thanh_toan", "in_tam_tinh",
            "xem_ds_phieu", "xem_ds_ban"
        },
        "PhucVu": {
            "chuyen_dang_don", "cap_nhat_mon", "xem_ds_ban"
        },
        "LeTan": {
            "dat_ban", "check_in", "doi_ban",
            "chuyen_hang_cho", "xem_ds_ban", "xem_ds_phieu"
        }
    }

    def __init__(
        self,
        ten_dang_nhap,
        mat_khau,
        vai_tro="LeTan",
        ho_ten=None,
        trang_thai=True
    ):
        self.ten_dang_nhap = ten_dang_nhap
        self.mat_khau = mat_khau
        self.vai_tro = vai_tro
        self.ho_ten = ho_ten
        self.trang_thai = self._chuyen_bool(trang_thai)

    @staticmethod
    def _chuyen_bool(value):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes", "co", "có")
        return bool(value)

    @property
    def ten_dang_nhap(self):
        return self.__ten_dang_nhap

    @ten_dang_nhap.setter
    def ten_dang_nhap(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Tên đăng nhập không được để trống!")
        self.__ten_dang_nhap = value.strip()

    @property
    def mat_khau(self):
        return self.__mat_khau

    @mat_khau.setter
    def mat_khau(self, value):
        if not isinstance(value, str) or len(value.strip()) < 6:
            raise ValueError("Mật khẩu phải có ít nhất 6 ký tự!")
        self.__mat_khau = value.strip()

    @property
    def vai_tro(self):
        return self.__vai_tro

    @vai_tro.setter
    def vai_tro(self, value):
        if not isinstance(value, str):
            raise ValueError("Vai trò không hợp lệ!")

        value = value.strip()

        # Tương thích dữ liệu cũ dùng tên Admin
        if value.lower() == "admin":
            value = "QuanLy"

        if value not in self.VAI_TRO_HOP_LE:
            raise ValueError(
                "Vai trò chỉ gồm: QuanLy, LeTan, ThuNgan, PhucVu"
            )

        self.__vai_tro = value

    @property
    def ho_ten(self):
        return self.__ho_ten

    @ho_ten.setter
    def ho_ten(self, value):
        if not isinstance(value, str) or not value.strip():
            self.__ho_ten = self.ten_dang_nhap
        else:
            self.__ho_ten = value.strip()

    def co_quyen_thao_tac(self, hanh_dong):
        if not self.trang_thai:
            return False

        hanh_dong = str(hanh_dong).strip().lower()
        quyen = self.QUYEN_HAN.get(self.vai_tro)

        if quyen == "all":
            return True

        if isinstance(quyen, set):
            return hanh_dong in {
                str(item).strip().lower() for item in quyen
            }

        return False

    def is_quan_ly(self):
        return self.vai_tro == "QuanLy"

    def to_dict(self):
        return {
            "ten_dang_nhap": self.ten_dang_nhap,
            "mat_khau": self.mat_khau,
            "vai_tro": self.vai_tro,
            "ho_ten": self.ho_ten,
            "trang_thai": self.trang_thai
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            ten_dang_nhap=data.get("ten_dang_nhap", ""),
            mat_khau=data.get("mat_khau", ""),
            vai_tro=data.get("vai_tro", "LeTan"),
            ho_ten=data.get("ho_ten"),
            trang_thai=data.get("trang_thai", True)
        )

    def __str__(self):
        trang_thai = "Hoạt động" if self.trang_thai else "Bị khóa"
        return (
            f"{self.ho_ten} ({self.ten_dang_nhap}) - "
            f"{self.vai_tro} - {trang_thai}"
        )
