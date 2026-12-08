
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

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
    luu_danh_sach_thuc_don
)


class KhachHangGUI(tk.Frame):
    """Giao diện quản lý khách hàng và thực đơn."""

    CAC_DANH_MUC = [
        "Khai vị",
        "Món chính",
        "Món lẩu",
        "Tráng miệng",
        "Đồ uống"
    ]

    def __init__(self, parent, quan_ly):
        super().__init__(parent, bg="#F8FAFC")

        self.quan_ly = quan_ly
        self.khach_dang_chon = None
        self.ds_mon = []

        self._tao_giao_dien()
        self._nap_khach_hang()
        self._nap_thuc_don()

    # =====================================
    # GIAO DIỆN CHÍNH
    # =====================================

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
            tabs,
            bg="white",
            padx=12,
            pady=12
        )

        self.tab_menu = tk.Frame(
            tabs,
            bg="white",
            padx=12,
            pady=12
        )

        tabs.add(self.tab_khach, text="Khách hàng")
        tabs.add(self.tab_menu, text="Thực đơn")

        self._tao_tab_khach()
        self._tao_tab_menu()

    # =====================================
    # TAB QUẢN LÝ KHÁCH HÀNG
    # =====================================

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
        search = tk.Frame(
            self.tab_khach,
            bg="white"
        )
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
            command=self._hien_tat_ca_khach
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

    # =====================================
    # TAB QUẢN LÝ THỰC ĐƠN
    # =====================================

    def _tao_tab_menu(self):
        top = tk.Frame(
            self.tab_menu,
            bg="white"
        )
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
            values=["Tất cả"] + self.CAC_DANH_MUC,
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
            text="+ Thêm món",
            command=self._them_mon
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            top,
            text="Sửa món",
            command=self._sua_mon
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            top,
            text="Xóa món",
            command=self._xoa_mon
        ).pack(side=tk.LEFT, padx=4)

        # Bảng thực đơn
        cols = ("ma", "ten", "gia", "dm")

        self.tree_menu = ttk.Treeview(
            self.tab_menu,
            columns=cols,
            show="headings",
            height=15,
            selectmode="browse"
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

        self.tree_menu.bind(
            "<Double-1>",
            lambda event: self._sua_mon()
        )

    # =====================================
    # KIỂM TRA THÔNG TIN KHÁCH HÀNG
    # =====================================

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

    # =====================================
    # TẠO MÃ KHÁCH HÀNG
    # =====================================

    def _ma_khach_moi(self):
        ds_so = [
            int(k.ma_kh[2:])
            for k in self.quan_ly.ds_khach
            if k.ma_kh.startswith("KH")
            and k.ma_kh[2:].isdigit()
        ]

        so = max(ds_so or [0]) + 1

        return f"KH{so:02d}"

    # =====================================
    # THÊM KHÁCH HÀNG
    # =====================================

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

            save_khach_json(
                self.quan_ly.ds_khach
            )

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

    # =====================================
    # CẬP NHẬT KHÁCH HÀNG
    # =====================================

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

            save_khach_json(
                self.quan_ly.ds_khach
            )

            save_phieu_json(
                self.quan_ly.ds_phieu
            )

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

    # =====================================
    # XÓA KHÁCH HÀNG
    # =====================================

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

        save_khach_json(
            self.quan_ly.ds_khach
        )

        self._nap_khach_hang()
        self._lam_moi()

    # =====================================
    # CHỌN KHÁCH HÀNG TRÊN BẢNG
    # =====================================

    def _chon_khach(self, _event=None):
        selected = self.tree_khach.selection()

        if not selected:
            return

        ma = self.tree_khach.item(
            selected[0],
            "values"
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

    # =====================================
    # HIỂN THỊ DANH SÁCH KHÁCH HÀNG
    # =====================================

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

    # =====================================
    # TÌM KIẾM KHÁCH HÀNG
    # =====================================

    def _tim(self):
        tu_khoa = self.search_var.get().strip().lower()

        ds = [
            k for k in self.quan_ly.ds_khach
            if tu_khoa in k.ten_kh.lower()
            or tu_khoa in k.sdt
        ]

        self._nap_khach_hang(ds)

    def _hien_tat_ca_khach(self):
        self.search_var.set("")
        self._nap_khach_hang()

    # =====================================
    # LÀM MỚI FORM KHÁCH HÀNG
    # =====================================

    def _lam_moi(self):
        self.khach_dang_chon = None

        for var in self.vars.values():
            var.set("")

        for item in self.tree_khach.selection():
            self.tree_khach.selection_remove(item)

    # =====================================
    # ĐỌC THỰC ĐƠN
    # =====================================

    def _nap_thuc_don(self):
        try:
            self.ds_mon = lay_danh_sach_thuc_don() or []
            self._loc_menu()

        except Exception as e:
            messagebox.showerror(
                "Thực đơn",
                f"Không thể đọc thực đơn: {e}",
                parent=self
            )

    # =====================================
    # LỌC THỰC ĐƠN THEO DANH MỤC
    # =====================================

    def _loc_menu(self):
        danh_muc = self.danh_muc_var.get()

        if danh_muc == "Tất cả":
            ds = self.ds_mon
        else:
            ds = [
                mon for mon in self.ds_mon
                if mon.get("danh_muc", "").casefold()
                == danh_muc.casefold()
            ]

        for item in self.tree_menu.get_children():
            self.tree_menu.delete(item)

        for mon in ds:
            ma = str(mon["ma_mon"])

            self.tree_menu.insert(
                "",
                tk.END,
                iid=ma,
                values=(
                    ma,
                    mon["ten_mon"],
                    f'{mon["don_gia"]:,.0f}đ',
                    mon["danh_muc"]
                )
            )

    # =====================================
    # LƯU THỰC ĐƠN
    # =====================================

    def _luu_thuc_don(self):
        try:
            self.ds_mon = luu_danh_sach_thuc_don(
                self.ds_mon
            )

            self._loc_menu()
            return True

        except Exception as e:
            messagebox.showerror(
                "Lỗi lưu thực đơn",
                f"Không thể lưu thực đơn:\n{e}",
                parent=self
            )
            return False

    # =====================================
    # LẤY MÓN ĐANG CHỌN
    # =====================================

    def _lay_mon_dang_chon(self):
        selected = self.tree_menu.selection()

        if not selected:
            messagebox.showwarning(
                "Chưa chọn món",
                "Vui lòng chọn món ăn trên bảng.",
                parent=self
            )
            return None

        ma_mon = str(selected[0])

        return next(
            (
                mon for mon in self.ds_mon
                if str(mon["ma_mon"]) == ma_mon
            ),
            None
        )

    # =====================================
    # THÊM MÓN ĂN
    # =====================================

    def _them_mon(self):
        ma_mon = simpledialog.askstring(
            "Thêm món",
            "Nhập mã món:",
            parent=self
        )

        if ma_mon is None:
            return

        ma_mon = ma_mon.strip()

        if not ma_mon:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Mã món không được để trống.",
                parent=self
            )
            return

        if any(
            str(mon["ma_mon"]).casefold() == ma_mon.casefold()
            for mon in self.ds_mon
        ):
            messagebox.showerror(
                "Trùng mã",
                "Mã món đã tồn tại.",
                parent=self
            )
            return

        ten_mon = simpledialog.askstring(
            "Thêm món",
            "Nhập tên món:",
            parent=self
        )

        if ten_mon is None:
            return

        ten_mon = ten_mon.strip()

        if not ten_mon:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Tên món không được để trống.",
                parent=self
            )
            return

        if any(
            str(mon["ten_mon"]).casefold() == ten_mon.casefold()
            for mon in self.ds_mon
        ):
            messagebox.showerror(
                "Trùng tên",
                "Tên món đã tồn tại.",
                parent=self
            )
            return

        don_gia = simpledialog.askinteger(
            "Thêm món",
            "Nhập đơn giá (VNĐ):",
            minvalue=1,
            parent=self
        )

        if don_gia is None:
            return

        danh_muc = self._nhap_danh_muc()

        if danh_muc is None:
            return

        mon_moi = {
            "ma_mon": ma_mon,
            "ten_mon": ten_mon,
            "don_gia": don_gia,
            "danh_muc": danh_muc
        }

        self.ds_mon.append(mon_moi)

        if self._luu_thuc_don():
            messagebox.showinfo(
                "Thành công",
                "Đã thêm món ăn vào thực đơn.",
                parent=self
            )
        else:
            self.ds_mon.remove(mon_moi)
            self._loc_menu()

    # =====================================
    # NHẬP DANH MỤC MÓN
    # =====================================

    def _nhap_danh_muc(self, mac_dinh="Món chính"):
        cua_so = tk.Toplevel(self)
        cua_so.title("Chọn danh mục")
        cua_so.transient(self.winfo_toplevel())
        cua_so.grab_set()
        cua_so.resizable(False, False)

        ket_qua = {"value": None}

        khung = tk.Frame(cua_so, padx=15, pady=15)
        khung.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            khung,
            text="Chọn danh mục món ăn:"
        ).pack(anchor="w", pady=(0, 7))

        bien = tk.StringVar(value=mac_dinh)

        combo = ttk.Combobox(
            khung,
            textvariable=bien,
            values=self.CAC_DANH_MUC,
            state="readonly",
            width=25
        )
        combo.pack(fill=tk.X, pady=5)

        def xac_nhan():
            gia_tri = bien.get().strip()

            if gia_tri not in self.CAC_DANH_MUC:
                messagebox.showwarning(
                    "Danh mục",
                    "Vui lòng chọn danh mục hợp lệ.",
                    parent=cua_so
                )
                return

            ket_qua["value"] = gia_tri
            cua_so.destroy()

        def huy():
            cua_so.destroy()

        nut = tk.Frame(khung)
        nut.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(
            nut,
            text="Xác nhận",
            command=xac_nhan
        ).pack(side=tk.RIGHT, padx=3)

        ttk.Button(
            nut,
            text="Hủy",
            command=huy
        ).pack(side=tk.RIGHT, padx=3)

        cua_so.protocol("WM_DELETE_WINDOW", huy)

        cua_so.update_idletasks()

        x = self.winfo_rootx() + 80
        y = self.winfo_rooty() + 80

        cua_so.geometry(f"+{x}+{y}")

        self.wait_window(cua_so)

        return ket_qua["value"]

    # =====================================
    # SỬA MÓN ĂN
    # =====================================

    def _sua_mon(self):
        mon = self._lay_mon_dang_chon()

        if mon is None:
            return

        ten_mon = simpledialog.askstring(
            "Sửa món",
            "Nhập tên món mới:",
            initialvalue=mon["ten_mon"],
            parent=self
        )

        if ten_mon is None:
            return

        ten_mon = ten_mon.strip()

        if not ten_mon:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Tên món không được để trống.",
                parent=self
            )
            return

        if any(
            m is not mon
            and str(m["ten_mon"]).casefold() == ten_mon.casefold()
            for m in self.ds_mon
        ):
            messagebox.showerror(
                "Trùng tên",
                "Tên món đã tồn tại.",
                parent=self
            )
            return

        don_gia = simpledialog.askinteger(
            "Sửa món",
            "Nhập đơn giá mới (VNĐ):",
            initialvalue=int(mon["don_gia"]),
            minvalue=1,
            parent=self
        )

        if don_gia is None:
            return

        danh_muc = self._nhap_danh_muc(
            mon.get("danh_muc", "Món chính")
        )

        if danh_muc is None:
            return

        du_lieu_cu = mon.copy()

        mon["ten_mon"] = ten_mon
        mon["don_gia"] = don_gia
        mon["danh_muc"] = danh_muc

        if self._luu_thuc_don():
            messagebox.showinfo(
                "Thành công",
                "Đã cập nhật món ăn.",
                parent=self
            )
        else:
            mon.update(du_lieu_cu)
            self._loc_menu()

    # =====================================
    # XÓA MÓN ĂN
    # =====================================

    def _xoa_mon(self):
        mon = self._lay_mon_dang_chon()

        if mon is None:
            return

        xac_nhan = messagebox.askyesno(
            "Xác nhận xóa",
            f"Bạn có chắc muốn xóa món '{mon['ten_mon']}'?",
            parent=self
        )

        if not xac_nhan:
            return

        vi_tri = self.ds_mon.index(mon)
        self.ds_mon.remove(mon)

        if self._luu_thuc_don():
            messagebox.showinfo(
                "Thành công",
                f"Đã xóa món '{mon['ten_mon']}'.",
                parent=self
            )
        else:
            self.ds_mon.insert(vi_tri, mon)
            self._loc_menu()
