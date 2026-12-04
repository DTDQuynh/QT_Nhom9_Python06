
import tkinter as tk
from tkinter import ttk
from datetime import datetime


class ThongKeGUI(tk.Frame):
    MAU_TRANG_THAI = {
        "Trong": "#4CAF50",
        "Da dat": "#FFC107",
        "Dang phuc vu": "#F44336",
        "Bao tri": "#9E9E9E"
    }

    THOI_GIAN_CAP_NHAT = 2000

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

        self.btn_loc = ttk.Button(
            khung_loc,
            text="Áp dụng",
            command=self.cap_nhat_thong_ke
        )
        self.btn_loc.pack(side="left", padx=8)

        ttk.Button(
            khung_loc,
            text="Làm mới",
            command=self._lam_moi_bo_loc
        ).pack(side="left", padx=5)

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
            text="Tiền cọc theo thứ trong tuần",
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

    def _doi_kieu_loc(self, event=None):
        """Hiện ô nhập ngày hoặc tháng tùy bộ lọc."""

        self.lbl_ngay.pack_forget()
        self.entry_ngay.pack_forget()
        self.lbl_thang.pack_forget()
        self.entry_thang.pack_forget()

        kieu = self.combo_loc.get()

        if kieu == "Theo ngày":
            self.lbl_ngay.pack(side="left", padx=5)
            self.entry_ngay.pack(side="left", padx=3)

        elif kieu == "Theo tháng":
            self.lbl_thang.pack(side="left", padx=5)
            self.entry_thang.pack(side="left", padx=3)

    def _lam_moi_bo_loc(self):
        self.combo_loc.set("Hôm nay")
        self.entry_ngay.delete(0, tk.END)
        self.entry_thang.delete(0, tk.END)
        self._doi_kieu_loc()
        self.cap_nhat_thong_ke()

    def _chuyen_ngay(self, gia_tri):
        """Chuyển chuỗi ngày về dạng date."""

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

    def _lay_phieu_theo_bo_loc(self):
        """Lọc phiếu đặt theo ngày hoặc tháng."""

        ds_phieu = self.quan_ly.ds_phieu
        kieu = self.combo_loc.get()

        if kieu == "Hôm nay":
            ngay_chon = datetime.now().date()

            return [
                p for p in ds_phieu
                if self._chuyen_ngay(p.ngay_dat) == ngay_chon
            ]

        if kieu == "Theo ngày":
            ngay_nhap = self.entry_ngay.get().strip()

            try:
                ngay_chon = datetime.strptime(
                    ngay_nhap,
                    "%d/%m/%Y"
                ).date()
            except ValueError:
                raise ValueError(
                    "Ngày không hợp lệ. Hãy nhập theo dạng dd/mm/yyyy."
                )

            return [
                p for p in ds_phieu
                if self._chuyen_ngay(p.ngay_dat) == ngay_chon
            ]

        if kieu == "Theo tháng":
            thang_nhap = self.entry_thang.get().strip()

            try:
                thang_chon = datetime.strptime(
                    thang_nhap,
                    "%m/%Y"
                ).strftime("%m/%Y")
            except ValueError:
                raise ValueError(
                    "Tháng không hợp lệ. Hãy nhập theo dạng mm/yyyy."
                )

            ket_qua = []

            for p in ds_phieu:
                ngay = self._chuyen_ngay(p.ngay_dat)

                if ngay and ngay.strftime("%m/%Y") == thang_chon:
                    ket_qua.append(p)

            return ket_qua

        return list(ds_phieu)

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
                text=trang_thai,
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

    def _ve_bieu_do_tien(self, ds_phieu):
        """Vẽ tổng tiền cọc theo từng ngày trong tuần."""

        self.canvas_tien.delete("all")

        tien_theo_thu = {
            thu: 0 for thu in self.THU_TRONG_TUAN
        }

        for p in ds_phieu:
            ngay = self._chuyen_ngay(p.ngay_dat)

            if ngay is None:
                continue

            thu = self.THU_TRONG_TUAN[ngay.weekday()]
            tien_theo_thu[thu] += p.tien_coc

        gia_tri_lon_nhat = max(
            tien_theo_thu.values(),
            default=0
        )

        if gia_tri_lon_nhat <= 0:
            self.canvas_tien.create_text(
                180, 100,
                text="Chưa có dữ liệu tiền cọc",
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
        """Lấy dữ liệu Backend và áp dụng bộ lọc."""

        try:
            # Luôn lấy trạng thái bàn mới nhất từ Backend.
            tk_ban = self.quan_ly.thong_ke_ty_le_ban()

            # Gọi hàm thống kê doanh thu của Backend.
            tk_doanh_thu = self.quan_ly.thong_ke_doanh_thu()

            tong_ban = tk_ban["tong_so_ban"]
            so_luong = tk_ban["so_luong"]

            # Lọc phiếu theo thời gian người dùng chọn.
            ds_phieu_loc = self._lay_phieu_theo_bo_loc()

            tong_phieu = len(ds_phieu_loc)
            tong_tien_coc = sum(
                p.tien_coc for p in ds_phieu_loc
            )
            tong_gia_tri = sum(
                p.tinh_tong_tien_phieu()
                for p in ds_phieu_loc
            )

            # Xóa các thẻ cũ.
            for widget in self.khung_the.winfo_children():
                widget.destroy()

            cac_the = [
                ("Tổng số bàn", tong_ban, "#34495E"),
                ("Bàn trống", so_luong.get("Trong", 0), "#27AE60"),
                ("Bàn đã đặt", so_luong.get("Da dat", 0), "#F39C12"),
                ("Đang phục vụ", so_luong.get("Dang phuc vu", 0), "#E74C3C"),
                ("Số phiếu theo bộ lọc", tong_phieu, "#2980B9"),
                ("Tổng tiền cọc", self._dinh_dang_tien(tong_tien_coc), "#16A085")
            ]

            for index, (ten, gia_tri, mau) in enumerate(cac_the):
                the = self._tao_the_thong_ke(
                    ten,
                    gia_tri,
                    mau
                )

                the.grid(
                    row=0,
                    column=index,
                    padx=4,
                    sticky="nsew"
                )

                self.khung_the.grid_columnconfigure(
                    index,
                    weight=1
                )

            self._ve_bieu_do_trang_thai(so_luong)
            self._ve_bieu_do_tien(ds_phieu_loc)

            so_bao_tri = so_luong.get("Bao tri", 0)

            self.lbl_ghi_chu.config(
                fg="#455A64",
                text=(
                    f"Bàn bảo trì: {so_bao_tri} bàn | "
                    f"Tổng giá trị phiếu dự kiến theo bộ lọc: "
                    f"{self._dinh_dang_tien(tong_gia_tri)} | "
                    "Doanh thu thực tế đã thanh toán chưa được "
                    "phân loại trong dữ liệu Backend hiện tại."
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