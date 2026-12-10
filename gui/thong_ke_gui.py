import calendar
import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta


class ThongKeGUI(tk.Frame):
    MAU_TRANG_THAI = {
        "Trong": "#4CAF50",
        "Cho coc": "#FF9800",
        "Da dat": "#FFC107",
        "Dang phuc vu": "#F44336",
        "Cho thanh toan": "#9C27B0",
        "Dang don": "#2196F3",
        "Bao tri": "#9E9E9E"
    }

    TEN_TRANG_THAI = {
        "Trong": "Bàn trống",
        "Cho coc": "Chờ cọc",
        "Da dat": "Đã đặt",
        "Dang phuc vu": "Đang phục vụ",
        "Cho thanh toan": "Chờ thanh toán",
        "Dang don": "Đang dọn dẹp",
        "Bao tri": "Bảo trì"
    }

    THOI_GIAN_CAP_NHAT = 5000

    THU_TRONG_TUAN = [
        "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5",
        "Thứ 6", "Thứ 7", "Chủ nhật"
    ]

    def __init__(self, master, quan_ly):
        super().__init__(master, bg="#F5F6FA")

        self.quan_ly = quan_ly
        self._after_id = None
        self._dang_hoat_dong = True

        self._tao_giao_dien()
        self.cap_nhat_thong_ke()
        self._hen_cap_nhat_tu_dong()

        self.bind("<Destroy>", self._khi_huy_giao_dien, add="+")

    def _tao_giao_dien(self):
        tk.Label(
            self,
            text="THỐNG KÊ NHÀ HÀNG",
            font=("Arial", 20, "bold"),
            bg="#F5F6FA",
            fg="#263238"
        ).pack(pady=(15, 5))

        tk.Label(
            self,
            text="Theo dõi tình trạng bàn và tình hình đặt bàn",
            font=("Arial", 10),
            bg="#F5F6FA",
            fg="#607D8B"
        ).pack(pady=(0, 10))

        # Bộ lọc thời gian
        khung_loc = tk.Frame(self, bg="#F5F6FA")
        khung_loc.pack(fill="x", padx=15, pady=5)

        tk.Label(
            khung_loc,
            text="Kiểu thống kê:",
            bg="#F5F6FA",
            font=("Arial", 10, "bold")
        ).pack(side="left", padx=5)

        self.combo_loc = ttk.Combobox(
            khung_loc,
            values=["Hôm nay", "Theo ngày", "Theo tháng"],
            state="readonly",
            width=15
        )
        self.combo_loc.set("Hôm nay")
        self.combo_loc.pack(side="left", padx=5)
        self.combo_loc.bind(
            "<<ComboboxSelected>>",
            self._doi_kieu_loc
        )

        self.lbl_ngay = tk.Label(
            khung_loc,
            text="Ngày (dd/mm/yyyy):",
            bg="#F5F6FA"
        )
        self.entry_ngay = ttk.Entry(khung_loc, width=13)

        self.lbl_thang = tk.Label(
            khung_loc,
            text="Tháng (mm/yyyy):",
            bg="#F5F6FA"
        )
        self.entry_thang = ttk.Entry(khung_loc, width=10)

        self.btn_ap_dung = ttk.Button(
            khung_loc,
            text="Áp dụng",
            command=self.cap_nhat_thong_ke
        )
        self.btn_ap_dung.pack(side="left", padx=8)

        self.btn_lam_moi = ttk.Button(
            khung_loc,
            text="Làm mới",
            command=self._lam_moi_bo_loc
        )
        self.btn_lam_moi.pack(side="left", padx=5)

        self.khung_the = tk.Frame(self, bg="#F5F6FA")
        self.khung_the.pack(fill="x", padx=15, pady=10)

        self.khung_bieu_do = tk.Frame(self, bg="#F5F6FA")
        self.khung_bieu_do.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=10
        )

        self.khung_trang_thai = tk.LabelFrame(
            self.khung_bieu_do,
            text="Tỷ lệ trạng thái bàn hiện tại",
            font=("Arial", 11, "bold"),
            bg="white",
            padx=10,
            pady=10
        )
        self.khung_trang_thai.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 8)
        )

        self.khung_tien = tk.LabelFrame(
            self.khung_bieu_do,
            text="Doanh thu thực thu theo thứ trong tuần",
            font=("Arial", 11, "bold"),
            bg="white",
            padx=10,
            pady=10
        )
        self.khung_tien.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(8, 0)
        )

        self.canvas_trang_thai = tk.Canvas(
            self.khung_trang_thai,
            bg="white",
            height=300,
            highlightthickness=0
        )
        self.canvas_trang_thai.pack(fill="both", expand=True)

        self.canvas_tien = tk.Canvas(
            self.khung_tien,
            bg="white",
            height=300,
            highlightthickness=0
        )
        self.canvas_tien.pack(fill="both", expand=True)

        self.lbl_ghi_chu = tk.Label(
            self,
            text="",
            font=("Arial", 9),
            bg="#F5F6FA",
            fg="#455A64",
            wraplength=900
        )
        self.lbl_ghi_chu.pack(pady=8)

        self._doi_kieu_loc()

    def _thang_truoc_mac_dinh(self):
        hom_nay = datetime.now().date()
        dau_thang_nay = hom_nay.replace(day=1)
        cuoi_thang_truoc = dau_thang_nay - timedelta(days=1)
        return cuoi_thang_truoc.strftime("%m/%Y")

    def _doi_kieu_loc(self, event=None):
        self.lbl_ngay.pack_forget()
        self.entry_ngay.pack_forget()
        self.lbl_thang.pack_forget()
        self.entry_thang.pack_forget()

        kieu = self.combo_loc.get()

        if kieu == "Theo ngày":
            self.lbl_ngay.pack(
                side="left",
                padx=5,
                before=self.btn_ap_dung
            )
            self.entry_ngay.pack(
                side="left",
                padx=3,
                before=self.btn_ap_dung
            )
            if not self.entry_ngay.get().strip():
                self.entry_ngay.insert(
                    0,
                    datetime.now().strftime("%d/%m/%Y")
                )

            self.khung_trang_thai.config(
                text="Tỷ lệ trạng thái bàn hiện tại"
            )
            self.khung_tien.config(
                text="Doanh thu thực thu ngày"
            )
            self.cap_nhat_thong_ke()

        elif kieu == "Theo tháng":
            self.lbl_thang.pack(
                side="left",
                padx=5,
                before=self.btn_ap_dung
            )
            self.entry_thang.pack(
                side="left",
                padx=3,
                before=self.btn_ap_dung
            )
            if not self.entry_thang.get().strip():
                self.entry_thang.insert(
                    0,
                    self._thang_truoc_mac_dinh()
                )

            self.khung_trang_thai.config(
                text="Tỷ lệ trạng thái bàn theo tháng"
            )
            self.khung_tien.config(
                text="Doanh thu thực thu theo tháng"
            )
            self.cap_nhat_thong_ke()

        else:
            self.khung_trang_thai.config(
                text="Tỷ lệ trạng thái bàn hiện tại"
            )
            self.khung_tien.config(
                text="Doanh thu thực thu theo thứ trong tuần"
            )
            if event is not None:
                self.cap_nhat_thong_ke()

    def _lam_moi_bo_loc(self):
        self.combo_loc.set("Hôm nay")
        self.entry_ngay.delete(0, tk.END)
        self.entry_thang.delete(0, tk.END)
        self._doi_kieu_loc()
        self.cap_nhat_thong_ke()

    def _chuyen_ngay(self, gia_tri):
        if not gia_tri:
            return None

        gia_tri = str(gia_tri).strip()

        for dinh_dang in (
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%d-%m-%Y",
            "%Y/%m/%d"
        ):
            try:
                return datetime.strptime(
                    gia_tri,
                    dinh_dang
                ).date()
            except ValueError:
                continue

        return None

    def _tinh_tien_phieu(self, phieu):
        try:
            if hasattr(self.quan_ly, "tong_tien_phieu"):
                return float(self.quan_ly.tong_tien_phieu(phieu) or 0)
            return float(phieu.tinh_tong_tien_phieu() or 0)
        except (AttributeError, TypeError, ValueError):
            return 0.0

    def _la_phieu_da_thanh_toan(self, phieu):
        tt = getattr(
            phieu,
            "trang_thai",
            getattr(phieu, "trang_thai_phieu", "")
        )
        return bool(
            getattr(phieu, "da_thanh_toan", False)
            or tt in ("Da thanh toan", "Hoan tat")
        )

    def _lay_phieu_theo_bo_loc(self):
        ds_phieu = getattr(self.quan_ly, "ds_phieu", [])
        kieu = self.combo_loc.get()

        if kieu == "Hôm nay":
            ngay_chon = datetime.now().date()
            ds_loc = [
                p for p in ds_phieu
                if self._chuyen_ngay(
                    getattr(p, "ngay_dat", None)
                ) == ngay_chon
            ]
            return ds_loc, {"kieu": "Hôm nay", "ngay": ngay_chon}

        if kieu == "Theo ngày":
            ngay_nhap = self.entry_ngay.get().strip()
            if not ngay_nhap:
                ngay_nhap = datetime.now().strftime("%d/%m/%Y")
                self.entry_ngay.insert(0, ngay_nhap)

            try:
                ngay_chon = datetime.strptime(
                    ngay_nhap,
                    "%d/%m/%Y"
                ).date()
            except ValueError:
                raise ValueError(
                    "Ngày không hợp lệ. Hãy nhập theo dạng dd/mm/yyyy."
                )

            ds_loc = [
                p for p in ds_phieu
                if self._chuyen_ngay(
                    getattr(p, "ngay_dat", None)
                ) == ngay_chon
            ]
            return ds_loc, {"kieu": "Theo ngày", "ngay": ngay_chon}

        if kieu == "Theo tháng":
            thang_nhap = self.entry_thang.get().strip()
            if not thang_nhap:
                thang_nhap = self._thang_truoc_mac_dinh()
                self.entry_thang.insert(0, thang_nhap)

            try:
                moc_thang = datetime.strptime(thang_nhap, "%m/%Y")
                thang_chon = moc_thang.strftime("%m/%Y")
            except ValueError:
                raise ValueError(
                    "Tháng không hợp lệ. Hãy nhập theo dạng mm/yyyy."
                )

            ket_qua = []
            for p in ds_phieu:
                ngay = self._chuyen_ngay(
                    getattr(p, "ngay_dat", None)
                )
                if ngay and ngay.strftime("%m/%Y") == thang_chon:
                    ket_qua.append(p)

            return ket_qua, {
                "kieu": "Theo tháng",
                "thang": moc_thang.month,
                "nam": moc_thang.year,
                "thang_str": thang_chon
            }

        return list(ds_phieu), {"kieu": kieu}

    def _tao_the_thong_ke(self, tieu_de, gia_tri, mau):
        the = tk.Frame(
            self.khung_the,
            bg=mau,
            padx=12,
            pady=12
        )

        tk.Label(
            the,
            text=tieu_de,
            font=("Arial", 10, "bold"),
            bg=mau,
            fg="white"
        ).pack()

        tk.Label(
            the,
            text=str(gia_tri),
            font=("Arial", 15, "bold"),
            bg=mau,
            fg="white"
        ).pack(pady=(8, 0))

        return the

    def _dinh_dang_tien(self, so_tien):
        return f"{so_tien:,.0f} đ"

    def _ve_bieu_do_trang_thai(self, so_luong):
        self.canvas_trang_thai.delete("all")

        tong_ban = sum(so_luong.values())

        if tong_ban == 0:
            self.canvas_trang_thai.create_text(
                180, 100,
                text="Chưa có dữ liệu bàn",
                font=("Arial", 12),
                fill="#757575"
            )
            return

        y = 35

        for trang_thai, mau in self.MAU_TRANG_THAI.items():
            so_ban = so_luong.get(trang_thai, 0)
            ty_le = so_ban / tong_ban * 100

            self.canvas_trang_thai.create_text(
                10, y,
                text=self.TEN_TRANG_THAI.get(
                    trang_thai, trang_thai
                ),
                anchor="w",
                font=("Arial", 10),
                fill="#263238"
            )

            self.canvas_trang_thai.create_rectangle(
                105, y - 8,
                330, y + 10,
                fill="#EEEEEE",
                outline=""
            )

            chieu_dai = 225 * ty_le / 100

            self.canvas_trang_thai.create_rectangle(
                105, y - 8,
                105 + chieu_dai, y + 10,
                fill=mau,
                outline=""
            )

            self.canvas_trang_thai.create_text(
                340, y,
                text=f"{so_ban} bàn ({ty_le:.1f}%)",
                anchor="w",
                font=("Arial", 9),
                fill="#263238"
            )

            y += 55

    def _ve_bieu_do_trang_thai_ngay(self, ds_phieu_ngay, ngay_chon):
        """Vẽ tỷ lệ trạng thái bàn trong ngày được chọn (Bàn trống, Bàn đã thành công, Bàn hủy)."""
        self.canvas_trang_thai.delete("all")

        tong_ban_nha_hang = len(getattr(self.quan_ly, "ds_ban", []))
        so_ban_thanh_cong = 0
        so_ban_huy = 0

        for p in ds_phieu_ngay:
            tt = getattr(
                p,
                "trang_thai",
                getattr(p, "trang_thai_phieu", "")
            )
            so_ban_cua_phieu = 1 + len(getattr(p, "ds_ban_gop", []) or [])

            if self._la_phieu_da_thanh_toan(p):
                so_ban_thanh_cong += so_ban_cua_phieu
            elif tt in ("Da huy", "Bung keo", "Huy/No-show"):
                so_ban_huy += so_ban_cua_phieu

        tong_luot_ban = max(
            tong_ban_nha_hang,
            so_ban_thanh_cong + so_ban_huy
        )
        so_ban_trong = max(
            tong_luot_ban - so_ban_thanh_cong - so_ban_huy,
            0
        )

        if tong_luot_ban == 0:
            self.canvas_trang_thai.create_text(
                180, 100,
                text=f"Ngày {ngay_chon.strftime('%d/%m/%Y')}: Chưa có dữ liệu bàn",
                font=("Arial", 12),
                fill="#757575"
            )
            return

        cac_muc = [
            ("Bàn trống", so_ban_trong, "#4CAF50"),
            ("Bàn đã thành công", so_ban_thanh_cong, "#2196F3"),
            ("Bàn hủy", so_ban_huy, "#F44336"),
        ]

        y = 55
        for nhan, gia_tri, mau in cac_muc:
            ty_le = gia_tri / tong_luot_ban * 100

            self.canvas_trang_thai.create_text(
                10, y,
                text=nhan,
                anchor="w",
                font=("Arial", 10, "bold"),
                fill="#263238"
            )

            self.canvas_trang_thai.create_rectangle(
                145, y - 10,
                345, y + 12,
                fill="#EEEEEE",
                outline=""
            )

            chieu_dai = 200 * ty_le / 100
            self.canvas_trang_thai.create_rectangle(
                145, y - 10,
                145 + chieu_dai, y + 12,
                fill=mau,
                outline=""
            )

            self.canvas_trang_thai.create_text(
                355, y,
                text=f"{gia_tri} bàn ({ty_le:.1f}%)",
                anchor="w",
                font=("Arial", 9),
                fill="#263238"
            )

            y += 75

    def _ve_bieu_do_trang_thai_thang(self, ds_phieu_thang, thong_tin_loc):
        """Vẽ tỷ lệ trạng thái bàn theo tháng (Bàn trống, Bàn hủy, Bàn đã thành công)."""
        self.canvas_trang_thai.delete("all")

        thang = thong_tin_loc["thang"]
        nam = thong_tin_loc["nam"]
        so_ngay_trong_thang = calendar.monthrange(nam, thang)[1]
        tong_ban_nha_hang = len(getattr(self.quan_ly, "ds_ban", []))

        so_ban_thanh_cong = 0
        so_ban_huy = 0

        for p in ds_phieu_thang:
            tt = getattr(
                p,
                "trang_thai",
                getattr(p, "trang_thai_phieu", "")
            )
            so_ban_cua_phieu = 1 + len(getattr(p, "ds_ban_gop", []) or [])

            if self._la_phieu_da_thanh_toan(p):
                so_ban_thanh_cong += so_ban_cua_phieu
            elif tt in ("Da huy", "Bung keo", "Huy/No-show"):
                so_ban_huy += so_ban_cua_phieu

        # Tổng lượt bàn khả dụng trong tháng = số bàn * số ngày trong tháng
        tong_luot_ban = max(
            tong_ban_nha_hang * so_ngay_trong_thang,
            so_ban_thanh_cong + so_ban_huy
        )
        so_ban_trong = max(
            tong_luot_ban - so_ban_thanh_cong - so_ban_huy,
            0
        )

        if tong_luot_ban == 0:
            self.canvas_trang_thai.create_text(
                180, 100,
                text="Chưa có dữ liệu bàn trong tháng",
                font=("Arial", 12),
                fill="#757575"
            )
            return

        cac_muc = [
            ("Bàn trống", so_ban_trong, "#4CAF50"),
            ("Bàn đã thành công", so_ban_thanh_cong, "#2196F3"),
            ("Bàn hủy", so_ban_huy, "#F44336"),
        ]

        y = 55
        for nhan, gia_tri, mau in cac_muc:
            ty_le = gia_tri / tong_luot_ban * 100

            self.canvas_trang_thai.create_text(
                10, y,
                text=nhan,
                anchor="w",
                font=("Arial", 10, "bold"),
                fill="#263238"
            )

            self.canvas_trang_thai.create_rectangle(
                145, y - 10,
                345, y + 12,
                fill="#EEEEEE",
                outline=""
            )

            chieu_dai = 200 * ty_le / 100
            self.canvas_trang_thai.create_rectangle(
                145, y - 10,
                145 + chieu_dai, y + 12,
                fill=mau,
                outline=""
            )

            self.canvas_trang_thai.create_text(
                355, y,
                text=f"{gia_tri} lượt ({ty_le:.1f}%)",
                anchor="w",
                font=("Arial", 9),
                fill="#263238"
            )

            y += 75

    def _ve_bieu_do_tien_theo_ngay(self, ds_phieu_ngay, ngay_chon):
        """Hiển thị doanh thu thực thu của đúng ngày được chọn."""
        self.canvas_tien.delete("all")

        tong_tien = 0.0
        so_don_thanh_toan = 0

        for p in ds_phieu_ngay:
            if not self._la_phieu_da_thanh_toan(p):
                continue
            tong_tien += self._tinh_tien_phieu(p)
            so_don_thanh_toan += 1

        ngay_str = ngay_chon.strftime("%d/%m/%Y")

        if tong_tien <= 0:
            self.canvas_tien.create_text(
                210, 110,
                text=f"Ngày {ngay_str}: Chưa có doanh thu thực thu (0 đ)",
                font=("Arial", 11),
                fill="#757575"
            )
            return

        y = 75
        self.canvas_tien.create_text(
            15, y,
            text=f"Ngày {ngay_str}",
            anchor="w",
            font=("Arial", 10, "bold"),
            fill="#263238"
        )

        self.canvas_tien.create_rectangle(
            120, y - 12,
            340, y + 12,
            fill="#2196F3",
            outline=""
        )

        self.canvas_tien.create_text(
            350, y,
            text=self._dinh_dang_tien(tong_tien),
            anchor="w",
            font=("Arial", 10, "bold"),
            fill="#1565C0"
        )

        self.canvas_tien.create_text(
            15, y + 42,
            text=f"Tổng số hóa đơn đã thanh toán trong ngày: {so_don_thanh_toan} đơn",
            anchor="w",
            font=("Arial", 9),
            fill="#546E7A"
        )

    def _ve_bieu_do_tien_theo_thang(self, ds_phieu_thang, thong_tin_loc):
        """Hiển thị doanh thu thực thu theo từng tuần trong tháng được chọn."""
        self.canvas_tien.delete("all")

        thang = thong_tin_loc["thang"]
        nam = thong_tin_loc["nam"]
        so_ngay_cuoi = calendar.monthrange(nam, thang)[1]

        nhan_tuan = [
            "Tuần 1 (1-7)",
            "Tuần 2 (8-14)",
            "Tuần 3 (15-21)",
            f"Tuần 4 (22-{so_ngay_cuoi})"
        ]
        tien_theo_tuan = {nhan: 0.0 for nhan in nhan_tuan}

        for p in ds_phieu_thang:
            if not self._la_phieu_da_thanh_toan(p):
                continue

            ngay = self._chuyen_ngay(getattr(p, "ngay_dat", None))
            if ngay is None:
                continue

            chi_so_tuan = min((ngay.day - 1) // 7, 3)
            tien_theo_tuan[nhan_tuan[chi_so_tuan]] += self._tinh_tien_phieu(p)

        gia_tri_lon_nhat = max(tien_theo_tuan.values(), default=0)

        if gia_tri_lon_nhat <= 0:
            self.canvas_tien.create_text(
                200, 110,
                text=f"Tháng {thong_tin_loc['thang_str']}: Chưa có dữ liệu doanh thu",
                font=("Arial", 11),
                fill="#757575"
            )
            return

        y = 45
        for tuan, tien in tien_theo_tuan.items():
            self.canvas_tien.create_text(
                10, y,
                text=tuan,
                anchor="w",
                font=("Arial", 9, "bold"),
                fill="#263238"
            )

            self.canvas_tien.create_rectangle(
                125, y - 9,
                325, y + 9,
                fill="#EEEEEE",
                outline=""
            )

            chieu_dai = 200 * tien / gia_tri_lon_nhat
            self.canvas_tien.create_rectangle(
                125, y - 9,
                125 + chieu_dai, y + 9,
                fill="#16A085",
                outline=""
            )

            self.canvas_tien.create_text(
                335, y,
                text=self._dinh_dang_tien(tien),
                anchor="w",
                font=("Arial", 9),
                fill="#263238"
            )

            y += 60

    def _ve_bieu_do_tien(self, ds_phieu):
        self.canvas_tien.delete("all")

        tien_theo_thu = {
            thu: 0.0 for thu in self.THU_TRONG_TUAN
        }

        for p in ds_phieu:
            if not self._la_phieu_da_thanh_toan(p):
                continue

            ngay = self._chuyen_ngay(
                getattr(p, "ngay_dat", None)
            )

            if ngay is None:
                continue

            thu = self.THU_TRONG_TUAN[ngay.weekday()]
            tien_theo_thu[thu] += self._tinh_tien_phieu(p)

        gia_tri_lon_nhat = max(
            tien_theo_thu.values(),
            default=0
        )

        if gia_tri_lon_nhat <= 0:
            self.canvas_tien.create_text(
                180, 100,
                text="Chưa có dữ liệu doanh thu",
                font=("Arial", 12),
                fill="#757575"
            )
            return

        y = 25

        for thu, tien in tien_theo_thu.items():
            self.canvas_tien.create_text(
                10, y,
                text=thu,
                anchor="w",
                font=("Arial", 9),
                fill="#263238"
            )

            self.canvas_tien.create_rectangle(
                85, y - 8,
                300, y + 8,
                fill="#EEEEEE",
                outline=""
            )

            chieu_dai = 215 * tien / gia_tri_lon_nhat

            self.canvas_tien.create_rectangle(
                85, y - 8,
                85 + chieu_dai, y + 8,
                fill="#2196F3",
                outline=""
            )

            self.canvas_tien.create_text(
                310, y,
                text=self._dinh_dang_tien(tien),
                anchor="w",
                font=("Arial", 8),
                fill="#263238"
            )

            y += 38

    def cap_nhat_thong_ke(self):
        try:
            tk_ban = self.quan_ly.thong_ke_ty_le_ban()

            tong_ban = tk_ban["tong_so_ban"]
            so_luong = tk_ban["so_luong"]

            ds_phieu_loc, thong_tin_loc = self._lay_phieu_theo_bo_loc()
            kieu = thong_tin_loc.get("kieu", "Hôm nay")

            tk_doanh_thu = self.quan_ly.thong_ke_doanh_thu(
                ds_phieu_loc
            )

            so_ban_ban = tong_ban - so_luong.get("Trong", 0)

            ty_le_lap_day = (
                so_ban_ban / tong_ban * 100
                if tong_ban > 0 else 0.0
            )

            for widget in self.khung_the.winfo_children():
                widget.destroy()

            cac_the = [
                (
                    "Doanh thu thực thu",
                    self._dinh_dang_tien(
                        tk_doanh_thu["doanh_thu_thuc_thu"]
                    ),
                    "#16A085"
                ),
                (
                    "Tiền cọc đang giữ",
                    self._dinh_dang_tien(
                        tk_doanh_thu["tien_coc_dang_giu"]
                    ),
                    "#F39C12"
                ),
                (
                    "Tỷ lệ lấp đầy bàn",
                    f"{ty_le_lap_day:.1f}% ({so_ban_ban}/{tong_ban})",
                    "#2980B9"
                ),
                (
                    "Tỷ lệ Hủy / No-show",
                    f"{tk_doanh_thu['ty_le_huy']:.1f}% "
                    f"({tk_doanh_thu['so_phieu_huy_no_show']} đơn)",
                    "#E74C3C"
                )
            ]

            for index, (ten, gia_tri, mau) in enumerate(cac_the):
                the = self._tao_the_thong_ke(
                    ten, gia_tri, mau
                )
                the.grid(
                    row=0,
                    column=index,
                    padx=6,
                    sticky="nsew"
                )
                self.khung_the.grid_columnconfigure(
                    index,
                    weight=1
                )

            if kieu == "Theo ngày":
                ngay_chon = thong_tin_loc["ngay"]
                ngay_str = ngay_chon.strftime("%d/%m/%Y")
                self.khung_trang_thai.config(
                    text=f"Tỷ lệ trạng thái bàn ngày ({ngay_str})"
                )
                self.khung_tien.config(
                    text=f"Doanh thu thực thu ngày ({ngay_str})"
                )
                self._ve_bieu_do_trang_thai_ngay(ds_phieu_loc, ngay_chon)
                self._ve_bieu_do_tien_theo_ngay(ds_phieu_loc, ngay_chon)

            elif kieu == "Theo tháng":
                thang_str = thong_tin_loc["thang_str"]
                self.khung_trang_thai.config(
                    text=f"Tỷ lệ trạng thái bàn theo tháng ({thang_str})"
                )
                self.khung_tien.config(
                    text=f"Doanh thu thực thu theo tháng ({thang_str})"
                )
                self._ve_bieu_do_trang_thai_thang(ds_phieu_loc, thong_tin_loc)
                self._ve_bieu_do_tien_theo_thang(ds_phieu_loc, thong_tin_loc)

            else:
                self.khung_trang_thai.config(
                    text="Tỷ lệ trạng thái bàn hiện tại"
                )
                self.khung_tien.config(
                    text="Doanh thu thực thu theo thứ trong tuần"
                )
                self._ve_bieu_do_trang_thai(so_luong)
                self._ve_bieu_do_tien(ds_phieu_loc)

            so_bao_tri = so_luong.get("Bao tri", 0)
            so_hoan_thanh = tk_doanh_thu["so_phieu_hoan_thanh"]

            tien_phat_coc = self._dinh_dang_tien(
                tk_doanh_thu["tien_coc_phat_no_show"]
            )

            self.lbl_ghi_chu.config(
                fg="#455A64",
                text=(
                    f"Đơn đã thanh toán: {so_hoan_thanh} phiếu | "
                    f"Cọc giữ lại do No-show: {tien_phat_coc} | "
                    f"Bàn đang bảo trì: {so_bao_tri} bàn"
                )
            )

        except Exception as loi:
            self.lbl_ghi_chu.config(
                text=f"Không thể cập nhật thống kê: {loi}",
                fg="#C62828"
            )

    def _hen_cap_nhat_tu_dong(self):
        if not self._dang_hoat_dong:
            return

        self._after_id = self.after(
            self.THOI_GIAN_CAP_NHAT,
            self._cap_nhat_dinh_ky
        )

    def _cap_nhat_dinh_ky(self):
        if not self._dang_hoat_dong:
            return

        self.cap_nhat_thong_ke()
        self._hen_cap_nhat_tu_dong()

    def _khi_huy_giao_dien(self, event):
        if event.widget is not self:
            return

        self._dang_hoat_dong = False

        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass

            self._after_id = None