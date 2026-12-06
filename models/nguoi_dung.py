class NguoiDung:
    VAI_TRO_HOP_LE = ["QuanLy", "LeTan", "ThuNgan","PhucVu"]

    quyen_han = { 
        "QuanLy": "all",
        "ThuNgan": {"thanh_toan", "in_tam_tinh", "xem_ds_phieu", "xem_ds_ban"}, 
        "PhucVu": {"chuyen_dang_don", "cap_nhat_mon", "xem_ds_ban"}, 
        "LeTan": {"dat_ban", "check_in", "doi_ban", "chuyen_hang_cho", "xem_ds_ban", "xem_ds_phieu"} }
    def __init__(self, ten_dang_nhap, mat_khau, vai_tro="LeTan", ho_ten=None, trang_thai=True):
        self.ten_dang_nhap = ten_dang_nhap
        self.mat_khau = mat_khau
        self.vai_tro = vai_tro
        self.ho_ten = ho_ten
        self.trang_thai = trang_thai

    # Kiem tra ten dang nhap
    @property
    def ten_dang_nhap(self):
        return self.__ten_dang_nhap

    @ten_dang_nhap.setter
    def ten_dang_nhap(self, ten_dang_nhap):
        if not isinstance(ten_dang_nhap, str) or not ten_dang_nhap.strip():
            raise ValueError("Ten dang nhap khong duoc rong")

        self.__ten_dang_nhap = ten_dang_nhap.strip()

    # Kiem tra mat khau
    @property
    def mat_khau(self):
        return self.__mat_khau

    @mat_khau.setter
    def mat_khau(self, mat_khau):
        if not isinstance(mat_khau, str) or len(mat_khau.strip()) < 6:
            raise ValueError("Mat khau phai co it nhat 6 ky tu khong tinh khoang trang thua")

        self.__mat_khau = mat_khau.strip()

    @property 
    def vai_tro(self): 
        return self.__vai_tro
    # Kiem tra vai tro nguoi dung
    @vai_tro.setter 
    def vai_tro(self, vai_tro):
        if not isinstance(vai_tro, str) or vai_tro.strip() not in self.VAI_TRO_HOP_LE:
            raise ValueError(
                "Vai trò không hợp lệ! Chỉ chấp nhận: QuanLy, LeTan, ThuNgan, PhucVu"
            )

        self.__vai_tro = vai_tro.strip()

    # Kiem tra va chuan hoa ho ten
    @property
    def ho_ten(self):
        return self.__ho_ten

    @ho_ten.setter
    def ho_ten(self, ho_ten):
        if not isinstance(ho_ten, str) or not ho_ten.strip():
            self.__ho_ten = self.ten_dang_nhap
        else:
            self.__ho_ten = ho_ten.strip()

    def co_quyen_thao_tac(self, hanh_dong):

        trang_thai_tk = getattr(self, 'trang_thai', True)
        if not self.trang_thai:
            return False

        hanh_dong_clean = str(hanh_dong).strip().lower()

        if getattr(self, 'vai\_tro', '') == "QuanLy": 
            return True
        
        quyen_danh_cho_vai_tro = self.QUYEN_HAN.get(self.vai_tro)

        if quyen_danh_cho_vai_tro == "all":
            return True

        if isinstance(quyen_danh_cho_vai_tro, set):
           quyen_clean = {str(q).strip().lower() for q in quyen_danh_cho_vai_tro}
           return hanh_dong_clean in quyen_clean

        return False


    def is_quan_ly(self):
        return self.vai_tro == "QuanLy"

  

    # Chuyen doi doi tuong thanh Dictionary
    def to_dict(self):
        return {
            "ten_dang_nhap": self.ten_dang_nhap,
            "ho_ten": self.ho_ten,
            "mat_khau": self.mat_khau,
            "vai_tro": self.vai_tro,
            "trang_thai": self.trang_thai
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            ten_dang_nhap=data.get("ten_dang_nhap", ""),
            mat_khau=data.get("mat_khau", ""),
            vai_tro=data.get("vai_tro", "Lễ tân"),
            ho_ten=data.get("ho_ten"),
            trang_thai=data.get("trang_thai", True)
        )

    def __str__(self):
        trang_thai_str = "Hoạt động" if self.trang_thai else "Bị khóa"
        return f"{self.ho_ten} ({self.ten_dang_nhap}) - {self.vai_tro}"
