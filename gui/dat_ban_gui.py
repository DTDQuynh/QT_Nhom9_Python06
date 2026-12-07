
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
import uuid
import hashlib

from services.validator import (
    kiem_tra_sdt,
    kiem_tra_email,
    kiem_tra_ngay_gio
)
from services.crawl_menu_service import lay_danh_sach_thuc_don


class DatBanGUI(tk.Frame):
    """Giao diện quản lý đặt bàn."""

    def __init__(self, parent, quan_ly, nguoi_dung=None):
        super().__init__(parent, bg="#F8FAFC")

        self.quan_ly = quan_ly
        self.nguoi_dung = nguoi_dung

        self.ds_mon_dat = []
        self.ban_phu_hop = []

        # Lưu mã bàn được chọn từ sơ đồ bàn
        self.ban_duoc_chon_tu_so_do = None

        try:
            if callable(lay_danh_sach_thuc_don):
                self.ds_thuc_don = lay_danh_sach_thuc_don() or []
            else:
                self.ds_thuc_don = []
        except Exception as e:
            print(f"Lỗi nạp thực đơn: {e}")
            self.ds_thuc_don = []

        self._tao_giao_dien()

        self._nap_ban_safe()
        self._nap_mon_dat_safe()
        self._nap_phieu_safe()

    # ==================================================
    # NẠP DỮ LIỆU AN TOÀN
    # ==================================================

    def _nap_ban_safe(self):
        try:
            if hasattr(self, "_nap_ban"):
                self._nap_ban()
        except Exception as e:
            print(f"Lỗi nạp bàn: {e}")

    def _nap_mon_dat_safe(self):
        try:
            if hasattr(self, "_nap_mon_dat"):
                self._nap_mon_dat()
        except Exception as e:
            print(f"Lỗi nạp món đặt: {e}")

    def _nap_phieu_safe(self):
        try:
            if hasattr(self, "_nap_phieu"):
                self._nap_phieu()
        except Exception as e:
            print(f"Lỗi nạp phiếu: {e}")

    # ==================================================
    # GIAO DIỆN
    # ==================================================

    def _tao_giao_dien(self):
        tk.Label(
            self,
            text="QUẢN LÝ ĐẶT BÀN",
            font=("Segoe UI", 17, "bold"),
            bg="#F8FAFC",
            fg="#0F172A"
        ).pack(anchor="w", padx=15, pady=12)

        # FORM ĐẶT BÀN
        form = tk.LabelFrame(
            self,
            text="Thông tin đặt bàn",
            font=("Segoe UI", 10, "bold"),
            bg="white",
            padx=12,
            pady=10
        )
        form.pack(fill=tk.X, padx=15, pady=5)

        self.entries = {}

        fields = [
            ("Họ tên khách hàng", "ten_kh"),
            ("Số điện thoại", "sdt"),
            ("Email", "email"),
            ("Ngày đặt (DD/MM/YYYY)", "ngay"),
            ("Giờ đặt (HH:MM)", "gio"),
            ("Số khách", "so_khach")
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
                bg="white",
                font=("Segoe UI", 9)
            ).pack(anchor="w")

            entry = ttk.Entry(cell)
            entry.pack(fill=tk.X, pady=3)

            self.entries[key] = entry

        self.entries["ngay"].insert(
            0,
            datetime.now().strftime("%d/%m/%Y")
        )
        self.entries["gio"].insert(0, "18:00")
        self.entries["so_khach"].insert(0, "2")

        for col in range(3):
            form.grid_columnconfigure(col, weight=1)

        # CHỌN BÀN
        ban_frame = tk.Frame(form, bg="white")
        ban_frame.grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="ew",
            padx=6,
            pady=6
        )

        tk.Label(
            ban_frame,
            text="Bàn phù hợp:",
            bg="white"
        ).pack(side=tk.LEFT)

        self.combo_ban = ttk.Combobox(
            ban_frame,
            state="readonly",
            width=35
        )
        self.combo_ban.pack(side=tk.LEFT, padx=8)

        ttk.Button(
            ban_frame,
            text="Làm mới bàn",
            command=self._nap_ban
        ).pack(side=tk.LEFT)

        # CHỌN MÓN ĐẶT TRƯỚC
        mon_frame = tk.LabelFrame(
            form,
            text="Món ăn đặt trước",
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
            width=42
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
            text="Xóa món",
            command=self._xoa_mon
        ).pack(side=tk.LEFT, padx=4)

        # BẢNG MÓN
        self.tree_mon = ttk.Treeview(
            form,
            columns=("ten", "sl", "gia", "tt"),
            show="headings",
            height=3
        )

        for col, title, width in [
            ("ten", "Tên món", 250),
            ("sl", "Số lượng", 80),
            ("gia", "Đơn giá", 120),
            ("tt", "Thành tiền", 140)
        ]:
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
            pady=5
        )

        # NÚT TẠO PHIẾU
        action_frame = tk.Frame(form, bg="white")
        action_frame.grid(
            row=5,
            column=0,
            columnspan=3,
            sticky="e",
            padx=6,
            pady=6
        )

        ttk.Button(
            action_frame,
            text="Tạo phiếu đặt bàn",
            command=self._dat_ban
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            action_frame,
            text="Xóa form",
            command=self._xoa_form
        ).pack(side=tk.LEFT, padx=4)

        # TÌM KIẾM PHIẾU
        search_frame = tk.LabelFrame(
            self,
            text="Tìm kiếm và xử lý phiếu",
            bg="white",
            padx=10,
            pady=8
        )
        search_frame.pack(fill=tk.X, padx=15, pady=8)

        tk.Label(
            search_frame,
            text="Mã phiếu hoặc 4 số cuối SĐT:",
            bg="white"
        ).pack(side=tk.LEFT)

        self.search_var = tk.StringVar()

        self.entry_search = ttk.Entry(
            search_frame,
            textvariable=self.search_var,
            width=30
        )
        self.entry_search.pack(side=tk.LEFT, padx=8)

        self.search_var.trace_add(
            "write",
            lambda *_: self._nap_phieu()
        )

        ttk.Button(
            search_frame,
            text="Xóa tìm kiếm",
            command=lambda: self.search_var.set("")
        ).pack(side=tk.LEFT)

        # BẢNG PHIẾU
        table_frame = tk.Frame(self, bg="white")
        table_frame.pack(
            fill=tk.BOTH,
            expand=True,
            padx=15,
            pady=5
        )

        columns = (
            "ma", "khach", "sdt", "ban",
            "ngay", "gio", "coc", "trang_thai"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=5
        )

        headings = {
            "ma": "Mã phiếu",
            "khach": "Khách hàng",
            "sdt": "SĐT",
            "ban": "Bàn",
            "ngay": "Ngày đặt",
            "gio": "Giờ đặt",
            "coc": "Tiền cọc",
            "trang_thai": "Trạng thái"
        }

        widths = {
            "ma": 85,
            "khach": 140,
            "sdt": 110,
            "ban": 75,
            "ngay": 100,
            "gio": 70,
            "coc": 110,
            "trang_thai": 130
        }

        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(
                col,
                width=widths[col],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient=tk.VERTICAL,
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.tree.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # CÁC NÚT XỬ LÝ VÒNG ĐỜI PHIẾU
        buttons = tk.Frame(self, bg="#F8FAFC")
        buttons.pack(fill=tk.X, padx=15, pady=10)

        ttk.Button(
            buttons,
            text="Check-in",
            command=self._check_in
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            buttons,
            text="Xác nhận đã cọc",
            command=self._xac_nhan_coc
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            buttons,
            text="Hiển thị QR cọc",
            command=self._hien_thi_qr_phiếu
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            buttons,
            text="No-show / Hủy",
            command=self._no_show
        ).pack(side=tk.LEFT, padx=4)

        ttk.Button(
            buttons,
            text="Làm mới danh sách",
            command=self._nap_phieu
        ).pack(side=tk.RIGHT, padx=4)

    # ==================================================
    # CHỌN BÀN TỪ SƠ ĐỒ
    # ==================================================

    def chon_ban_dat_truoc(self, ma_ban):
        """Tự chọn bàn khi mở giao diện từ sơ đồ bàn."""

        self.ban_duoc_chon_tu_so_do = ma_ban

        self._nap_ban()

        for index, ban in enumerate(self.ban_phu_hop):
            if str(ban.ma_ban) == str(ma_ban):
                self.combo_ban.current(index)
                return

        messagebox.showwarning(
            "Không thể chọn bàn",
            f"Bàn {ma_ban} hiện không còn trống "
            "hoặc không đủ chỗ.",
            parent=self
        )

    def mo_checkin_theo_ban(self, ma_ban):
        """Tự tìm phiếu đặt bàn theo mã bàn và mở Check-in."""

        self._nap_phieu()

        for phieu in self.quan_ly.ds_phieu:
            if str(phieu.ban.ma_ban) != str(ma_ban):
                continue

            trang_thai = self._lay_trang_thai(phieu)

            if trang_thai in ("Cho coc", "Chờ cọc"):
                ma_phieu = str(phieu.ma_phieu)

                if self.tree.exists(ma_phieu):
                    self.tree.selection_set(ma_phieu)
                    self.tree.focus(ma_phieu)
                    self.tree.see(ma_phieu)

                messagebox.showwarning(
                    "Chưa thanh toán cọc",
                    f"Bàn {ma_ban} đang chờ cọc.\n"
                    "Vui lòng xác nhận cọc trước khi Check-in.",
                    parent=self
                )
                return

            if trang_thai not in ("Da dat", "Đã đặt"):
                continue

            ma_phieu = str(phieu.ma_phieu)

            if self.tree.exists(ma_phieu):
                self.tree.selection_set(ma_phieu)
                self.tree.focus(ma_phieu)
                self.tree.see(ma_phieu)

                self._check_in()
                return

        messagebox.showwarning(
            "Không tìm thấy phiếu",
            f"Không tìm thấy phiếu đặt hợp lệ "
            f"cho bàn {ma_ban}.",
            parent=self
        )

    # ==================================================
    # NẠP BÀN
    # ==================================================

    def _nap_ban(self):
        try:
            so_khach = int(self.entries["so_khach"].get())
            if so_khach <= 0:
                so_khach = 1
        except (ValueError, TypeError):
            so_khach = 1

        self.ban_phu_hop = [
            b for b in self.quan_ly.ds_ban
            if b.trang_thai == "Trong"
            and b.so_ghe >= so_khach
        ]

        self.combo_ban["values"] = [
            f"{b.ma_ban} - {b.so_ghe} ghế - "
            f"{b.don_gia_ban:,.0f}đ"
            for b in self.ban_phu_hop
        ]

        if not self.ban_phu_hop:
            self.combo_ban.set("Không có bàn phù hợp")
            return

        # Ưu tiên bàn được chọn từ sơ đồ
        if self.ban_duoc_chon_tu_so_do:
            for index, ban in enumerate(self.ban_phu_hop):
                if str(ban.ma_ban) == str(
                    self.ban_duoc_chon_tu_so_do
                ):
                    self.combo_ban.current(index)
                    return

        self.combo_ban.current(0)

    # ==================================================
    # NẠP THỰC ĐƠN
    # ==================================================

    def _nap_mon_dat(self):
        self.combo_mon["values"] = [
            f'{m["ma_mon"]} - {m["ten_mon"]} - '
            f'{m["don_gia"]:,.0f}đ'
            for m in self.ds_thuc_don
        ]

        if self.ds_thuc_don:
            self.combo_mon.current(0)

    # ==================================================
    # THÊM / XÓA MÓN
    # ==================================================

    def _them_mon(self):
        index = self.combo_mon.current()

        if index < 0:
            messagebox.showwarning(
                "Thông báo",
                "Vui lòng chọn món ăn.",
                parent=self
            )
            return

        try:
            so_luong = int(self.entry_so_luong.get())

            if so_luong <= 0:
                raise ValueError

        except ValueError:
            messagebox.showerror(
                "Lỗi",
                "Số lượng phải là số nguyên dương.",
                parent=self
            )
            return

        mon = self.ds_thuc_don[index]

        da_co = next(
            (
                item for item in self.ds_mon_dat
                if item["ma_mon"] == mon["ma_mon"]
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

    def _xoa_mon(self):
        selected = self.tree_mon.selection()

        if not selected:
            messagebox.showwarning(
                "Thông báo",
                "Chọn món cần xóa.",
                parent=self
            )
            return

        ten_mon = self.tree_mon.item(
            selected[0],
            "values"
        )[0]

        self.ds_mon_dat = [
            m for m in self.ds_mon_dat
            if m["ten_mon"] != ten_mon
        ]

        self._hien_thi_mon_dat()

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

    # ==================================================
    # TẠO PHIẾU ĐẶT BÀN
    # ==================================================

    def _dat_ban(self):
        ten = self.entries["ten_kh"].get().strip()
        sdt = self.entries["sdt"].get().strip()
        email = self.entries["email"].get().strip()
        ngay = self.entries["ngay"].get().strip()
        gio = self.entries["gio"].get().strip()

        try:
            so_khach = int(self.entries["so_khach"].get())

            if so_khach <= 0:
                raise ValueError

        except ValueError:
            messagebox.showerror(
                "Lỗi",
                "Số khách phải là số nguyên dương.",
                parent=self
            )
            return

        if not ten:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Vui lòng nhập tên khách hàng.",
                parent=self
            )
            return

        hop_le, thong_bao = kiem_tra_sdt(sdt)

        if not hop_le:
            messagebox.showerror(
                "Số điện thoại",
                thong_bao,
                parent=self
            )
            return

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
            return

        hop_le, thong_bao = kiem_tra_ngay_gio(
            f"{ngay} {gio}"
        )

        if not hop_le:
            messagebox.showerror(
                "Ngày giờ",
                thong_bao,
                parent=self
            )
            return

        self._nap_ban()

        # Ưu tiên bàn được chọn từ sơ đồ
        if self.ban_duoc_chon_tu_so_do:
            for i, ban_trong in enumerate(self.ban_phu_hop):
                if str(ban_trong.ma_ban) == str(
                    self.ban_duoc_chon_tu_so_do
                ):
                    self.combo_ban.current(i)
                    break

        index = self.combo_ban.current()

        if index < 0 or index >= len(self.ban_phu_hop):
            messagebox.showwarning(
                "Chưa chọn bàn",
                "Không có bàn phù hợp.",
                parent=self
            )
            return

        ban = self.ban_phu_hop[index]

        if self.quan_ly.kiem_tra_trung_lich(
            ban.ma_ban,
            ngay,
            gio
        ):
            messagebox.showerror(
                "Trùng lịch",
                "Bàn đã có phiếu đặt vào khung giờ này.",
                parent=self
            )
            return

        ds_ma = [
            int(p.ma_phieu[2:])
            for p in self.quan_ly.ds_phieu
            if str(p.ma_phieu).startswith("PD")
            and str(p.ma_phieu)[2:].isdigit()
        ]

        ma_phieu = f"PD{max(ds_ma or [0]) + 1:02d}"

        try:
            phieu = self.quan_ly.dat_ban_moi(
                ma_phieu,
                ten,
                sdt,
                email,
                ban.ma_ban,
                ngay,
                gio,
                so_khach=so_khach,
                ds_mon_dat=self.ds_mon_dat
            )

            if getattr(
                phieu,
                "trang_thai_phieu",
                ""
            ) == "Cho coc":
                phieu.ma_qr_coc = (
                    "QR-" + uuid.uuid4().hex[:10].upper()
                )
                self.quan_ly.luu_tat_ca_du_lieu()

            messagebox.showinfo(
                "Thành công",
                f"Đã tạo phiếu {ma_phieu} "
                f"cho bàn {ban.ma_ban}.",
                parent=self
            )

            self._nap_phieu()

            if getattr(
                phieu,
                "trang_thai_phieu",
                ""
            ) == "Cho coc":
                self._hien_thi_qr(phieu)

            self._xoa_form()

        except (ValueError, TypeError, OSError) as e:
            messagebox.showerror(
                "Không thể đặt bàn",
                str(e),
                parent=self
            )

    # ==================================================
    # LẤY TRẠNG THÁI PHIẾU
    # ==================================================

    def _lay_trang_thai(self, phieu):
        return getattr(
            phieu,
            "trang_thai_phieu",
            getattr(phieu, "trang_thai", "")
        )

    # ==================================================
    # NẠP DANH SÁCH PHIẾU
    # ==================================================

    def _nap_phieu(self):
        if not hasattr(self, "tree"):
            return

        tu_khoa = self.search_var.get().strip().lower()

        for item in self.tree.get_children():
            self.tree.delete(item)

        for p in self.quan_ly.ds_phieu:
            ma = str(p.ma_phieu)
            sdt = str(p.khach_hang.sdt)
            trang_thai = self._lay_trang_thai(p)

            if tu_khoa:
                khop_ma = tu_khoa in ma.lower()

                khop_sdt = (
                    len(tu_khoa) <= 4
                    and sdt.endswith(tu_khoa)
                )

                if not (khop_ma or khop_sdt):
                    continue

            self.tree.insert(
                "",
                tk.END,
                iid=ma,
                values=(
                    ma,
                    p.khach_hang.ten_kh,
                    sdt,
                    p.ban.ma_ban,
                    p.ngay_dat,
                    p.gio_dat,
                    f"{p.tien_coc:,.0f}đ",
                    trang_thai
                )
            )

    # ==================================================
    # LẤY PHIẾU ĐANG CHỌN
    # ==================================================

    def _lay_phieu_dang_chon(self):
        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "Chưa chọn phiếu",
                "Vui lòng chọn một phiếu trong danh sách.",
                parent=self
            )
            return None

        return self.quan_ly.tim_phieu_theo_ma(
            selected[0]
        )

    # ==================================================
    # CHECK-IN
    # ==================================================

    def _check_in(self):
        phieu = self._lay_phieu_dang_chon()

        if not phieu:
            return

        trang_thai = self._lay_trang_thai(phieu)

        if trang_thai in ("Cho coc", "Chờ cọc"):
            messagebox.showwarning(
                "Chưa thanh toán cọc",
                "Phiếu đang chờ cọc. "
                "Hãy xác nhận cọc trước khi Check-in.",
                parent=self
            )
            return

        if phieu.ban.trang_thai not in ("Da dat", "Đã đặt"):
            messagebox.showwarning(
                "Không thể Check-in",
                f"Bàn hiện đang ở trạng thái: "
                f"{phieu.ban.trang_thai}",
                parent=self
            )
            return

        try:
            self.quan_ly.xac_nhan_check_in(
                phieu.ma_phieu
            )

            phieu.trang_thai_phieu = "Dang phuc vu"
            phieu.trang_thai = "Dang phuc vu"

            self.quan_ly.luu_tat_ca_du_lieu()
            self._nap_phieu()

            messagebox.showinfo(
                "Thành công",
                f"Đã Check-in cho phiếu {phieu.ma_phieu}.",
                parent=self
            )

        except (ValueError, TypeError, OSError) as e:
            messagebox.showerror(
                "Lỗi Check-in",
                str(e),
                parent=self
            )

    # ==================================================
    # XÁC NHẬN CỌC
    # ==================================================

    def _xac_nhan_coc(self):
        phieu = self._lay_phieu_dang_chon()

        if not phieu:
            return

        if self._lay_trang_thai(phieu) not in (
            "Cho coc",
            "Chờ cọc"
        ):
            messagebox.showwarning(
                "Không hợp lệ",
                "Phiếu này không ở trạng thái Chờ cọc.",
                parent=self
            )
            return

        so_tien = simpledialog.askfloat(
            "Xác nhận tiền cọc",
            f"Tiền cọc yêu cầu: {phieu.tien_coc:,.0f}đ\n"
            "Nhập số tiền thực nhận:",
            initialvalue=float(phieu.tien_coc),
            minvalue=1,
            parent=self
        )

        if so_tien is None:
            return

        try:
            self.quan_ly.xac_nhan_da_coc(
                phieu.ma_phieu,
                so_tien
            )

            self._nap_phieu()

            messagebox.showinfo(
                "Thành công",
                f"Đã xác nhận nhận cọc {so_tien:,.0f}đ "
                f"cho phiếu {phieu.ma_phieu}.",
                parent=self
            )

        except (ValueError, TypeError, OSError) as e:
            messagebox.showerror(
                "Lỗi xác nhận cọc",
                str(e),
                parent=self
            )

    # ==================================================
    # NO-SHOW / HỦY
    # ==================================================

    def _no_show(self):
        phieu = self._lay_phieu_dang_chon()

        if not phieu:
            return

        if not messagebox.askyesno(
            "Xác nhận No-show / Hủy",
            f"Bạn có chắc muốn đánh dấu phiếu "
            f"{phieu.ma_phieu} là Hủy/No-show không?",
            parent=self
        ):
            return

        try:
            trang_thai_cu = self._lay_trang_thai(phieu)

            if trang_thai_cu != "Huy/No-show":
                if hasattr(phieu, "cap_nhat_trang_thai"):
                    phieu.cap_nhat_trang_thai(
                        "Huy/No-show"
                    )
                else:
                    phieu.trang_thai_phieu = "Huy/No-show"

                phieu.trang_thai = "Huy/No-show"

                # Trả bàn về trạng thái trống
                phieu.ban.trang_thai = "Trong"

                self.quan_ly.luu_tat_ca_du_lieu()

            self._nap_phieu()

            messagebox.showinfo(
                "Thành công",
                f"Đã cập nhật phiếu {phieu.ma_phieu} "
                "thành Hủy/No-show.\n"
                "Thông tin rủi ro của khách đã được cập nhật.",
                parent=self
            )

        except (ValueError, TypeError, OSError) as e:
            messagebox.showerror(
                "Lỗi cập nhật",
                str(e),
                parent=self
            )

    # ==================================================
    # HIỂN THỊ QR CỌC
    # ==================================================

    def _hien_thi_qr_phiếu(self):
        phieu = self._lay_phieu_dang_chon()

        if not phieu:
            return

        self._hien_thi_qr(phieu)

    def _hien_thi_qr(self, phieu):
        ma_qr = getattr(
            phieu,
            "ma_qr_coc",
            None
        )

        if not ma_qr:
            ma_qr = (
                "QR-" + uuid.uuid4().hex[:10].upper()
            )

            phieu.ma_qr_coc = ma_qr
            self.quan_ly.luu_tat_ca_du_lieu()

        popup = tk.Toplevel(self)
        popup.title("Mã QR thanh toán tiền cọc")
        popup.geometry("430x570")
        popup.resizable(False, False)
        popup.transient(self.winfo_toplevel())
        popup.grab_set()

        tk.Label(
            popup,
            text="THÔNG TIN CHUYỂN KHOẢN",
            font=("Segoe UI", 15, "bold"),
            fg="#1E3A8A"
        ).pack(pady=15)

        tk.Label(
            popup,
            text=(
                f"Mã phiếu: {phieu.ma_phieu}\n"
                f"Khách hàng: {phieu.khach_hang.ten_kh}\n"
                f"Bàn: {phieu.ban.ma_ban}\n"
                f"Số tiền cọc: {phieu.tien_coc:,.0f}đ\n"
                f"Ngân hàng: Vietcombank\n"
                f"Nội dung: {ma_qr}"
            ),
            font=("Segoe UI", 10),
            justify=tk.LEFT
        ).pack(pady=8)

        qr_canvas = tk.Canvas(
            popup,
            width=230,
            height=230,
            bg="white",
            highlightthickness=1,
            highlightbackground="#CBD5E1"
        )
        qr_canvas.pack(pady=10)

        # QR mô phỏng
        seed = hashlib.sha256(
            ma_qr.encode()
        ).digest()

        kich_thuoc = 29
        o = 7

        for row in range(kich_thuoc):
            for col in range(kich_thuoc):
                byte = seed[
                    (row * kich_thuoc + col) % len(seed)
                ]

                bit = (
                    byte >> ((row + col) % 8)
                ) & 1

                if bit:
                    qr_canvas.create_rectangle(
                        col * o + 10,
                        row * o + 10,
                        col * o + 10 + o,
                        row * o + 10 + o,
                        fill="#111827",
                        outline="#111827"
                    )

        tk.Label(
            popup,
            text=(
                "QR MÔ PHỎNG - KHÔNG DÙNG ĐỂ "
                "CHUYỂN KHOẢN THẬT"
            ),
            fg="#DC2626",
            font=("Segoe UI", 9, "bold"),
            wraplength=380
        ).pack(pady=5)

        ttk.Button(
            popup,
            text="Đóng",
            command=popup.destroy
        ).pack(pady=12)

    # ==================================================
    # XÓA FORM
    # ==================================================

    def _xoa_form(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)

        self.entries["ngay"].insert(
            0,
            datetime.now().strftime("%d/%m/%Y")
        )

        self.entries["gio"].insert(0, "18:00")
        self.entries["so_khach"].insert(0, "2")

        self.ds_mon_dat = []
        self.ban_duoc_chon_tu_so_do = None

        self._hien_thi_mon_dat()
        self._nap_ban()
