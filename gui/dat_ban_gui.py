
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from services.validator import (
    kiem_tra_sdt,
    kiem_tra_email,
    kiem_tra_ngay_gio
)
from services.crawl_menu_service import lay_danh_sach_thuc_don


class DatBanGUI(tk.Frame):
    """Form tạo phiếu đặt bàn."""

    def __init__(self, parent, quan_ly):
        super().__init__(parent, bg="#F8FAFC")

        self.quan_ly = quan_ly
        self.ds_mon_dat = []
        self.ds_thuc_don = lay_danh_sach_thuc_don()

        # Tạo vùng cuộn cho toàn bộ trang Quản lý đặt bàn
        self.canvas = tk.Canvas(self, bg="#F8FAFC", highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.scroll_frame = tk.Frame(self.canvas, bg="#F8FAFC")

        self.scroll_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        # Tự động giãn chiều rộng nội dung khớp với cửa sổ
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width)
        )

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Hỗ trợ cuộn bằng con lăn chuột
        self.canvas.bind_all("<MouseWheel>", self._cuon_chuot)

        self._tao_giao_dien()
        self._nap_ban()
        self._nap_phieu()
        self._nap_mon_dat()

    def _cuon_chuot(self, event):
        if self.canvas.winfo_exists():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _tao_giao_dien(self):
        tk.Label(
            self.scroll_frame,
            text="QUẢN LÝ ĐẶT BÀN",
            font=("Segoe UI", 16, "bold"),
            bg="#F8FAFC",
            fg="#0F172A"
        ).pack(anchor="w", pady=(0, 12))

        form = tk.LabelFrame(
            self.scroll_frame,
            text="Thông tin đặt bàn",
            padx=12,
            pady=10,
            bg="white",
            font=("Segoe UI", 10, "bold")
        )
        form.pack(fill=tk.X, pady=(0, 12))

        self.entries = {}

        fields = [
            ("Họ tên khách hàng", "ten_kh"),
            ("Số điện thoại", "sdt"),
            ("Email (không bắt buộc)", "email"),
            ("Ngày đặt (DD/MM/YYYY)", "ngay"),
            ("Giờ đặt (HH:MM)", "gio"),
            ("Số ghế cần", "so_ghe")
        ]

        for i, (label, key) in enumerate(fields):
            row, col = divmod(i, 3)

            cell = tk.Frame(form, bg="white")
            cell.grid(
                row=row,
                column=col,
                sticky="ew",
                padx=6,
                pady=5
            )

            tk.Label(
                cell,
                text=label,
                bg="white"
            ).pack(anchor="w")

            ent = ttk.Entry(cell, width=27)
            ent.pack(fill=tk.X, pady=(3, 0))
            self.entries[key] = ent

        self.entries["ngay"].insert(
            0, datetime.now().strftime("%d/%m/%Y")
        )
        self.entries["gio"].insert(0, "18:00")
        self.entries["so_ghe"].insert(0, "2")

        for col in range(3):
            form.grid_columnconfigure(col, weight=1)

        # Chọn bàn
        choose = tk.Frame(form, bg="white")
        choose.grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="ew",
            padx=6,
            pady=6
        )

        tk.Label(
            choose,
            text="Bàn phù hợp:",
            bg="white"
        ).pack(side=tk.LEFT)

        self.combo_ban = ttk.Combobox(
            choose,
            state="readonly",
            width=32
        )
        self.combo_ban.pack(side=tk.LEFT, padx=8)

        ttk.Button(
            choose,
            text="Làm mới bàn",
            command=self._nap_ban
        ).pack(side=tk.LEFT)

        # Chọn món đặt trước
        mon_frame = tk.LabelFrame(
            form,
            text="Món ăn đặt trước (không bắt buộc)",
            bg="white",
            padx=8,
            pady=6
        )
        mon_frame.grid(
            row=3,
            column=0,
            columnspan=3,
            sticky="ew",
            padx=6,
            pady=5
        )

        self.combo_mon = ttk.Combobox(
            mon_frame,
            state="readonly",
            width=48
        )
        self.combo_mon.pack(side=tk.LEFT, padx=4)

        self.entry_so_luong = ttk.Entry(
            mon_frame,
            width=6
        )
        self.entry_so_luong.insert(0, "1")
        self.entry_so_luong.pack(side=tk.LEFT, padx=4)

        ttk.Button(
            mon_frame,
            text="Thêm món",
            command=self._them_mon
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            mon_frame,
            text="Xóa món chọn",
            command=self._xoa_mon
        ).pack(side=tk.LEFT, padx=4)

        # Bảng món đặt trước
        self.tree_mon = ttk.Treeview(
            form,
            columns=("ten", "sl", "gia", "tt"),
            show="headings",
            height=2
        )

        for col, title, width in (
            ("ten", "Món", 260),
            ("sl", "SL", 50),
            ("gia", "Đơn giá", 100),
            ("tt", "Thành tiền", 120)
        ):
            self.tree_mon.heading(col, text=title)
            self.tree_mon.column(
                col,
                width=width,
                anchor="center"
            )

        self.tree_mon.grid(
            row=4,
            column=0,
            columnspan=3,
            sticky="ew",
            padx=6,
            pady=4
        )

        # Nút chức năng
        actions = tk.Frame(form, bg="white")
        actions.grid(
            row=5,
            column=0,
            columnspan=3,
            sticky="e",
            padx=6,
            pady=5
        )

        ttk.Button(
            actions,
            text="Tạo phiếu đặt bàn",
            command=self._dat_ban
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            actions,
            text="Xóa form",
            command=self._xoa_form
        ).pack(side=tk.LEFT, padx=4)

        # Bảng danh sách phiếu đặt
        tk.Label(
            self.scroll_frame,
            text="Danh sách phiếu đặt",
            font=("Segoe UI", 12, "bold"),
            bg="#F8FAFC"
        ).pack(anchor="w", pady=(2, 6))

        table_frame = tk.Frame(self.scroll_frame, bg="white")
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
    
        columns = (
            "ma", "khach", "sdt",
            "ban", "ngay", "gio", "coc"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=15
        )

        headings = {
            "ma": "Mã phiếu",
            "khach": "Khách hàng",
            "sdt": "SĐT",
            "ban": "Bàn",
            "ngay": "Ngày đặt",
            "gio": "Giờ đặt",
            "coc": "Tiền cọc"
        }

        widths = {
            "ma": 85,
            "khach": 160,
            "sdt": 105,
            "ban": 80,
            "ngay": 105,
            "gio": 75,
            "coc": 110
        }

        for col, title in headings.items():
            self.tree.heading(col, text=title)
            self.tree.column(
                col,
                width=widths[col],
                anchor="center"
            )

        tree_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
    # Nạp danh sách bàn trống
    def _nap_ban(self):
        if not hasattr(self, "combo_ban"):
            return
        self._cap_nhat_ban_phu_hop()

    def _cap_nhat_ban_phu_hop(self):
        try:
            so_ghe = int(self.entries["so_ghe"].get())
            if so_ghe <= 0:
                so_ghe = 1
        except ValueError:
            so_ghe = 1

        self.ban_phu_hop = [
            b for b in self.quan_ly.ds_ban
            if b.trang_thai == "Trong"
            and b.so_ghe >= so_ghe
        ]

        self.combo_ban["values"] = [
            f"{b.ma_ban} - {b.so_ghe} ghế - "
            f"{b.don_gia_ban:,.0f}đ"
            for b in self.ban_phu_hop
        ]

        if self.ban_phu_hop:
            self.combo_ban.current(0)
        else:
            self.combo_ban.set("Không có bàn phù hợp")

    # Nạp thực đơn
    def _nap_mon_dat(self):
        self.combo_mon["values"] = [
            f'{m["ma_mon"]} - {m["ten_mon"]} - '
            f'{m["don_gia"]:,.0f}đ'
            for m in self.ds_thuc_don
        ]

        if self.ds_thuc_don:
            self.combo_mon.current(0)

    # Thêm món vào phiếu
    def _them_mon(self):
        index = self.combo_mon.current()

        if index < 0:
            messagebox.showwarning(
                "Chưa chọn món",
                "Vui lòng chọn món ăn.",
                parent=self
            )
            return

        try:
            so_luong = int(self.entry_so_luong.get().strip())
            if so_luong <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Số lượng",
                "Số lượng phải là số nguyên lớn hơn 0.",
                parent=self
            )
            return

        mon = self.ds_thuc_don[index]

        da_co = next(
            (
                x for x in self.ds_mon_dat
                if x["ma_mon"] == mon["ma_mon"]
            ),
            None
        )

        if da_co:
            da_co["so_luong"] += so_luong
            da_co["thanh_tien"] = (
                da_co["don_gia"] * da_co["so_luong"]
            )
        else:
            self.ds_mon_dat.append({
                "ma_mon": mon["ma_mon"],
                "ten_mon": mon["ten_mon"],
                "so_luong": so_luong,
                "don_gia": mon["don_gia"],
                "thanh_tien": mon["don_gia"] * so_luong
            })

        self._hien_thi_mon_dat()

    # Xóa món khỏi phiếu
    def _xoa_mon(self):
        selected = self.tree_mon.selection()

        if not selected:
            messagebox.showwarning(
                "Chưa chọn món",
                "Vui lòng chọn món cần xóa.",
                parent=self
            )
            return

        ten_mon = self.tree_mon.item(
            selected[0], "values"
        )[0]

        self.ds_mon_dat = [
            m for m in self.ds_mon_dat
            if m["ten_mon"] != ten_mon
        ]

        self._hien_thi_mon_dat()

    # Hiển thị món đặt trước
    def _hien_thi_mon_dat(self):
        for item in self.tree_mon.get_children():
            self.tree_mon.delete(item)

        for mon in self.ds_mon_dat:
            self.tree_mon.insert(
                "",
                tk.END,
                values=(
                    mon["ten_mon"],
                    mon["so_luong"],
                    f'{mon["don_gia"]:,.0f}đ',
                    f'{mon["thanh_tien"]:,.0f}đ'
                )
            )

    # Hiển thị danh sách phiếu
    def _nap_phieu(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for p in self.quan_ly.ds_phieu:
            self.tree.insert(
                "",
                tk.END,
                values=(
                    p.ma_phieu,
                    p.khach_hang.ten_kh,
                    p.khach_hang.sdt,
                    p.ban.ma_ban,
                    p.ngay_dat,
                    p.gio_dat,
                    f"{p.tien_coc:,.0f}đ"
                )
            )

    # Tạo phiếu đặt bàn
    def _dat_ban(self):
        ten = self.entries["ten_kh"].get().strip()
        sdt = self.entries["sdt"].get()
        email = self.entries["email"].get()
        ngay = self.entries["ngay"].get().strip()
        gio = self.entries["gio"].get().strip()

        try:
            so_ghe = int(self.entries["so_ghe"].get().strip())
            if so_ghe <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Dữ liệu không hợp lệ",
                "Số ghế phải là số nguyên lớn hơn 0.",
                parent=self
            )
            return

        if not ten:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Vui lòng nhập họ tên khách hàng.",
                parent=self
            )
            return

        # Kiểm tra số điện thoại
        hop_le, thong_bao = kiem_tra_sdt(sdt)
        if not hop_le:
            messagebox.showerror(
                "Số điện thoại", thong_bao, parent=self
            )
            return

        # Kiểm tra email
        hop_le, thong_bao = kiem_tra_email(
            email, cho_phep_trong=True
        )
        if not hop_le:
            messagebox.showerror(
                "Email", thong_bao, parent=self
            )
            return

        # Kiểm tra ngày giờ
        hop_le, thong_bao = kiem_tra_ngay_gio(
            f"{ngay} {gio}"
        )
        if not hop_le:
            messagebox.showerror(
                "Ngày giờ", thong_bao, parent=self
            )
            return

        self._cap_nhat_ban_phu_hop()
        index = self.combo_ban.current()

        if index < 0 or index >= len(self.ban_phu_hop):
            messagebox.showwarning(
                "Chưa chọn bàn",
                "Không có bàn phù hợp hoặc bạn chưa chọn bàn.",
                parent=self
            )
            return

        ban = self.ban_phu_hop[index]

        # Kiểm tra trùng lịch
        if self.quan_ly.kiem_tra_trung_lich(
            ban.ma_ban, ngay, gio
        ):
            messagebox.showerror(
                "Trùng lịch",
                "Bàn đã có phiếu đặt vào ngày và giờ này.",
                parent=self
            )
            return

        # Tạo mã phiếu tự động
        ds_ma = [
            int(p.ma_phieu[2:])
            for p in self.quan_ly.ds_phieu
            if p.ma_phieu.startswith("PD")
            and p.ma_phieu[2:].isdigit()
        ]

        ma_phieu = f"PD{max(ds_ma or [0]) + 1:02d}"

        try:
            self.quan_ly.dat_ban_moi(
                ma_phieu,
                ten,
                sdt.strip(),
                email.strip(),
                ban.ma_ban,
                ngay,
                gio,
                ds_mon_dat=self.ds_mon_dat
            )

            messagebox.showinfo(
                "Thành công",
                f"Đã tạo phiếu {ma_phieu} cho bàn {ban.ma_ban}.",
                parent=self
            )

            self._nap_phieu()
            self.ds_mon_dat = []
            self._hien_thi_mon_dat()
            self._cap_nhat_ban_phu_hop()

        except (ValueError, TypeError, OSError) as e:
            messagebox.showerror(
                "Không thể đặt bàn",
                str(e),
                parent=self
            )

    # Xóa thông tin trên form
    def _xoa_form(self):
        for ent in self.entries.values():
            ent.delete(0, tk.END)

        self.entries["ngay"].insert(
            0, datetime.now().strftime("%d/%m/%Y")
        )
        self.entries["gio"].insert(0, "18:00")
        self.entries["so_ghe"].insert(0, "2")

        self.ds_mon_dat = []
        self._hien_thi_mon_dat()
        self._cap_nhat_ban_phu_hop()
