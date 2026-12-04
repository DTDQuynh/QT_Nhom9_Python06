
import tkinter as tk
from tkinter import ttk, messagebox

from models.khach_hang import KhachHang
from services.io_khach_phieu import (
    save_khach_json,
    save_phieu_json
)
from services.validator import (
    kiem_tra_sdt,
    kiem_tra_email
)
from services.crawl_menu_service import (
    lay_danh_sach_thuc_don,
    loc_mon_theo_danh_muc
)


class KhachHangGUI(tk.Frame):
    """Giao diện quản lý khách hàng và xem thực đơn."""

    def __init__(self, parent, quan_ly):
        super().__init__(parent, bg="#F8FAFC")

        self.quan_ly = quan_ly
        self.khach_dang_chon = None
        self.ds_mon = []

        self._tao_giao_dien()
        self._nap_khach_hang()
        self._nap_thuc_don()

    def _tao_giao_dien(self):
        tk.Label(
            self,
            text="QUẢN LÝ KHÁCH HÀNG & THỰC ĐƠN",
            font=("Segoe UI", 16, "bold"),
            bg="#F8FAFC",
            fg="#0F172A"
        ).pack(anchor="w", pady=(0, 10))

        tabs = ttk.Notebook(self)
        tabs.pack(fill=tk.BOTH, expand=True)

        self.tab_khach = tk.Frame(
            tabs, bg="white", padx=12, pady=12
        )
        self.tab_menu = tk.Frame(
            tabs, bg="white", padx=12, pady=12
        )

        tabs.add(self.tab_khach, text="Khách hàng")
        tabs.add(self.tab_menu, text="Thực đơn")

        self._tao_tab_khach()
        self._tao_tab_menu()

    # ==============================
    # TAB QUẢN LÝ KHÁCH HÀNG
    # ==============================

    def _tao_tab_khach(self):
        form = tk.LabelFrame(
            self.tab_khach,
            text="Thông tin khách hàng",
            bg="white",
            padx=10,
            pady=10
        )
        form.pack(fill=tk.X)

        self.vars = {
            k: tk.StringVar()
            for k in ("ten", "sdt", "email")
        }

        fields = [
            ("Họ tên", "ten"),
            ("Số điện thoại", "sdt"),
            ("Email", "email")
        ]

        for i, (label, key) in enumerate(fields):
            cell = tk.Frame(form, bg="white")
            cell.grid(
                row=0,
                column=i,
                sticky="ew",
                padx=6,
                pady=4
            )

            tk.Label(
                cell,
                text=label,
                bg="white"
            ).pack(anchor="w")

            ttk.Entry(
                cell,
                textvariable=self.vars[key],
                width=30
            ).pack(fill=tk.X, pady=3)

            form.grid_columnconfigure(i, weight=1)

        buttons = tk.Frame(form, bg="white")
        buttons.grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="e",
            pady=6
        )

        ttk.Button(
            buttons,
            text="Thêm khách",
            command=self._them
        ).pack(side=tk.LEFT, padx=3)

        ttk.Button(
            buttons,
            text="Cập nhật",
            command=self._sua
        ).pack(side=tk.LEFT, padx=3)

        ttk.Button(
            buttons,
            text="Xóa khách",
            command=self._xoa
        ).pack(side=tk.LEFT, padx=3)

        ttk.Button(
            buttons,
            text="Làm mới",
            command=self._lam_moi
        ).pack(side=tk.LEFT, padx=3)

        # Tìm kiếm khách hàng
        search = tk.Frame(self.tab_khach, bg="white")
        search.pack(fill=tk.X, pady=(10, 5))

        tk.Label(
            search,
            text="Tìm theo tên hoặc SĐT:",
            bg="white"
        ).pack(side=tk.LEFT)

        self.search_var = tk.StringVar()

        ttk.Entry(
            search,
            textvariable=self.search_var,
            width=30
        ).pack(side=tk.LEFT, padx=7)

        ttk.Button(
            search,
            text="Tìm",
            command=self._tim
        ).pack(side=tk.LEFT)

        ttk.Button(
            search,
            text="Hiện tất cả",
            command=self._nap_khach_hang
        ).pack(side=tk.LEFT, padx=5)

        # Bảng khách hàng
        cols = ("ma", "ten", "sdt", "email")

        self.tree_khach = ttk.Treeview(
            self.tab_khach,
            columns=cols,
            show="headings",
            height=13
        )

        for col, title, width in (
            ("ma", "Mã KH", 90),
            ("ten", "Họ tên", 220),
            ("sdt", "Số điện thoại", 140),
            ("email", "Email", 250)
        ):
            self.tree_khach.heading(col, text=title)
            self.tree_khach.column(
                col,
                width=width,
                anchor="center"
            )

        self.tree_khach.pack(
            fill=tk.BOTH,
            expand=True
        )

        self.tree_khach.bind(
            "<<TreeviewSelect>>",
            self._chon_khach
        )

    # ==============================
    # TAB THỰC ĐƠN
    # ==============================

    def _tao_tab_menu(self):
        top = tk.Frame(self.tab_menu, bg="white")
        top.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            top,
            text="Danh mục:",
            bg="white"
        ).pack(side=tk.LEFT)

        self.danh_muc_var = tk.StringVar(
            value="Tất cả"
        )

        self.combo_danh_muc = ttk.Combobox(
            top,
            textvariable=self.danh_muc_var,
            state="readonly",
            values=[
                "Tất cả",
                "Khai vị",
                "Món chính",
                "Tráng miệng",
                "Đồ uống"
            ],
            width=20
        )

        self.combo_danh_muc.pack(
            side=tk.LEFT,
            padx=7
        )

        self.combo_danh_muc.bind(
            "<<ComboboxSelected>>",
            lambda event: self._loc_menu()
        )

        ttk.Button(
            top,
            text="Nạp lại thực đơn",
            command=self._nap_thuc_don
        ).pack(side=tk.LEFT, padx=5)

        cols = ("ma", "ten", "gia", "dm")

        self.tree_menu = ttk.Treeview(
            self.tab_menu,
            columns=cols,
            show="headings",
            height=15
        )

        for col, title, width in (
            ("ma", "Mã món", 100),
            ("ten", "Tên món", 300),
            ("gia", "Đơn giá", 150),
            ("dm", "Danh mục", 180)
        ):
            self.tree_menu.heading(col, text=title)
            self.tree_menu.column(
                col,
                width=width,
                anchor="center"
            )

        self.tree_menu.pack(
            fill=tk.BOTH,
            expand=True
        )

    # ==============================
    # KIỂM TRA THÔNG TIN KHÁCH
    # ==============================

    def _kiem_tra_form(self):
        ten = self.vars["ten"].get().strip()
        sdt = self.vars["sdt"].get()
        email = self.vars["email"].get()

        if not ten:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Vui lòng nhập họ tên.",
                parent=self
            )
            return None

        hop_le, thong_bao = kiem_tra_sdt(sdt)

        if not hop_le:
            messagebox.showerror(
                "Số điện thoại",
                thong_bao,
                parent=self
            )
            return None

        hop_le, thong_bao = kiem_tra_email(
            email,
            cho_phep_trong=True
        )

        if not hop_le:
            messagebox.showerror(
                "Email",
                thong_bao,
                parent=self
            )
            return None

        return ten, sdt.strip(), email.strip()

    # Tạo mã khách hàng tự động
    def _ma_khach_moi(self):
        ds_so = [
            int(k.ma_kh[2:])
            for k in self.quan_ly.ds_khach
            if k.ma_kh.startswith("KH")
            and k.ma_kh[2:].isdigit()
        ]

        so = max(ds_so or [0]) + 1
        return f"KH{so:02d}"

    # ==============================
    # THÊM KHÁCH HÀNG
    # ==============================

    def _them(self):
        data = self._kiem_tra_form()

        if not data:
            return

        ten, sdt, email = data

        if self.quan_ly.tim_khach_theo_sdt(sdt):
            messagebox.showerror(
                "Trùng số điện thoại",
                "Số điện thoại đã tồn tại.",
                parent=self
            )
            return

        try:
            kh = KhachHang(
                self._ma_khach_moi(),
                ten,
                sdt,
                email
            )

            self.quan_ly.ds_khach.append(kh)
            save_khach_json(self.quan_ly.ds_khach)

            self._nap_khach_hang()
            self._lam_moi()

            messagebox.showinfo(
                "Thành công",
                "Đã thêm khách hàng.",
                parent=self
            )

        except (ValueError, TypeError, OSError) as e:
            messagebox.showerror(
                "Lỗi",
                str(e),
                parent=self
            )

    # ==============================
    # CẬP NHẬT KHÁCH HÀNG
    # ==============================

    def _sua(self):
        if not self.khach_dang_chon:
            messagebox.showwarning(
                "Chưa chọn",
                "Chọn khách hàng cần cập nhật.",
                parent=self
            )
            return

        data = self._kiem_tra_form()

        if not data:
            return

        ten, sdt, email = data
        kh = self.khach_dang_chon

        khac = self.quan_ly.tim_khach_theo_sdt(sdt)

        if khac is not None and khac is not kh:
            messagebox.showerror(
                "Trùng số điện thoại",
                "Số điện thoại đã thuộc khách hàng khác.",
                parent=self
            )
            return

        try:
            kh.ten_kh = ten
            kh.sdt = sdt
            kh.email = email

            # Cập nhật thông tin khách trong các phiếu liên quan
            for phieu in self.quan_ly.ds_phieu:
                if phieu.khach_hang.ma_kh == kh.ma_kh:
                    phieu.khach_hang.ten_kh = ten
                    phieu.khach_hang.sdt = sdt
                    phieu.khach_hang.email = email

            save_khach_json(self.quan_ly.ds_khach)
            save_phieu_json(self.quan_ly.ds_phieu)

            self._nap_khach_hang()
            self._lam_moi()

            messagebox.showinfo(
                "Thành công",
                "Đã cập nhật khách hàng.",
                parent=self
            )

        except (ValueError, TypeError, OSError) as e:
            messagebox.showerror(
                "Lỗi",
                str(e),
                parent=self
            )

    # ==============================
    # XÓA KHÁCH HÀNG
    # ==============================

    def _xoa(self):
        if not self.khach_dang_chon:
            messagebox.showwarning(
                "Chưa chọn",
                "Chọn khách hàng cần xóa.",
                parent=self
            )
            return

        kh = self.khach_dang_chon

        # Không xóa khách còn phiếu đặt
        if any(
            p.khach_hang.ma_kh == kh.ma_kh
            for p in self.quan_ly.ds_phieu
        ):
            messagebox.showerror(
                "Không thể xóa",
                "Khách hàng đang có phiếu đặt bàn. "
                "Hãy xử lý phiếu trước.",
                parent=self
            )
            return

        xac_nhan = messagebox.askyesno(
            "Xác nhận",
            f"Xóa khách hàng {kh.ten_kh}?",
            parent=self
        )

        if not xac_nhan:
            return

        self.quan_ly.ds_khach.remove(kh)
        save_khach_json(self.quan_ly.ds_khach)

        self._nap_khach_hang()
        self._lam_moi()

    # ==============================
    # CHỌN KHÁCH HÀNG TRÊN BẢNG
    # ==============================

    def _chon_khach(self, _event=None):
        selected = self.tree_khach.selection()

        if not selected:
            return

        ma = self.tree_khach.item(
            selected[0], "values"
        )[0]

        self.khach_dang_chon = next(
            (
                k for k in self.quan_ly.ds_khach
                if k.ma_kh == ma
            ),
            None
        )

        if self.khach_dang_chon:
            self.vars["ten"].set(
                self.khach_dang_chon.ten_kh
            )
            self.vars["sdt"].set(
                self.khach_dang_chon.sdt
            )
            self.vars["email"].set(
                self.khach_dang_chon.email
            )

    # Nạp danh sách khách hàng
    def _nap_khach_hang(self, danh_sach=None):
        for item in self.tree_khach.get_children():
            self.tree_khach.delete(item)

        ds = (
            danh_sach
            if danh_sach is not None
            else self.quan_ly.ds_khach
        )

        for k in ds:
            self.tree_khach.insert(
                "",
                tk.END,
                values=(
                    k.ma_kh,
                    k.ten_kh,
                    k.sdt,
                    k.email
                )
            )

    # Tìm kiếm khách hàng
    def _tim(self):
        tu_khoa = self.search_var.get().strip().lower()

        ds = [
            k for k in self.quan_ly.ds_khach
            if tu_khoa in k.ten_kh.lower()
            or tu_khoa in k.sdt
        ]

        self._nap_khach_hang(ds)

    # Làm mới form
    def _lam_moi(self):
        self.khach_dang_chon = None

        for var in self.vars.values():
            var.set("")

    # ==============================
    # QUẢN LÝ THỰC ĐƠN
    # ==============================

    def _nap_thuc_don(self):
        try:
            self.ds_mon = lay_danh_sach_thuc_don()
            self._loc_menu()

        except Exception as e:
            messagebox.showerror(
                "Thực đơn",
                f"Không thể nạp thực đơn: {e}",
                parent=self
            )

    def _loc_menu(self):
        danh_muc = self.danh_muc_var.get()

        if danh_muc == "Tất cả":
            ds = self.ds_mon
        else:
            ds = loc_mon_theo_danh_muc(danh_muc)

        for item in self.tree_menu.get_children():
            self.tree_menu.delete(item)

        for mon in ds:
            self.tree_menu.insert(
                "",
                tk.END,
                values=(
                    mon["ma_mon"],
                    mon["ten_mon"],
                    f'{mon["don_gia"]:,.0f}đ',
                    mon["danh_muc"]
                )
            )
