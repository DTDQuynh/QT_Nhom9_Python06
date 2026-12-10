
import tkinter as tk
from tkinter import messagebox, ttk
import config

from gui.canvas_ban import CanvasBan
from gui.dat_ban_gui import DatBanGUI
from gui.khach_hang_gui import KhachHangGUI
from gui.thong_ke_gui import ThongKeGUI


class MainDashboard(tk.Frame):
    def __init__(self, parent, quan_ly_service, nguoi_dung, on_logout):
        super().__init__(parent, bg=config.COLOR_BACKGROUND)

        self.quan_ly = quan_ly_service
        self.nguoi_dung = nguoi_dung
        self.on_logout = on_logout

        self.menu_buttons = {}

        self.pack(fill=tk.BOTH, expand=True)
        self.tao_bo_cuc()
        self._xu_ly_tu_dong_id = self.after(1000, self._chay_xu_ly_tu_dong)

    def tao_bo_cuc(self):
        header = tk.Frame(
            self,
            bg=config.COLOR_PRIMARY,
            height=55
        )
        header.pack(side=tk.TOP, fill=tk.X)
        header.pack_propagate(False)

        tk.Label(
            header,
            text=config.APP_TITLE,
            font=config.FONT_HEADER,
            bg=config.COLOR_PRIMARY,
            fg="white"
        ).pack(side=tk.LEFT, padx=20)

        btn_logout = tk.Button(
            header,
            text="Đăng xuất",
            font=config.FONT_SMALL,
            bg=config.COLOR_DANGER,
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=10,
            command=self.xac_nhan_dang_xuat
        )
        btn_logout.pack(side=tk.RIGHT, padx=(5, 20), pady=12)

        btn_change_pwd = tk.Button(
            header,
            text="Đổi mật khẩu",
            font=config.FONT_SMALL,
            bg=config.COLOR_WARNING,
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=10,
            command=self.mo_cua_so_doi_mat_khau
        )
        btn_change_pwd.pack(side=tk.RIGHT, padx=5, pady=12)

        tk.Label(
            header,
            text=(
                f"Xin chào: {self.nguoi_dung.ten_dang_nhap} "
                f"({self.nguoi_dung.vai_tro})"
            ),
            font=config.FONT_BODY,
            bg=config.COLOR_PRIMARY,
            fg="#CBD5E1"
        ).pack(side=tk.RIGHT, padx=10)

        body = tk.Frame(
            self,
            bg=config.COLOR_BACKGROUND
        )
        body.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        sidebar = tk.Frame(
            body,
            bg=config.COLOR_SIDEBAR,
            width=230
        )
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="DANH MỤC CHỨC NĂNG",
            font=config.FONT_SMALL,
            bg=config.COLOR_SIDEBAR,
            fg="#94A3B8"
        ).pack(pady=(20, 10), padx=15, anchor="w")

        cac_muc_menu = [
            ("Sơ đồ bàn ăn", self.hien_thi_so_do_ban),
            ("Quản lý đặt bàn", self.hien_thi_dat_ban),
            ("Khách hàng & Thực đơn", self.hien_thi_khach_hang),
            ("Thống kê doanh thu", self.hien_thi_thong_ke),
            ("Quản lý tài khoản", self.hien_thi_quan_ly_tai_khoan)
        ]

        self.menu_buttons = {}

        for ten_muc, ham_xu_ly in cac_muc_menu:
            btn = tk.Button(
                sidebar,
                text=f"  {ten_muc}",
                font=config.FONT_BODY_BOLD,
                bg=config.COLOR_SIDEBAR,
                fg="#CBD5E1",
                activebackground="#334155",
                activeforeground="white",
                relief=tk.FLAT,
                anchor="w",
                cursor="hand2",
                command=ham_xu_ly
            )
            btn.pack(
                fill=tk.X,
                padx=10,
                pady=4,
                ipady=8
            )
            self.menu_buttons[ten_muc] = btn

        self.content_area = tk.Frame(
            body,
            bg=config.COLOR_BACKGROUND,
            padx=20,
            pady=20
        )
        self.content_area.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True
        )

        self.hien_thi_so_do_ban()

    def cap_nhat_menu_active(self, ten_muc_chon):
        mau_active = "#334155"

        for ten_muc, btn in self.menu_buttons.items():
            if ten_muc == ten_muc_chon:
                btn.config(bg=mau_active, fg="white")
            else:
                btn.config(
                    bg=config.COLOR_SIDEBAR,
                    fg="#CBD5E1"
                )

    def xoa_noi_dung_cu(self):
        for widget in self.content_area.winfo_children():
            widget.destroy()

    # ==================================================
    # SƠ ĐỒ BÀN
    # ==================================================

    def hien_thi_so_do_ban(self):
        self.cap_nhat_menu_active("Sơ đồ bàn ăn")
        self.xoa_noi_dung_cu()

        self.man_hinh_so_do = CanvasBan(
            self.content_area,
            quan_ly=self.quan_ly,
            nguoi_dung=self.nguoi_dung,
            on_dat_ban=self.mo_dat_ban_tu_so_do,
            on_checkin=self.mo_checkin_tu_so_do,
            on_thanh_toan=self.mo_thanh_toan_tu_so_do,
            on_xem_phieu_ban=self.mo_danh_sach_phieu_theo_ban
        )

        self.man_hinh_so_do.pack(
            fill=tk.BOTH,
            expand=True
        )

    def mo_thanh_toan_tu_so_do(self, ban):
        self.hien_thi_dat_ban()

        if not hasattr(self, "man_hinh_dat_ban"):
            return

        self.man_hinh_dat_ban.mo_thanh_toan_theo_ban(
            ban.ma_ban
        )

    def _chay_xu_ly_tu_dong(self):
        """Tự hủy phiếu quá hạn cọc / no-show ở mọi màn hình, không chỉ màn đặt bàn."""
        try:
            if not self.winfo_exists():
                return
            if self.quan_ly.xu_ly_tu_dong_het_han():
                so_do = getattr(self, "man_hinh_so_do", None)
                if so_do is not None and so_do.winfo_exists():
                    so_do.hien_thi_ban()
        except Exception:
            pass
        self._xu_ly_tu_dong_id = self.after(30000, self._chay_xu_ly_tu_dong)

    def mo_dat_ban_tu_so_do(self, ban):
        self.hien_thi_dat_ban()

        if not hasattr(self, "man_hinh_dat_ban"):
            return

        self.man_hinh_dat_ban.chon_ban_dat_truoc(
            ban.ma_ban
        )

    def mo_checkin_tu_so_do(self, ban):
        self.hien_thi_dat_ban()

        if not hasattr(self, "man_hinh_dat_ban"):
            return

        self.man_hinh_dat_ban.mo_checkin_theo_ban(
            ban.ma_ban
        )

    # ==================================================
    # QUẢN LÝ ĐẶT BÀN
    # ==================================================

    def hien_thi_dat_ban(self):
        current_user = getattr(
            self,
            "nguoi_dung",
            None
        )

        if (
            current_user
            and hasattr(current_user, "co_quyen_thao_tac")
        ):
            if not current_user.co_quyen_thao_tac("xem_ds_phieu"):
                messagebox.showwarning(
                    "Phân quyền",
                    "Tài khoản của bạn không có quyền truy cập "
                    "Quản lý đặt bàn!"
                )
                return

        self.cap_nhat_menu_active("Quản lý đặt bàn")
        self.xoa_noi_dung_cu()

        try:
            self.man_hinh_dat_ban = DatBanGUI(
                self.content_area,
                quan_ly=self.quan_ly,
                nguoi_dung=current_user
            )

            self.man_hinh_dat_ban.pack(
                fill=tk.BOTH,
                expand=True
            )

        except Exception as e:
            import traceback
            traceback.print_exc()

            messagebox.showerror(
                "Lỗi hiển thị",
                f"Không thể tải màn hình Quản lý đặt bàn!\n"
                f"Chi tiết lỗi: {e}"
            )

    # ==================================================
    # KHÁCH HÀNG
    # ==================================================

    def hien_thi_khach_hang(self):
        self.cap_nhat_menu_active("Khách hàng & Thực đơn")
        self.xoa_noi_dung_cu()

        self.man_hinh_khach_hang = KhachHangGUI(
            self.content_area,
            quan_ly=self.quan_ly
        )

        self.man_hinh_khach_hang.pack(
            fill=tk.BOTH,
            expand=True
        )

    # ==================================================
    # THỐNG KÊ
    # ==================================================

    def hien_thi_thong_ke(self):
        if getattr(self.nguoi_dung, "vai_tro", "") != "QuanLy":
            messagebox.showwarning(
                "Phân quyền",
                "Chỉ tài khoản Quản lý hoặc Admin mới được xem thống kê!"
            )
            return

        self.cap_nhat_menu_active("Thống kê doanh thu")
        self.xoa_noi_dung_cu()

        self.man_hinh_thong_ke = ThongKeGUI(
            self.content_area,
            quan_ly=self.quan_ly
        )

        self.man_hinh_thong_ke.pack(
            fill=tk.BOTH,
            expand=True
        )

    # ==================================================
    # QUẢN LÝ TÀI KHOẢN
    # ==================================================

    def hien_thi_quan_ly_tai_khoan(self):
        if getattr(self.nguoi_dung, "vai_tro", "") != "QuanLy":
            messagebox.showwarning(
                "Phân quyền",
                "Chỉ tài khoản Quản lý mới có quyền truy cập chức năng này!"
            )
            return

        self.cap_nhat_menu_active("Quản lý tài khoản")
        self.xoa_noi_dung_cu()

        tai_khoan_dang_chon = {"ten_dang_nhap": None}

        card = tk.Frame(
            self.content_area,
            bg=config.COLOR_CARD,
            highlightbackground=config.COLOR_BORDER,
            highlightthickness=1,
            padx=25,
            pady=20
        )
        card.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            card,
            text="QUẢN LÝ & TẠO TÀI KHOẢN NHÂN VIÊN",
            font=config.FONT_TITLE,
            bg=config.COLOR_CARD,
            fg=config.COLOR_PRIMARY
        ).pack(anchor="w", pady=(0, 15))

        form_frame = tk.LabelFrame(
            card,
            text="Thông tin tài khoản (Chọn dòng bên dưới để Sửa / Xóa)",
            font=config.FONT_BODY_BOLD,
            bg=config.COLOR_CARD,
            fg=config.COLOR_TEXT_MAIN,
            padx=15,
            pady=15
        )
        form_frame.pack(fill=tk.X, pady=(0, 15))

        tk.Label(
            form_frame,
            text="Tên đăng nhập:",
            font=config.FONT_BODY,
            bg=config.COLOR_CARD
        ).grid(row=0, column=0, sticky="w", padx=5, pady=5)

        entry_new_user = tk.Entry(
            form_frame,
            font=config.FONT_BODY,
            width=20
        )
        entry_new_user.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(
            form_frame,
            text="Mật khẩu (>= 6 ký tự):",
            font=config.FONT_BODY,
            bg=config.COLOR_CARD
        ).grid(row=0, column=2, sticky="w", padx=(15, 5), pady=5)

        entry_new_pass = tk.Entry(
            form_frame,
            font=config.FONT_BODY,
            width=20
        )
        entry_new_pass.grid(row=0, column=3, padx=5, pady=5)

        tk.Label(
            form_frame,
            text="Vai trò:",
            font=config.FONT_BODY,
            bg=config.COLOR_CARD
        ).grid(row=0, column=4, sticky="w", padx=(15, 5), pady=5)

        danh_sach_vai_tro = [
            "LeTan",
            "ThuNgan",
            "PhucVu",
            "QuanLy"
        ]

        combo_role = ttk.Combobox(
            form_frame,
            values=danh_sach_vai_tro,
            state="readonly",
            font=config.FONT_BODY,
            width=15
        )
        combo_role.set("LeTan")
        combo_role.grid(row=0, column=5, padx=5, pady=5)

        lbl_ghi_chu = tk.Label(
            form_frame,
            text="* Khi chỉnh sửa: để trống ô Mật khẩu nếu muốn giữ nguyên mật khẩu cũ.",
            font=config.FONT_SMALL,
            bg=config.COLOR_CARD,
            fg="#64748B"
        )
        lbl_ghi_chu.grid(row=1, column=0, columnspan=6, sticky="w", padx=5, pady=(2, 8))

        btn_bar = tk.Frame(form_frame, bg=config.COLOR_CARD)
        btn_bar.grid(row=2, column=0, columnspan=6, sticky="w", padx=5, pady=(5, 0))

        # Khu vực bảng danh sách tài khoản (thêm cột Mật khẩu)
        table_frame = tk.Frame(card, bg=config.COLOR_CARD)
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("user", "mat_khau", "vai_tro")

        tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=10
        )

        tree.heading("user", text="Tên đăng nhập")
        tree.heading("mat_khau", text="Mật khẩu")
        tree.heading("vai_tro", text="Vai trò phân quyền")

        tree.column("user", width=220, anchor="w")
        tree.column("mat_khau", width=260, anchor="w")
        tree.column("vai_tro", width=180, anchor="center")

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        def dinh_dang_hien_thi_mat_khau(mk_raw):
            if str(mk_raw).startswith("sha256$"):
                return "•••••••• (Đã mã hóa SHA-256)"
            return mk_raw

        def lam_moi_form():
            tai_khoan_dang_chon["ten_dang_nhap"] = None
            entry_new_user.delete(0, tk.END)
            entry_new_pass.delete(0, tk.END)
            combo_role.set("LeTan")
            for item in tree.selection():
                tree.selection_remove(item)

        def nap_danh_sach_user():
            for item in tree.get_children():
                tree.delete(item)

            for u in self.quan_ly.ds_users:
                tree.insert(
                    "",
                    tk.END,
                    values=(
                        u.ten_dang_nhap,
                        dinh_dang_hien_thi_mat_khau(u.mat_khau),
                        u.vai_tro
                    )
                )

        def khi_chon_dong(event):
            selected = tree.selection()
            if not selected:
                return
            values = tree.item(selected[0], "values")
            if not values:
                return

            ten_dn, mk_hien_thi, vai_tro = values
            tai_khoan_dang_chon["ten_dang_nhap"] = ten_dn

            entry_new_user.delete(0, tk.END)
            entry_new_user.insert(0, ten_dn)

            entry_new_pass.delete(0, tk.END)
            # Chỉ điền sẵn mật khẩu vào ô nhập nếu tài khoản đó chưa mã hóa
            user_obj = next((u for u in self.quan_ly.ds_users if u.ten_dang_nhap == ten_dn), None)
            if user_obj and not str(user_obj.mat_khau).startswith("sha256$"):
                entry_new_pass.insert(0, user_obj.mat_khau)

            combo_role.set(vai_tro)

        tree.bind("<<TreeviewSelect>>", khi_chon_dong)

        def xu_ly_tao_tai_khoan():
            try:
                user = entry_new_user.get()
                pwd = entry_new_pass.get()
                role = combo_role.get()

                self.quan_ly.tao_tai_khoan(user, pwd, role)

                messagebox.showinfo(
                    "Thành công",
                    f"Đã tạo tài khoản '{user.strip()}' thành công!"
                )
                lam_moi_form()
                nap_danh_sach_user()

            except ValueError as e:
                messagebox.showerror("Lỗi dữ liệu", str(e))
            except Exception as e:
                messagebox.showerror("Lỗi hệ thống", f"Không thể tạo tài khoản: {e}")

        def xu_ly_sua_tai_khoan():
            ten_cu = tai_khoan_dang_chon["ten_dang_nhap"]
            if not ten_cu:
                messagebox.showwarning(
                    "Chưa chọn tài khoản",
                    "Vui lòng chọn một tài khoản trong bảng bên dưới để chỉnh sửa!"
                )
                return

            try:
                ten_moi = entry_new_user.get()
                mk_moi = entry_new_pass.get()
                vai_tro_moi = combo_role.get()

                self.quan_ly.cap_nhat_tai_khoan(
                    ten_dang_nhap_cu=ten_cu,
                    ten_dang_nhap_moi=ten_moi,
                    mat_khau_moi=mk_moi,
                    vai_tro_moi=vai_tro_moi
                )

                # Nếu đang sửa chính tài khoản đang đăng nhập thì cập nhật lại session hiện tại
                if self.nguoi_dung.ten_dang_nhap == ten_cu:
                    self.nguoi_dung.ten_dang_nhap = ten_moi.strip()
                    self.nguoi_dung.vai_tro = vai_tro_moi

                messagebox.showinfo(
                    "Thành công",
                    f"Đã cập nhật tài khoản '{ten_moi.strip()}' thành công!"
                )
                lam_moi_form()
                nap_danh_sach_user()

            except ValueError as e:
                messagebox.showerror("Lỗi dữ liệu", str(e))
            except Exception as e:
                messagebox.showerror("Lỗi hệ thống", f"Không thể cập nhật tài khoản: {e}")

        def xu_ly_xoa_tai_khoan():
            ten_xoa = tai_khoan_dang_chon["ten_dang_nhap"]
            if not ten_xoa:
                messagebox.showwarning(
                    "Chưa chọn tài khoản",
                    "Vui lòng chọn một tài khoản trong bảng bên dưới để xóa!"
                )
                return

            if not messagebox.askyesno(
                "Xác nhận xóa",
                f"Bạn có chắc chắn muốn xóa vĩnh viễn tài khoản '{ten_xoa}' không?"
            ):
                return

            try:
                self.quan_ly.xoa_tai_khoan(
                    ten_dang_nhap=ten_xoa,
                    ten_dang_nhap_hien_tai=self.nguoi_dung.ten_dang_nhap
                )

                messagebox.showinfo(
                    "Thành công",
                    f"Đã xóa tài khoản '{ten_xoa}'!"
                )
                lam_moi_form()
                nap_danh_sach_user()

            except ValueError as e:
                messagebox.showerror("Không thể xóa", str(e))
            except Exception as e:
                messagebox.showerror("Lỗi hệ thống", f"Không thể xóa tài khoản: {e}")

        tk.Button(
            btn_bar,
            text="Tạo tài khoản",
            font=config.FONT_BUTTON,
            bg=config.COLOR_ACCENT,
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=14,
            command=xu_ly_tao_tai_khoan
        ).pack(side=tk.LEFT, padx=(0, 8), ipady=4)

        tk.Button(
            btn_bar,
            text="Lưu chỉnh sửa",
            font=config.FONT_BUTTON,
            bg=config.COLOR_WARNING,
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=14,
            command=xu_ly_sua_tai_khoan
        ).pack(side=tk.LEFT, padx=(0, 8), ipady=4)

        tk.Button(
            btn_bar,
            text="Xóa tài khoản",
            font=config.FONT_BUTTON,
            bg=config.COLOR_DANGER,
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=14,
            command=xu_ly_xoa_tai_khoan
        ).pack(side=tk.LEFT, padx=(0, 8), ipady=4)

        tk.Button(
            btn_bar,
            text="Làm mới",
            font=config.FONT_BUTTON,
            bg="#64748B",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            padx=14,
            command=lam_moi_form
        ).pack(side=tk.LEFT, ipady=4)

        nap_danh_sach_user()

    # ==================================================
    # ĐỔI MẬT KHẨU
    # ==================================================

    def mo_cua_so_doi_mat_khau(self):
        popup = tk.Toplevel(self)
        popup.title("Đổi mật khẩu tài khoản")
        popup.geometry("380x290")
        popup.resizable(False, False)
        popup.configure(bg=config.COLOR_CARD)
        popup.grab_set()

        frame = tk.Frame(
            popup,
            bg=config.COLOR_CARD,
            padx=25,
            pady=20
        )
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            frame,
            text="ĐỔI MẬT KHẨU",
            font=config.FONT_HEADER,
            bg=config.COLOR_CARD,
            fg=config.COLOR_PRIMARY
        ).pack(pady=(0, 15))

        tk.Label(
            frame,
            text="Mật khẩu hiện tại:",
            font=config.FONT_BODY_BOLD,
            bg=config.COLOR_CARD,
            anchor="w"
        ).pack(fill=tk.X)

        entry_old = tk.Entry(
            frame,
            font=config.FONT_BODY,
            show="*"
        )
        entry_old.pack(fill=tk.X, pady=(3, 10), ipady=3)

        tk.Label(
            frame,
            text="Mật khẩu mới (ít nhất 6 ký tự):",
            font=config.FONT_BODY_BOLD,
            bg=config.COLOR_CARD,
            anchor="w"
        ).pack(fill=tk.X)

        entry_new = tk.Entry(
            frame,
            font=config.FONT_BODY,
            show="*"
        )
        entry_new.pack(fill=tk.X, pady=(3, 10), ipady=3)

        tk.Label(
            frame,
            text="Nhập lại mật khẩu mới:",
            font=config.FONT_BODY_BOLD,
            bg=config.COLOR_CARD,
            anchor="w"
        ).pack(fill=tk.X)

        entry_confirm = tk.Entry(
            frame,
            font=config.FONT_BODY,
            show="*"
        )
        entry_confirm.pack(fill=tk.X, pady=(3, 15), ipady=3)

        def xac_nhan_doi():
            mk_cu = entry_old.get().strip()
            mk_moi = entry_new.get().strip()
            mk_xac_nhan = entry_confirm.get().strip()

            if not mk_cu or not mk_moi or not mk_xac_nhan:
                messagebox.showwarning(
                    "Thiếu thông tin",
                    "Vui lòng nhập đầy đủ các trường!",
                    parent=popup
                )
                return

            if mk_moi != mk_xac_nhan:
                messagebox.showerror(
                    "Lỗi xác nhận",
                    "Mật khẩu mới nhập lại không khớp!",
                    parent=popup
                )
                return

            try:
                self.quan_ly.doi_mat_khau(
                    self.nguoi_dung.ten_dang_nhap,
                    mk_cu,
                    mk_moi
                )

                messagebox.showinfo(
                    "Thành công",
                    "Đổi mật khẩu thành công!",
                    parent=popup
                )

                popup.destroy()

            except ValueError as e:
                messagebox.showerror(
                    "Lỗi",
                    str(e),
                    parent=popup
                )

            except Exception as e:
                messagebox.showerror(
                    "Lỗi hệ thống",
                    f"Không thể đổi mật khẩu: {e}",
                    parent=popup
                )

        tk.Button(
            frame,
            text="XÁC NHẬN ĐỔI MẬT KHẨU",
            font=config.FONT_BUTTON,
            bg=config.COLOR_SUCCESS,
            fg="white",
            relief=tk.FLAT,
            cursor="hand2",
            command=xac_nhan_doi
        ).pack(fill=tk.X, ipady=6)

    # ==================================================
    # ĐĂNG XUẤT
    # ==================================================

    def xac_nhan_dang_xuat(self):
        if messagebox.askyesno(
            "Xác nhận",
            "Bạn có chắc chắn muốn đăng xuất khỏi hệ thống?"
        ):
            self.on_logout()
    
    def mo_danh_sach_phieu_theo_ban(self, ban):
        self.hien_thi_dat_ban()

        if not hasattr(self, "man_hinh_dat_ban"):
            return

        self.man_hinh_dat_ban.mo_danh_sach_phieu_theo_ban(
            ban.ma_ban
        )
