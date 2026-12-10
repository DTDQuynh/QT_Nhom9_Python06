
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta
from copy import copy

from gui.table_widget import TableWidget
from services.quan_ly import (
    THOI_LUONG_LUOT_PHUT, THOI_GIAN_DEM_PHUT, CHECKIN_SOM_TOI_DA_PHUT
)


class CanvasBan(tk.Frame):
    """Giao diện sơ đồ bàn nhà hàng."""

    CHIEU_RONG = 1500
    CHIEU_CAO = 950

    KHU_VUC = {
        "Tầng 1": (20, 30, 470, 900, "#E3F2FD"),
        "Tầng 2": (500, 30, 950, 900, "#E8F5E9"),
        "Phòng VIP": (980, 30, 1450, 900, "#FFF3E0")
    }

    TRANG_THAI = [
        "Tất cả",
        "Trống",
        "Chờ cọc",
        "Đã đặt",
        "Đang phục vụ",
        "Chờ thanh toán",
        "Đang dọn",
        "Bảo trì"
    ]

    MA_TRANG_THAI = {
        "trong": "Trống",
        "cho coc": "Chờ cọc",
        "da dat": "Đã đặt",
        "dang phuc vu": "Đang phục vụ",
        "cho thanh toan": "Chờ thanh toán",
        "dang don": "Đang dọn",
        "bao tri": "Bảo trì",
        "trống": "Trống",
        "chờ cọc": "Chờ cọc",
        "đã đặt": "Đã đặt",
        "đang phục vụ": "Đang phục vụ",
        "chờ thanh toán": "Chờ thanh toán",
        "đang dọn": "Đang dọn",
        "bảo trì": "Bảo trì"
    }

    TEN_KHONG_DAU = {
        "Trống": "Trong",
        "Chờ cọc": "Cho coc",
        "Đã đặt": "Da dat",
        "Đang phục vụ": "Dang phuc vu",
        "Chờ thanh toán": "Cho thanh toan",
        "Đang dọn": "Dang don",
        "Bảo trì": "Bao tri"
    }

    TRANG_THAI_PHIEU_HOAT_DONG = (
        "da dat",
        "cho coc",
        "dang phuc vu",
        "cho thanh toan"
    )

    def __init__(
        self,
        master,
        quan_ly,
        nguoi_dung=None,
        on_dat_ban=None,
        on_checkin=None,
        on_thanh_toan=None,
        on_xem_phieu_ban=None
    ):
        super().__init__(master)

        self.quan_ly = quan_ly
        self.nguoi_dung = nguoi_dung
        self.master_dashboard = master

        self.on_dat_ban = on_dat_ban
        self.on_checkin = on_checkin
        self.on_thanh_toan = on_thanh_toan
        self.on_xem_phieu_ban = on_xem_phieu_ban

        self.widgets = {}
        self.canvas_items = {}

        self.ban_dang_keo = None
        self.vi_tri_keo = None
        self.ban_dang_chon = None

        self.bo_loc_ap_dung = False
        self.che_do_chinh_sua = False

        self.khu_vuc_var = tk.StringVar(value="Tất cả")
        self.trang_thai_var = tk.StringVar(value="Tất cả")

        gio_hien_tai = datetime.now()
        gio_lam_tron = gio_hien_tai.replace(
            minute=(gio_hien_tai.minute // 30) * 30,
            second=0,
            microsecond=0
        )

        self.ngay_loc_var = tk.StringVar(
            value=gio_hien_tai.strftime("%d/%m/%Y")
        )
        self.gio_loc_var = tk.StringVar(
            value=gio_lam_tron.strftime("%H:%M")
        )

        self._tao_bo_loc()
        self._tao_giao_dien()
        self._ve_khu_vuc()
        self.hien_thi_ban()

    # =====================================================
    # HỖ TRỢ TRẠNG THÁI VÀ PHÂN QUYỀN
    # =====================================================

    def _chuan_hoa_trang_thai(self, trang_thai):
        gia_tri = str(trang_thai or "").strip().lower()

        return self.MA_TRANG_THAI.get(
            gia_tri,
            str(trang_thai or "").strip()
        )

    def _la_quan_ly(self):
        vai_tro = str(
            getattr(self.nguoi_dung, "vai_tro", "")
        ).strip().lower()

        return vai_tro in (
            "quanly",
            "quản lý",
            "admin",
            "quan tri vien",
            "quản trị viên"
        )

    def _kiem_tra_quyen_chinh_sua(self):
        if not self._la_quan_ly():
            messagebox.showwarning(
                "Phân quyền",
                "Chỉ tài khoản Quản lý hoặc Admin "
                "mới được chỉnh sửa sơ đồ bàn."
            )
            return False

        return True

   
    def _lay_trang_thai_chuan(self, ban):
        """
        Lấy trạng thái bàn.
        Ưu tiên trạng thái phiếu đang hoạt động nếu phiếu cho biết
        bàn đang phục vụ hoặc chờ thanh toán.
        """
        trang_thai_ban = self._chuan_hoa_trang_thai(
            getattr(ban, "trang_thai", "")
        )
    
        ma_ban = str(
            getattr(ban, "ma_ban", "")
        ).strip().lower()
    
        # Kiểm tra phiếu đang hoạt động của bàn
        for phieu in getattr(self.quan_ly, "ds_phieu", []):
            if not self._phieu_con_hieu_luc(phieu):
                continue
    
            ma_ban_chinh = self._lay_ma_ban_phieu(phieu)
    
            ds_ma_ban = set()
    
            if ma_ban_chinh:
                ds_ma_ban.add(ma_ban_chinh.strip().lower())
    
            for ma_phu in getattr(phieu, "ds_ban_gop", []):
                ds_ma_ban.add(str(ma_phu).strip().lower())
    
            if ma_ban not in ds_ma_ban:
                continue
    
            trang_thai_phieu = self._chuan_hoa_trang_thai(
                getattr(
                    phieu,
                    "trang_thai_phieu",
                    getattr(phieu, "trang_thai", "")
                )
            )
    
            if trang_thai_phieu in (
                "Đang phục vụ",
                "Chờ thanh toán"
            ):
                return trang_thai_phieu
    
        return trang_thai_ban
    

    def _tao_bo_loc(self):
        khung = ttk.LabelFrame(
            self,
            text="Công cụ và bộ lọc sơ đồ bàn",
            padding=8
        )

        khung.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=5,
            pady=5
        )

        hang1 = ttk.Frame(khung)
        hang1.pack(fill="x")
        hang2 = ttk.Frame(khung)
        hang2.pack(fill="x", pady=(6, 0))

        ttk.Label(
            hang1,
            text="Ngày:"
        ).pack(side="left", padx=(3, 4))

        ttk.Entry(
            hang1,
            textvariable=self.ngay_loc_var,
            width=11
        ).pack(side="left", padx=3)

        ttk.Label(
            hang1,
            text="Giờ:"
        ).pack(side="left", padx=(5, 3))

        danh_sach_gio = [
            f"{gio:02d}:{phut:02d}"
            for gio in range(24)
            for phut in (0, 30)
        ]

        ttk.Combobox(
            hang1,
            textvariable=self.gio_loc_var,
            values=danh_sach_gio,
            width=6,
            state="readonly"
        ).pack(side="left", padx=3)

        ttk.Button(
            hang1,
            text="Lọc thời gian",
            command=self.loc_ban_theo_thoi_gian
        ).pack(side="left", padx=4)

        ttk.Button(
            hang1,
            text="Hiện tại",
            command=self.hien_thi_trang_thai_thuc
        ).pack(side="left", padx=4)

        ttk.Separator(
            hang1,
            orient="vertical"
        ).pack(side="left", fill="y", padx=7)

        ttk.Label(
            hang1,
            text="Khu vực:"
        ).pack(side="left", padx=3)

        self.combo_khu_vuc = ttk.Combobox(
            hang1,
            textvariable=self.khu_vuc_var,
            values=["Tất cả"] + list(self.KHU_VUC.keys()),
            state="readonly",
            width=12
        )

        self.combo_khu_vuc.pack(side="left", padx=3)

        self.combo_khu_vuc.bind(
            "<<ComboboxSelected>>",
            lambda e: self.hien_thi_ban()
        )

        ttk.Label(
            hang1,
            text="Trạng thái:"
        ).pack(side="left", padx=3)

        self.combo_trang_thai = ttk.Combobox(
            hang1,
            textvariable=self.trang_thai_var,
            values=self.TRANG_THAI,
            state="readonly",
            width=15
        )

        self.combo_trang_thai.pack(side="left", padx=3)

        self.combo_trang_thai.bind(
            "<<ComboboxSelected>>",
            lambda e: self.hien_thi_ban()
        )

        ttk.Button(
            hang2,
            text="Làm mới",
            command=self.lam_moi
        ).pack(side="left", padx=5)

        self.btn_chinh_sua = ttk.Button(
            hang2,
            text="Chỉnh sửa sơ đồ",
            command=self.bat_tat_chinh_sua
        )

        self.btn_chinh_sua.pack(side="left", padx=5)

        self.btn_gop = ttk.Button(
            hang2,
            text="Gộp bàn đang chọn",
            command=self.gop_cac_ban_dang_chon
        )

        self.btn_gop.pack(side="left", padx=3)

        self.btn_tach = ttk.Button(
            hang2,
            text="Tách bàn đang chọn",
            command=self.tach_ban_dang_chon
        )

        self.btn_tach.pack(side="left", padx=3)

        if not self._la_quan_ly():
            self.btn_chinh_sua.configure(state="disabled")

        self.lbl_huong_dan = ttk.Label(
            self,
            text=(
                "Nhấp vào bàn để chọn. Nhấn đúp để mở chức năng "
                "tương ứng. Chuột phải để xem thao tác."
            ),
            foreground="#475569"
        )

        self.lbl_huong_dan.grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="w",
            padx=8,
            pady=(0, 5)
        )

    def bat_tat_chinh_sua(self):
        if not self._kiem_tra_quyen_chinh_sua():
            return

        self.che_do_chinh_sua = not self.che_do_chinh_sua

        if self.che_do_chinh_sua:
            self.btn_chinh_sua.configure(
                text="Kết thúc chỉnh sửa"
            )

            self.lbl_huong_dan.configure(
                text=(
                    "Đang chỉnh sửa: kéo bàn đến vị trí mới "
                    "rồi thả chuột để lưu."
                )
            )

        else:
            self.btn_chinh_sua.configure(
                text="Chỉnh sửa sơ đồ"
            )

            self.lbl_huong_dan.configure(
                text=(
                    "Đã tắt chỉnh sửa sơ đồ. Nhấp bàn để chọn "
                    "hoặc nhấn đúp để thao tác."
                )
            )

        self.ban_dang_keo = None
        self.vi_tri_keo = None

    # =====================================================
    # CANVAS
    # =====================================================

    def _tao_giao_dien(self):
        self.canvas = tk.Canvas(
            self,
            width=1100,
            height=650,
            bg="#F5F5F5",
            scrollregion=(
                0, 0,
                self.CHIEU_RONG,
                self.CHIEU_CAO
            )
        )

        thanh_doc = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview
        )

        thanh_ngang = ttk.Scrollbar(
            self,
            orient="horizontal",
            command=self.canvas.xview
        )

        self.canvas.configure(
            yscrollcommand=thanh_doc.set,
            xscrollcommand=thanh_ngang.set
        )

        self.canvas.grid(
            row=2,
            column=0,
            sticky="nsew"
        )

        thanh_doc.grid(
            row=2,
            column=1,
            sticky="ns"
        )

        thanh_ngang.grid(
            row=3,
            column=0,
            sticky="ew"
        )

        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def _ve_khu_vuc(self):
        for ten, thong_tin in self.KHU_VUC.items():
            x1, y1, x2, y2, mau = thong_tin

            self.canvas.create_rectangle(
                x1, y1, x2, y2,
                fill=mau,
                outline="#90A4AE",
                width=2,
                tags="khu_vuc"
            )

            self.canvas.create_text(
                (x1 + x2) / 2,
                65,
                text=ten.upper(),
                font=("Arial", 18, "bold"),
                fill="#263238",
                tags="khu_vuc"
            )

    def _vi_tri_mac_dinh(self, khu_vuc, index):
        vi_tri_goc = {
            "Tầng 1": (40, 120),
            "Tầng 2": (520, 120),
            "Phòng VIP": (1000, 120)
        }

        x_goc, y_goc = vi_tri_goc[khu_vuc]

        cot = index % 2
        hang = index // 2

        return (
            x_goc + cot * 205,
            y_goc + hang * 175
        )

    # =====================================================
    # CHỌN BÀN VÀ NHẤN ĐÚP
    # =====================================================

    def _chon_ban(self, ma_ban):
        self.ban_dang_chon = ma_ban

        for ma, widget in self.widgets.items():
            if ma == ma_ban:
                widget.configure(
                    highlightthickness=3,
                    highlightbackground="#2563EB"
                )
            else:
                widget.configure(
                    highlightthickness=1
                )

        self.lbl_huong_dan.configure(
            text=(
                f"Đang chọn bàn {ma_ban}. "
                "Có thể sử dụng nút Gộp bàn hoặc Tách bàn."
            )
        )

    def _xu_ly_nhan_doi(self, ban_hien_thi):
        """Nhấn đúp: hành động theo trạng thái bàn (đặt / check-in / thanh toán / xem phiếu)."""
        if self.che_do_chinh_sua:
            return

        ban = self.quan_ly.tim_ban_theo_ma(ban_hien_thi.ma_ban)
        if ban is None:
            return

        trang_thai = self._lay_trang_thai_chuan(ban)
        hanh_dong = {
            "Trống": self.on_dat_ban,
            "Đã đặt": self.on_checkin,
            "Đang phục vụ": self.on_thanh_toan,
        }.get(trang_thai) or self.on_xem_phieu_ban

        if callable(hanh_dong):
            hanh_dong(ban)

    def loc_ban_theo_thoi_gian(self):
        ngay = self.ngay_loc_var.get().strip()
        gio = self.gio_loc_var.get().strip()

        try:
            datetime.strptime(
                f"{ngay} {gio}",
                "%d/%m/%Y %H:%M"
            )

        except ValueError:
            messagebox.showerror(
                "Lỗi dữ liệu",
                "Ngày hoặc giờ không hợp lệ. "
                "Vui lòng nhập ngày DD/MM/YYYY và giờ HH:MM."
            )
            return

        self.bo_loc_ap_dung = True
        self.hien_thi_ban()

        messagebox.showinfo(
            "Lọc bàn",
            f"Đã lọc trạng thái bàn tại {gio}, ngày {ngay}."
        )

    def hien_thi_trang_thai_thuc(self):
        self.bo_loc_ap_dung = False
        self.hien_thi_ban()

    def _chuyen_datetime(self, gia_tri):
        if not gia_tri:
            return None

        if isinstance(gia_tri, datetime):
            return gia_tri

        gia_tri = str(gia_tri).strip()

        cac_dinh_dang = [
            "%d/%m/%Y %H:%M:%S",
            "%d/%m/%Y %H:%M",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d"
        ]

        for dinh_dang in cac_dinh_dang:
            try:
                return datetime.strptime(
                    gia_tri,
                    dinh_dang
                )
            except ValueError:
                continue

        return None

    def _lay_trang_thai_theo_thoi_gian(
        self,
        ban,
        thoi_diem_chon
    ):
        trang_thai_hien_tai = self._lay_trang_thai_chuan(ban)

        if trang_thai_hien_tai == "Bảo trì":
            return "Bảo trì"

        ma_ban = str(ban.ma_ban).strip().lower()

        def moc_phieu(p):
            return self._chuyen_datetime(
                f"{getattr(p, 'ngay_dat', '')} {getattr(p, 'gio_dat', '')}"
            ) or datetime.max

        # Xếp theo giờ hẹn: phiếu chồng thời gian thì phiếu trước được ưu tiên
        for phieu in sorted(self.quan_ly.ds_phieu, key=moc_phieu):
            trang_thai_phieu = str(
                getattr(
                    phieu,
                    "trang_thai_phieu",
                    getattr(phieu, "trang_thai", "")
                )
            ).strip().lower()

            if trang_thai_phieu not in (
                "da dat",
                "dang phuc vu",
                "cho coc",
                "cho thanh toan"
            ):
                continue

            if getattr(phieu, "da_thanh_toan", False):
                continue

            ngay_dat = getattr(phieu, "ngay_dat", "")
            gio_dat = getattr(phieu, "gio_dat", "")

            thoi_diem_dat = self._chuyen_datetime(
                f"{ngay_dat} {gio_dat}"
            )

            if thoi_diem_dat is None:
                continue

            thoi_diem_ket_thuc = thoi_diem_dat + timedelta(
                minutes=THOI_LUONG_LUOT_PHUT + THOI_GIAN_DEM_PHUT
            )

            ds_ma_ban = set()

            ban_chinh = getattr(phieu, "ban", None)

            if ban_chinh is not None:
                ds_ma_ban.add(
                    str(ban_chinh.ma_ban).strip().lower()
                )

            for ma_phu in getattr(phieu, "ds_ban_gop", []):
                ds_ma_ban.add(
                    str(ma_phu).strip().lower()
                )

            if (
                ma_ban in ds_ma_ban
                and thoi_diem_dat - timedelta(
                    minutes=CHECKIN_SOM_TOI_DA_PHUT
                ) <= thoi_diem_chon
                < thoi_diem_ket_thuc
            ):
                if trang_thai_phieu == "dang phuc vu":
                    return "Đang phục vụ"

                if trang_thai_phieu == "cho coc":
                    return "Chờ cọc"

                if trang_thai_phieu == "cho thanh toan":
                    return "Chờ thanh toán"

                return "Đã đặt"

        return "Trống"

    # =====================================================
    # HIỂN THỊ BÀN
    # =====================================================

    def hien_thi_ban(self):
        self.canvas.delete("nhan_gop")
        for item in self.canvas_items.values():
            self.canvas.delete(item)

        self.widgets.clear()
        self.canvas_items.clear()

        so_luong = {
            "Tầng 1": 0,
            "Tầng 2": 0,
            "Phòng VIP": 0
        }

        thoi_diem_chon = None

        if self.bo_loc_ap_dung:
            try:
                thoi_diem_chon = datetime.strptime(
                    f"{self.ngay_loc_var.get()} "
                    f"{self.gio_loc_var.get()}",
                    "%d/%m/%Y %H:%M"
                )

            except ValueError:
                self.bo_loc_ap_dung = False

        for ban in self.quan_ly.ds_ban:
            khu_vuc = getattr(ban, "khu_vuc", "Tầng 1")

            if khu_vuc not in self.KHU_VUC:
                khu_vuc = "Tầng 1"

            if (
                self.khu_vuc_var.get() != "Tất cả"
                and khu_vuc != self.khu_vuc_var.get()
            ):
                continue

            ban_hien_thi = copy(ban)

            if thoi_diem_chon is not None:
                ten_loc = self._lay_trang_thai_theo_thoi_gian(
                    ban,
                    thoi_diem_chon
                )
                if self._chuan_hoa_trang_thai(ten_loc) != "Bảo trì":
                    ban_hien_thi.trang_thai = self.TEN_KHONG_DAU.get(
                        ten_loc, "Trong"
                    )

            trang_thai = self._lay_trang_thai_chuan(
                ban_hien_thi
            )

            if (
                self.trang_thai_var.get() != "Tất cả"
                and trang_thai != self.trang_thai_var.get()
            ):
                continue

            if (
                getattr(ban, "x", None) is not None
                and getattr(ban, "y", None) is not None
            ):
                x, y = ban.x, ban.y

            else:
                x, y = self._vi_tri_mac_dinh(
                    khu_vuc,
                    so_luong[khu_vuc]
                )

            widget = TableWidget(
                self.canvas,
                ban_hien_thi,
                on_double_click=self._xu_ly_nhan_doi
            )

            item = self.canvas.create_window(
                x, y,
                window=widget,
                anchor="nw",
                width=180,
                height=145
            )

            self.widgets[ban.ma_ban] = widget
            self.canvas_items[ban.ma_ban] = item

            self._gan_su_kien(widget)

            if self._ban_thuoc_nhom_gop(ban.ma_ban):
                self.canvas.create_text(
                    x + 90,
                    y - 8,
                    text="GỘP",
                    fill="#7C3AED",
                    font=("Arial", 9, "bold"),
                    tags="nhan_gop"
                )

            so_luong[khu_vuc] += 1

        if self.ban_dang_chon not in self.widgets:
            self.ban_dang_chon = None

    def _ban_thuoc_nhom_gop(self, ma_ban):
        ma_ban = str(ma_ban).strip().lower()

        for phieu in self.quan_ly.ds_phieu:
            if getattr(phieu, "da_thanh_toan", False) or getattr(phieu, "trang_thai", "") in ["Da thanh toan", "Hoan tat", "Da huy", "Bung keo"]:
                continue
            ds_ban = []

            ban_chinh = getattr(phieu, "ban", None)

            if ban_chinh is not None:
                ds_ban.append(
                    str(ban_chinh.ma_ban).strip().lower()
                )

            ds_ban.extend([
                str(ma).strip().lower()
                for ma in getattr(phieu, "ds_ban_gop", [])
            ])

            if len(ds_ban) > 1 and ma_ban in ds_ban:
                return True

        return False

    # =====================================================
    # SỰ KIỆN TRÊN THẺ BÀN
    # =====================================================

    def _gan_su_kien(self, widget):
        def gan(widget_con):
            widget_con.bind(
                "<Button-1>",
                self._xu_ly_chon_va_keo,
                add="+"
            )

            widget_con.bind(
                "<B1-Motion>",
                self._dang_keo,
                add="+"
            )

            widget_con.bind(
                "<ButtonRelease-1>",
                self._ket_thuc_keo,
                add="+"
            )

            widget_con.bind(
                "<Button-3>",
                self._hien_menu_chuot_phai,
                add="+"
            )

            widget_con.bind(
                "<Button-2>",
                self._hien_menu_chuot_phai,
                add="+"
            )

            for child in widget_con.winfo_children():
                gan(child)

        gan(widget)

    def _tim_widget_ban(self, event):
        widget = event.widget

        while widget is not None:
            for ma_ban, table_widget in self.widgets.items():
                if widget is table_widget:
                    return ma_ban

            widget = widget.master

        return None

    def _xu_ly_chon_va_keo(self, event):
        ma_ban = self._tim_widget_ban(event)

        if ma_ban is None:
            return

        self._chon_ban(ma_ban)

        if self.che_do_chinh_sua:
            self._bat_dau_keo(event)

 
    def _bat_dau_keo(self, event):
        if not self.che_do_chinh_sua:
            return

        if not self._la_quan_ly():
            return

        ma_ban = self._tim_widget_ban(event)

        if ma_ban is None:
            return

        ban = self.quan_ly.tim_ban_theo_ma(ma_ban)

        if ban is None:
            return

        if self._lay_trang_thai_chuan(ban) == "Bảo trì":
            return

        item = self.canvas_items[ma_ban]
        x, y = self.canvas.coords(item)

        chuot_x = self.canvas.canvasx(
            event.x_root - self.canvas.winfo_rootx()
        )

        chuot_y = self.canvas.canvasy(
            event.y_root - self.canvas.winfo_rooty()
        )

        self.ban_dang_keo = ma_ban

        self.vi_tri_keo = (
            x, y, chuot_x, chuot_y
        )

    def _dang_keo(self, event):
        if (
            not self.che_do_chinh_sua
            or self.ban_dang_keo is None
        ):
            return

        x_goc, y_goc, chuot_x, chuot_y = self.vi_tri_keo

        hien_tai_x = self.canvas.canvasx(
            event.x_root - self.canvas.winfo_rootx()
        )

        hien_tai_y = self.canvas.canvasy(
            event.y_root - self.canvas.winfo_rooty()
        )

        x_moi = x_goc + hien_tai_x - chuot_x
        y_moi = y_goc + hien_tai_y - chuot_y

        x_moi = max(
            0,
            min(x_moi, self.CHIEU_RONG - 180)
        )

        y_moi = max(
            0,
            min(y_moi, self.CHIEU_CAO - 145)
        )

        self.canvas.coords(
            self.canvas_items[self.ban_dang_keo],
            x_moi,
            y_moi
        )

    def _xac_dinh_khu_vuc(self, x, y):
        tam_x = x + 90
        tam_y = y + 72

        for ten, thong_tin in self.KHU_VUC.items():
            x1, y1, x2, y2, _ = thong_tin

            if (
                x1 <= tam_x <= x2
                and y1 <= tam_y <= y2
            ):
                return ten

        return None

    def _ket_thuc_keo(self, event):
        if self.ban_dang_keo is None:
            return

        ma_ban = self.ban_dang_keo
        item = self.canvas_items[ma_ban]

        x, y = self.canvas.coords(item)
        khu_vuc = self._xac_dinh_khu_vuc(x, y)

        da_chong = any(
            ma != ma_ban
            and abs(x - self.canvas.coords(it)[0]) < 180
            and abs(y - self.canvas.coords(it)[1]) < 145
            for ma, it in self.canvas_items.items()
        )

        if da_chong:
            x_cu, y_cu, _, _ = self.vi_tri_keo
            self.canvas.coords(item, x_cu, y_cu)
            messagebox.showwarning(
                "Vị trí bàn",
                "Vị trí này chồng lên bàn khác. Vui lòng chọn chỗ trống."
            )
            self.ban_dang_keo = None
            self.vi_tri_keo = None
            self.hien_thi_ban()
            return

        if khu_vuc is None:
            x_cu, y_cu, _, _ = self.vi_tri_keo

            self.canvas.coords(
                item,
                x_cu,
                y_cu
            )

            messagebox.showwarning(
                "Vị trí bàn",
                "Vui lòng đặt bàn nằm trong một khu vực nhà hàng."
            )

        else:
            try:
                self.quan_ly.cap_nhat_vi_tri_ban(
                    ma_ban,
                    int(x),
                    int(y),
                    khu_vuc
                )

                messagebox.showinfo(
                    "Lưu sơ đồ",
                    f"Đã lưu vị trí mới của bàn {ma_ban}."
                )

            except Exception as loi:
                x_cu, y_cu, _, _ = self.vi_tri_keo

                self.canvas.coords(
                    item,
                    x_cu,
                    y_cu
                )

                messagebox.showerror(
                    "Lỗi lưu vị trí",
                    str(loi)
                )

        self.ban_dang_keo = None
        self.vi_tri_keo = None

        self.hien_thi_ban()

    # =====================================================
    # HÀM TÌM PHIẾU VÀ BÀN
    # =====================================================

    def _lay_ma_ban_phieu(self, phieu):
        ban = getattr(phieu, "ban", None)

        if ban is None:
            return None

        return str(
            getattr(ban, "ma_ban", "")
        ).strip()

    def _phieu_con_hieu_luc(self, phieu):
        trang_thai = str(
            getattr(
                phieu,
                "trang_thai_phieu",
                getattr(phieu, "trang_thai", "")
            )
        ).strip().lower()

        return (
            trang_thai in self.TRANG_THAI_PHIEU_HOAT_DONG
            and not getattr(phieu, "da_thanh_toan", False)
        )

    def _tim_phieu_theo_ban(self, ma_ban):
        """Chọn phiếu phù hợp nhất của bàn khi bàn có nhiều phiếu."""
        ma_ban = str(ma_ban).strip().lower()
        ban = self.quan_ly.tim_ban_theo_ma(ma_ban)
        trang_thai_ban = (
            self._lay_trang_thai_chuan(ban) if ban is not None else None
        )

        ung_vien = []

        for phieu in self.quan_ly.ds_phieu:
            if not self._phieu_con_hieu_luc(phieu):
                continue

            ma_chinh = self._lay_ma_ban_phieu(phieu)

            ds_ma_ban = set()

            if ma_chinh:
                ds_ma_ban.add(ma_chinh.lower())

            for ma_phu in getattr(phieu, "ds_ban_gop", []):
                ds_ma_ban.add(
                    str(ma_phu).strip().lower()
                )

            if ma_ban in ds_ma_ban:
                ung_vien.append(phieu)

        if not ung_vien:
            return None

        def khoa_sap_xep(phieu):
            khop_trang_thai = self._chuan_hoa_trang_thai(
                getattr(
                    phieu,
                    "trang_thai_phieu",
                    getattr(phieu, "trang_thai", "")
                )
            ) == trang_thai_ban

            moc = self._chuyen_datetime(
                f"{getattr(phieu, 'ngay_dat', '')} "
                f"{getattr(phieu, 'gio_dat', '')}"
            ) or datetime.max

            return (not khop_trang_thai, moc)

        return min(ung_vien, key=khoa_sap_xep)

    def _lay_ban_trong(self, bo_qua=None):
        bo_qua = (
            str(bo_qua).strip().lower()
            if bo_qua else None
        )

        ket_qua = []

        for ban in self.quan_ly.ds_ban:
            ma_ban = str(ban.ma_ban).strip().lower()

            if ma_ban == bo_qua:
                continue

            if self.quan_ly.ban_dang_ranh_luc(ban.ma_ban):
                ket_qua.append(ban)

        return ket_qua

    def _mo_hop_chon(
        self,
        tieu_de,
        nhan,
        danh_sach,
        khi_chon
    ):
        if not danh_sach:
            messagebox.showwarning(
                tieu_de,
                "Không có dữ liệu phù hợp để lựa chọn."
            )
            return

        cua_so = tk.Toplevel(self)
        cua_so.title(tieu_de)
        cua_so.geometry("390x170")
        cua_so.resizable(False, False)
        cua_so.transient(self.winfo_toplevel())
        cua_so.grab_set()

        ttk.Label(
            cua_so,
            text=nhan
        ).pack(padx=15, pady=(18, 8), anchor="w")

        gia_tri_var = tk.StringVar()

        ds_hien_thi = [
            ten for ten, _ in danh_sach
        ]

        combo = ttk.Combobox(
            cua_so,
            textvariable=gia_tri_var,
            values=ds_hien_thi,
            state="readonly",
            width=40
        )

        combo.pack(padx=15, pady=5)
        combo.current(0)

        khung_nut = ttk.Frame(cua_so)
        khung_nut.pack(pady=15)

        def xac_nhan():
            ten_chon = gia_tri_var.get()

            for ten, gia_tri in danh_sach:
                if ten == ten_chon:
                    cua_so.destroy()
                    khi_chon(gia_tri)
                    return

        ttk.Button(
            khung_nut,
            text="Xác nhận",
            command=xac_nhan
        ).pack(side="left", padx=5)

        ttk.Button(
            khung_nut,
            text="Hủy",
            command=cua_so.destroy
        ).pack(side="left", padx=5)

    def _thong_bao_ket_qua(self, tieu_de, ket_qua):
        if ket_qua is False:
            messagebox.showwarning(
                tieu_de,
                "Thao tác không thành công. "
                "Vui lòng kiểm tra lại thông tin."
            )
            return False

        messagebox.showinfo(
            tieu_de,
            "Thao tác đã được thực hiện."
        )

        self.lam_moi()
        return True

    # =====================================================
    # MENU CHUỘT PHẢI
    # =====================================================

    def _hien_menu_chuot_phai(self, event):
        ma_ban = self._tim_widget_ban(event)

        if ma_ban is None:
            return "break"

        self._chon_ban(ma_ban)

        ban = self.quan_ly.tim_ban_theo_ma(ma_ban)

        if ban is None:
            return "break"

        trang_thai = self._lay_trang_thai_chuan(ban)

        menu = tk.Menu(self, tearoff=0)

        menu.add_command(
            label="Xem phiếu của bàn",
            command=lambda: self.on_xem_phieu_ban(ban)
            if callable(self.on_xem_phieu_ban) else None
        )
        # Bàn đã có lịch / đang dùng vẫn đặt thêm được cho khung giờ khác
        # (việc trùng giờ do kiem_tra_trung_lich kiểm soát khi tạo phiếu)
        if trang_thai in (
            "Trống", "Đã đặt", "Chờ cọc", "Đang phục vụ", "Đang dọn"
        ) and callable(self.on_dat_ban):
            menu.add_command(
                label="Đặt bàn (khung giờ khác)" if trang_thai != "Trống" else "Đặt bàn",
                command=lambda: self.on_dat_ban(ban)
            )
        if trang_thai == "Đã đặt" and callable(self.on_checkin):
            menu.add_command(
                label="Check-in",
                command=lambda: self.on_checkin(ban)
            )
        if trang_thai == "Đang phục vụ" and callable(self.on_thanh_toan):
            menu.add_command(
                label="Thanh toán",
                command=lambda: self.on_thanh_toan(ban)
            )
        menu.add_separator()

        if trang_thai == "Đang phục vụ":
            menu.add_command(
                label="Gộp bàn",
                command=lambda: self._gop_ban(ma_ban)
            )

            menu.add_command(
                label="Tách bàn",
                command=lambda: self._tach_ban(ma_ban)
            )

            menu.add_command(
                label="Đổi bàn",
                command=lambda: self._doi_ban(ma_ban)
            )

        if trang_thai in ("Đã đặt", "Chờ cọc"):
            menu.add_command(
                label="Gia hạn giữ bàn (+15 phút)",
                command=lambda: self._gia_han_giu_ban(ma_ban)
            )

        if trang_thai == "Đang dọn":
            menu.add_command(
                label="Xác nhận dọn xong",
                command=lambda: self._xac_nhan_don_xong(ma_ban)
            )

        if self.che_do_chinh_sua and self._la_quan_ly():
            if menu.index("end") is not None:
                menu.add_separator()

            menu.add_command(
                label="Kết thúc chỉnh sửa sơ đồ",
                command=self.bat_tat_chinh_sua
            )

        if menu.index("end") is None:
            menu.add_command(
                label=f"Bàn {ma_ban} - {trang_thai}",
                state="disabled"
            )

        try:
            menu.tk_popup(
                event.x_root,
                event.y_root
            )
        finally:
            menu.grab_release()

        return "break"

    # =====================================================
    # GỘP NHIỀU BÀN
    # =====================================================

    def gop_cac_ban_dang_chon(self):
        if self.ban_dang_chon is None:
            messagebox.showwarning(
                "Gộp bàn",
                "Vui lòng chọn một bàn đang phục vụ trước."
            )
            return

        self._gop_ban(self.ban_dang_chon)

    def _gop_ban(self, ma_ban):
        ban = self.quan_ly.tim_ban_theo_ma(ma_ban)

        if (
            ban is None
            or self._lay_trang_thai_chuan(ban) != "Đang phục vụ"
        ):
            messagebox.showwarning(
                "Gộp bàn",
                "Chỉ được gộp bàn đang phục vụ."
            )
            return

        phieu_chinh = self._tim_phieu_theo_ban(ma_ban)

        if phieu_chinh is None:
            messagebox.showwarning(
                "Gộp bàn",
                "Không tìm thấy phiếu đang hoạt động."
            )
            return

        ds_lua_chon = []

        for phieu in self.quan_ly.ds_phieu:
            if phieu is phieu_chinh:
                continue

            if not self._phieu_con_hieu_luc(phieu):
                continue

            if self._chuan_hoa_trang_thai(
                getattr(
                    phieu,
                    "trang_thai_phieu",
                    getattr(phieu, "trang_thai", "")
                )
            ) != "Đang phục vụ":
                continue

            ma_ban_khac = self._lay_ma_ban_phieu(phieu)

            if not ma_ban_khac:
                continue

            ban_khac = self.quan_ly.tim_ban_theo_ma(
                ma_ban_khac
            )

            if (
                ban_khac is None
                or self._lay_trang_thai_chuan(ban_khac)
                != "Đang phục vụ"
            ):
                continue

            ds_lua_chon.append(phieu)

        if not ds_lua_chon:
            messagebox.showwarning(
                "Gộp bàn",
                "Không có bàn đang phục vụ khác để gộp."
            )
            return

        cua_so = tk.Toplevel(self)
        cua_so.title("Chọn nhiều bàn để gộp")
        cua_so.geometry("440x430")
        cua_so.resizable(False, False)
        cua_so.transient(self.winfo_toplevel())
        cua_so.grab_set()

        ttk.Label(
            cua_so,
            text=f"Gộp các bàn vào bàn {ma_ban}",
            font=("Arial", 12, "bold")
        ).pack(pady=12)

        ttk.Label(
            cua_so,
            text="Chọn một hoặc nhiều phiếu muốn gộp:"
        ).pack(anchor="w", padx=15, pady=5)

        khung_ds = ttk.Frame(cua_so)
        khung_ds.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=5
        )

        thanh_doc = ttk.Scrollbar(khung_ds)
        thanh_doc.pack(side="right", fill="y")

        danh_sach = tk.Listbox(
            khung_ds,
            selectmode=tk.MULTIPLE,
            height=14,
            yscrollcommand=thanh_doc.set,
            font=("Arial", 10)
        )

        danh_sach.pack(
            side="left",
            fill="both",
            expand=True
        )

        thanh_doc.config(command=danh_sach.yview)

        for phieu in ds_lua_chon:
            ma_ban_khac = self._lay_ma_ban_phieu(phieu)

            danh_sach.insert(
                tk.END,
                f"Phiếu {phieu.ma_phieu} - Bàn {ma_ban_khac}"
            )

        def xac_nhan_gop():
            vi_tri_chon = danh_sach.curselection()

            if not vi_tri_chon:
                messagebox.showwarning(
                    "Gộp bàn",
                    "Bạn chưa chọn bàn cần gộp.",
                    parent=cua_so
                )
                return

            ds_phieu_chon = [
                ds_lua_chon[i]
                for i in vi_tri_chon
            ]

            noi_dung = "\n".join(
                f"- Phiếu {p.ma_phieu}"
                for p in ds_phieu_chon
            )

            if not messagebox.askyesno(
                "Xác nhận gộp bàn",
                f"Gộp các phiếu sau vào phiếu "
                f"{phieu_chinh.ma_phieu}?\n\n{noi_dung}",
                parent=cua_so
            ):
                return

            try:
                for phieu_phu in ds_phieu_chon:
                    ket_qua = self.quan_ly.gop_ban(
                        phieu_chinh.ma_phieu,
                        phieu_phu.ma_phieu
                    )

                    if ket_qua is False:
                        raise Exception(
                            f"Không thể gộp phiếu "
                            f"{phieu_phu.ma_phieu}."
                        )

                cua_so.destroy()

                messagebox.showinfo(
                    "Gộp bàn",
                    "Đã gộp các bàn được chọn thành công."
                )

                self.lam_moi()

            except Exception as loi:
                messagebox.showerror(
                    "Lỗi gộp bàn",
                    str(loi),
                    parent=cua_so
                )

        khung_nut = ttk.Frame(cua_so)
        khung_nut.pack(pady=12)

        ttk.Button(
            khung_nut,
            text="Xác nhận gộp",
            command=xac_nhan_gop
        ).pack(side="left", padx=5)

        ttk.Button(
            khung_nut,
            text="Hủy",
            command=cua_so.destroy
        ).pack(side="left", padx=5)

    # =====================================================
    # TÁCH BÀN
    # =====================================================

    def tach_ban_dang_chon(self):
        if self.ban_dang_chon is None:
            messagebox.showwarning(
                "Tách bàn",
                "Vui lòng chọn bàn đang phục vụ trước."
            )
            return

        self._tach_ban(self.ban_dang_chon)

    def _tach_ban(self, ma_ban):
        ban = self.quan_ly.tim_ban_theo_ma(ma_ban)

        if (
            ban is None
            or self._lay_trang_thai_chuan(ban) != "Đang phục vụ"
        ):
            messagebox.showwarning(
                "Tách bàn",
                "Chỉ được tách bàn đang phục vụ."
            )
            return

        phieu = self._tim_phieu_theo_ban(ma_ban)

        if phieu is None:
            messagebox.showwarning(
                "Tách bàn",
                "Không tìm thấy phiếu đang hoạt động."
            )
            return

        ds_mon = getattr(phieu, "ds_mon_dat", [])

        if not ds_mon:
            messagebox.showwarning(
                "Tách bàn",
                "Phiếu chưa có món ăn để tách."
            )
            return

        ds_ban_trong = self._lay_ban_trong(
            bo_qua=ma_ban
        )

        if not ds_ban_trong:
            messagebox.showwarning(
                "Tách bàn",
                "Hiện không có bàn trống để chuyển món."
            )
            return

        cua_so = tk.Toplevel(self)
        cua_so.title("Tách bàn - Chọn món")
        cua_so.geometry("540x480")
        cua_so.resizable(False, False)
        cua_so.transient(self.winfo_toplevel())
        cua_so.grab_set()

        ttk.Label(
            cua_so,
            text=f"Tách món từ phiếu {phieu.ma_phieu}",
            font=("Arial", 12, "bold")
        ).pack(pady=12)

        ttk.Label(
            cua_so,
            text="Nhập số lượng món muốn chuyển sang bàn mới:"
        ).pack(anchor="w", padx=15, pady=5)

        khung_mon = ttk.Frame(cua_so)
        khung_mon.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=5
        )

        ttk.Label(
            khung_mon,
            text="Tên món",
            font=("Arial", 10, "bold")
        ).grid(row=0, column=0, sticky="w", padx=5)

        ttk.Label(
            khung_mon,
            text="Số lượng hiện có",
            font=("Arial", 10, "bold")
        ).grid(row=0, column=1, padx=5)

        ttk.Label(
            khung_mon,
            text="Số lượng tách",
            font=("Arial", 10, "bold")
        ).grid(row=0, column=2, padx=5)

        cac_o_so_luong = []

        for index, mon in enumerate(ds_mon, start=1):
            if not isinstance(mon, dict):
                continue

            ten_mon = mon.get("ten_mon", "Món không tên")
            so_luong = int(mon.get("so_luong", 1))

            ttk.Label(
                khung_mon,
                text=ten_mon
            ).grid(
                row=index,
                column=0,
                sticky="w",
                padx=5,
                pady=5
            )

            ttk.Label(
                khung_mon,
                text=str(so_luong)
            ).grid(
                row=index,
                column=1,
                padx=5
            )

            so_luong_var = tk.StringVar(value="0")

            ttk.Spinbox(
                khung_mon,
                from_=0,
                to=so_luong,
                textvariable=so_luong_var,
                width=8
            ).grid(
                row=index,
                column=2,
                padx=5,
                pady=5
            )

            cac_o_so_luong.append(
                (ten_mon, so_luong_var, so_luong)
            )

        ttk.Label(
            cua_so,
            text="Chọn bàn nhận món:"
        ).pack(anchor="w", padx=15, pady=(10, 3))

        ds_hien_thi_ban = [
            (
                f"{b.ma_ban} - {b.so_ghe} ghế",
                b.ma_ban
            )
            for b in ds_ban_trong
        ]

        ban_nhan_var = tk.StringVar()

        combo_ban = ttk.Combobox(
            cua_so,
            textvariable=ban_nhan_var,
            values=[ten for ten, _ in ds_hien_thi_ban],
            state="readonly",
            width=35
        )

        combo_ban.pack(anchor="w", padx=15)
        combo_ban.current(0)

        def xac_nhan_tach():
            ds_mon_tach = []

            for ten_mon, so_luong_var, so_luong_goc in cac_o_so_luong:
                try:
                    so_luong_tach = int(
                        so_luong_var.get()
                    )

                except ValueError:
                    messagebox.showerror(
                        "Lỗi số lượng",
                        f"Số lượng món {ten_mon} không hợp lệ.",
                        parent=cua_so
                    )
                    return

                if (
                    so_luong_tach < 0
                    or so_luong_tach > so_luong_goc
                ):
                    messagebox.showerror(
                        "Lỗi số lượng",
                        f"Số lượng món {ten_mon} không hợp lệ.",
                        parent=cua_so
                    )
                    return

                if so_luong_tach > 0:
                    ds_mon_tach.append({
                        "ten_mon": ten_mon,
                        "so_luong": so_luong_tach
                    })

            if not ds_mon_tach:
                messagebox.showwarning(
                    "Tách bàn",
                    "Bạn chưa chọn món nào để tách.",
                    parent=cua_so
                )
                return

            ten_ban_chon = ban_nhan_var.get()

            ma_ban_moi = next(
                (
                    ma for ten, ma in ds_hien_thi_ban
                    if ten == ten_ban_chon
                ),
                None
            )

            if ma_ban_moi is None:
                messagebox.showwarning(
                    "Tách bàn",
                    "Vui lòng chọn bàn nhận món.",
                    parent=cua_so
                )
                return

            if not messagebox.askyesno(
                "Xác nhận tách bàn",
                f"Chuyển món sang bàn {ma_ban_moi}?",
                parent=cua_so
            ):
                return

            so_khach_tach = simpledialog.askinteger(
                "Tách bàn",
                f"Số khách chuyển sang bàn {ma_ban_moi} "
                f"(phiếu gốc có {phieu.so_khach} khách):",
                parent=cua_so,
                minvalue=1,
                maxvalue=max(phieu.so_khach - 1, 1)
            )
            if so_khach_tach is None:
                return

            try:
                ket_qua = self.quan_ly.tach_ban(
                    phieu.ma_phieu,
                    ds_mon_tach,
                    ma_ban_moi,
                    so_khach_tach
                )

                if ket_qua is not False:
                    cua_so.destroy()

                self._thong_bao_ket_qua(
                    "Tách bàn",
                    ket_qua
                )

            except Exception as loi:
                messagebox.showerror(
                    "Lỗi tách bàn",
                    str(loi),
                    parent=cua_so
                )

        khung_nut = ttk.Frame(cua_so)
        khung_nut.pack(pady=15)

        ttk.Button(
            khung_nut,
            text="Xác nhận tách",
            command=xac_nhan_tach
        ).pack(side="left", padx=5)

        ttk.Button(
            khung_nut,
            text="Hủy",
            command=cua_so.destroy
        ).pack(side="left", padx=5)

    # =====================================================
    # ĐỔI BÀN
    # =====================================================

    def _doi_ban(self, ma_ban):
        phieu = self._tim_phieu_theo_ban(ma_ban)

        if phieu is None:
            messagebox.showwarning(
                "Đổi bàn",
                "Không tìm thấy phiếu đang hoạt động."
            )
            return

        ds_ban_trong = self._lay_ban_trong(
            bo_qua=ma_ban
        )

        ds_lua_chon = [
            (
                f"{ban.ma_ban} - {ban.so_ghe} ghế",
                ban.ma_ban
            )
            for ban in ds_ban_trong
        ]

        def thuc_hien(ma_ban_moi):
            if not messagebox.askyesno(
                "Xác nhận đổi bàn",
                f"Chuyển phiếu {phieu.ma_phieu} "
                f"từ bàn {ma_ban} sang bàn {ma_ban_moi}?"
            ):
                return

            try:
                ket_qua = self.quan_ly.chuyen_ban(
                    phieu.ma_phieu,
                    ma_ban_moi
                )

                self._thong_bao_ket_qua(
                    "Đổi bàn",
                    ket_qua
                )

            except Exception as loi:
                messagebox.showerror(
                    "Lỗi đổi bàn",
                    str(loi)
                )

        self._mo_hop_chon(
            "Đổi bàn",
            "Chọn bàn mới:",
            ds_lua_chon,
            thuc_hien
        )

    # =====================================================
    # GIA HẠN GIỮ BÀN
    # =====================================================

    def _gia_han_giu_ban(self, ma_ban):
        phieu = self._tim_phieu_theo_ban(ma_ban)

        if phieu is None:
            messagebox.showwarning(
                "Gia hạn giữ bàn",
                "Không tìm thấy phiếu đặt đang hoạt động."
            )
            return

        if not messagebox.askyesno(
            "Gia hạn giữ bàn",
            f"Gia hạn thêm 15 phút cho phiếu {phieu.ma_phieu}?"
        ):
            return

        try:
            if phieu.trang_thai_phieu == "Cho coc":
                ket_qua = self.quan_ly.gia_han_giu_cho_coc(
                    phieu.ma_phieu,
                    15
                )
            else:
                ket_qua = self.quan_ly.gia_han_gio_hen(
                    phieu.ma_phieu,
                    15
                )

            self._thong_bao_ket_qua(
                "Gia hạn giữ bàn",
                ket_qua
            )

        except Exception as loi:
            messagebox.showerror(
                "Lỗi gia hạn",
                str(loi)
            )

    # =====================================================
    # XÁC NHẬN DỌN BÀN
    # =====================================================

    def _xac_nhan_don_xong(self, ma_ban):
        ban = self.quan_ly.tim_ban_theo_ma(ma_ban)

        if ban is None:
            return

        if self._lay_trang_thai_chuan(ban) != "Đang dọn":
            messagebox.showwarning(
                "Xác nhận dọn bàn",
                "Chỉ có thể xác nhận đối với bàn đang dọn."
            )
            return

        if not messagebox.askyesno(
            "Xác nhận dọn bàn",
            f"Bạn xác nhận bàn {ma_ban} đã được dọn sạch?"
        ):
            return

        try:
            ket_qua = self.quan_ly.xac_nhan_don_xong(
                ma_ban
            )

            self._thong_bao_ket_qua(
                "Xác nhận dọn bàn",
                ket_qua
            )

        except Exception as loi:
            messagebox.showerror(
                "Lỗi xác nhận dọn bàn",
                str(loi)
            )

    # =====================================================
    # LÀM MỚI
    # =====================================================

    def lam_moi(self):
        self.hien_thi_ban()