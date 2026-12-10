<<<<<<< HEAD
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta
import uuid
import hashlib

from services.validator import (
    kiem_tra_sdt,
    kiem_tra_email,
    kiem_tra_ngay_gio
)
from services.crawl_menu_service import lay_danh_sach_thuc_don


from services.quan_ly import TRE_CANH_BAO_PHUT, TRE_NO_SHOW_PHUT


class DatBanGUI(tk.Frame):
    """Giao diện quản lý đặt bàn hoàn chỉnh theo đặc tả."""

    TABS = [
        ("cho_coc", "Chờ cọc"),
        ("da_dat", "Đã đặt"),
        ("dang_phuc_vu", "Đang phục vụ"),
        ("hoan_thanh", "Hoàn thành"),
        ("huy_noshow", "Đã hủy / No-show"),
    ]

    def __init__(self, parent, quan_ly, nguoi_dung=None):
        super().__init__(parent, bg="#F8FAFC")

        self.quan_ly = quan_ly
        self.nguoi_dung = nguoi_dung

        self.ban_duoc_chon_tu_so_do = None
        self.filter_mode = "all"
        self.from_date_str = ""
        self.to_date_str = ""
        self.current_tab_key = "cho_coc"
        self.highlighted_ma_phieu = None
        self._highlight_after_id = None
        self._tick_after_id = None
        self._phieu_theo_iid = {}

        try:
            self.ds_thuc_don = (
                lay_danh_sach_thuc_don() or []
                if callable(lay_danh_sach_thuc_don)
                else []
            )
        except Exception as e:
            print(f"Lỗi nạp thực đơn: {e}")
            self.ds_thuc_don = []

        self._tao_giao_dien()
        self._lam_moi_tat_ca()
        self._bat_dau_vong_lap_thoi_gian()

    def destroy(self):
        if self._tick_after_id:
            try:
                self.after_cancel(self._tick_after_id)
            except Exception:
                pass
        if self._highlight_after_id:
            try:
                self.after_cancel(self._highlight_after_id)
            except Exception:
                pass
        super().destroy()

    # ==================================================
    # CHUẨN HÓA TRẠNG THÁI & LỌC DỮ LIỆU
    # ==================================================

    def _lay_trang_thai_raw(self, phieu):
        return str(
            getattr(phieu, "trang_thai_phieu", getattr(phieu, "trang_thai", "")) or ""
        ).strip()

    def _phan_loai_tab(self, phieu):
        tt = self._lay_trang_thai_raw(phieu).lower()
        da_tt = bool(getattr(phieu, "da_thanh_toan", False))

        if da_tt or tt in ("da thanh toan", "hoan tat", "hoàn thành"):
            return "hoan_thanh"
        if tt in (
            "da huy", "đã hủy", "bung keo", "no-show",
            "no show", "huy/no-show", "đã hủy / no-show"
        ):
            return "huy_noshow"
        if tt in ("dang phuc vu", "đang phục vụ"):
            return "dang_phuc_vu"
        if tt in ("cho coc", "chờ cọc"):
            return "cho_coc"
        return "da_dat"

    def _ten_hien_thi_trang_thai(self, phieu):
        key = self._phan_loai_tab(phieu)
        mapping = {
            "cho_coc": "Chờ cọc",
            "da_dat": "Đã đặt",
            "dang_phuc_vu": "Đang phục vụ",
            "hoan_thanh": "Hoàn thành",
            "huy_noshow": "Đã hủy / No-show",
        }
        return mapping.get(key, self._lay_trang_thai_raw(phieu))

    def _parse_ngay_ddmmyyyy(self, s):
        try:
            return datetime.strptime(str(s).strip(), "%d/%m/%Y").date()
        except Exception:
            return None

    def _phieu_khop_bo_loc_ngay(self, phieu):
        if self.filter_mode == "all":
            return True

        ngay_p = self._parse_ngay_ddmmyyyy(getattr(phieu, "ngay_dat", ""))
        if not ngay_p:
            return False

        today = datetime.now().date()
        if self.filter_mode == "today":
            return ngay_p == today
        if self.filter_mode == "tomorrow":
            return ngay_p == (today + timedelta(days=1))
        if self.filter_mode == "range":
            d_from = self._parse_ngay_ddmmyyyy(self.from_date_str)
            d_to = self._parse_ngay_ddmmyyyy(self.to_date_str)
            if d_from and ngay_p < d_from:
                return False
            if d_to and ngay_p > d_to:
                return False
            return True
        return True

    def _tong_tien_mon_phieu(self, phieu):
        ds = getattr(phieu, "ds_mon_dat", []) or []
        tong = 0.0
        for m in ds:
            if isinstance(m, dict):
                sl = float(m.get("so_luong", 1) or 1)
                gia = float(m.get("don_gia", m.get("gia", 0)) or 0)
                tt = m.get("thanh_tien")
                tong += float(tt) if tt is not None else (sl * gia)
        return tong

    # ==================================================
    # 1. HEADER & FILTER BAR
    # ==================================================

    def _tao_giao_dien(self):
        header_bar = tk.Frame(self, bg="#FFFFFF", bd=1, relief="solid", padx=14, pady=10)
        header_bar.pack(fill=tk.X, padx=12, pady=(10, 6))

        hang1 = tk.Frame(header_bar, bg="#FFFFFF")
        hang1.pack(fill=tk.X)
        hang2 = tk.Frame(header_bar, bg="#FFFFFF")
        hang2.pack(fill=tk.X, pady=(8, 0))

        tk.Label(
            hang1,
            text="QUẢN LÝ ĐẶT BÀN",
            font=("Segoe UI", 16, "bold"),
            bg="#FFFFFF",
            fg="#0F172A"
        ).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Button(
            hang1,
            text="🔍 Tìm kiếm nhanh",
            command=self._mo_popup_tim_kiem_nhanh
        ).pack(side=tk.LEFT, padx=4)

        filter_box = tk.Frame(hang2, bg="#F1F5F9", padx=8, pady=4)
        filter_box.pack(side=tk.LEFT, padx=(0, 8))

        tk.Label(
            filter_box, text="Ngày:", bg="#F1F5F9", font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            filter_box, text="Tất cả", command=lambda: self._dat_bo_loc_ngay("all")
        ).pack(side=tk.LEFT, padx=2)
        ttk.Button(
            filter_box, text="Hôm nay", command=lambda: self._dat_bo_loc_ngay("today")
        ).pack(side=tk.LEFT, padx=2)
        ttk.Button(
            filter_box, text="Ngày mai", command=lambda: self._dat_bo_loc_ngay("tomorrow")
        ).pack(side=tk.LEFT, padx=2)

        tk.Label(filter_box, text="Từ:", bg="#F1F5F9", font=("Segoe UI", 9)).pack(
            side=tk.LEFT, padx=(6, 2)
        )
        self.entry_tu_ngay = ttk.Entry(filter_box, width=10)
        self.entry_tu_ngay.pack(side=tk.LEFT)

        tk.Label(filter_box, text="Đến:", bg="#F1F5F9", font=("Segoe UI", 9)).pack(
            side=tk.LEFT, padx=(4, 2)
        )
        self.entry_den_ngay = ttk.Entry(filter_box, width=10)
        self.entry_den_ngay.pack(side=tk.LEFT)

        ttk.Button(
            filter_box, text="Lọc", command=self._ap_dung_khoang_ngay
        ).pack(side=tk.LEFT, padx=4)

        self.lbl_bo_loc_hien_tai = tk.Label(
            hang2,
            text="[Đang xem: Tất cả ngày]",
            bg="#FFFFFF",
            fg="#475569",
            font=("Segoe UI", 9, "italic")
        )
        self.lbl_bo_loc_hien_tai.pack(side=tk.LEFT, padx=4)

        tk.Button(
            hang1,
            text="+ Tạo phiếu đặt mới",
            font=("Segoe UI", 10, "bold"),
            bg="#2563EB",
            fg="white",
            relief=tk.FLAT,
            padx=12,
            pady=5,
            cursor="hand2",
            command=self._mo_popup_tao_phieu_buoc_1
        ).pack(side=tk.RIGHT)

        # Khu vực cảnh báo & đếm ngược
        alert_container = tk.Frame(self, bg="#F8FAFC")
        alert_container.pack(fill=tk.X, padx=12, pady=4)

        left_alert = tk.LabelFrame(
            alert_container,
            text="⏳ Đếm ngược giữ chỗ Chờ cọc (20 phút)",
            font=("Segoe UI", 9, "bold"),
            bg="#FFFBEB",
            fg="#92400E",
            padx=8,
            pady=6
        )
        left_alert.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

        self.countdown_frame = tk.Frame(left_alert, bg="#FFFBEB")
        self.countdown_frame.pack(fill=tk.BOTH, expand=True)

        right_alert = tk.LabelFrame(
            alert_container,
            text="⚠️ Cảnh báo khách trễ hẹn (15–30 phút)",
            font=("Segoe UI", 9, "bold"),
            bg="#FEF2F2",
            fg="#991B1B",
            padx=8,
            pady=6
        )
        right_alert.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))

        self.late_frame = tk.Frame(right_alert, bg="#FEF2F2")
        self.late_frame.pack(fill=tk.BOTH, expand=True)

        # Bảng danh sách phiếu đặt chia 5 tab
        center_box = tk.Frame(self, bg="#FFFFFF", bd=1, relief="solid", padx=8, pady=8)
        center_box.pack(fill=tk.BOTH, expand=True, padx=12, pady=(4, 10))

        self.tab_buttons = {}
        tab_bar = tk.Frame(center_box, bg="#F1F5F9", padx=4, pady=4)
        tab_bar.pack(fill=tk.X, pady=(0, 6))

        for key, label in self.TABS:
            btn = tk.Button(
                tab_bar,
                text=label,
                font=("Segoe UI", 9, "bold"),
                relief=tk.FLAT,
                padx=10,
                pady=5,
                cursor="hand2",
                command=lambda k=key: self._chon_tab(k)
            )
            btn.pack(side=tk.LEFT, padx=3)
            self.tab_buttons[key] = (btn, label)

        ttk.Button(
            tab_bar,
            text="↻ Làm mới",
            command=self._lam_moi_tat_ca
        ).pack(side=tk.RIGHT, padx=4)

        cols = (
            "ma_phieu", "khach_hang", "ban_an",
            "mon_dat", "thoi_gian", "so_khach", "tien_coc"
        )
        self.tree = ttk.Treeview(center_box, columns=cols, show="headings", height=11)

        headers = {
            "ma_phieu": "Mã phiếu",
            "khach_hang": "Khách hàng",
            "ban_an": "Bàn ăn",
            "mon_dat": "Món đã đặt",
            "thoi_gian": "Thời gian hẹn",
            "so_khach": "Số khách",
            "tien_coc": "Tiền cọc",
        }
        widths = {
            "ma_phieu": 95,
            "khach_hang": 210,
            "ban_an": 125,
            "mon_dat": 175,
            "thoi_gian": 140,
            "so_khach": 85,
            "tien_coc": 120,
        }

        for c in cols:
            self.tree.heading(c, text=headers[c])
            self.tree.column(c, width=widths[c], anchor="center")

        self.tree.tag_configure("highlight", background="#FEF08A", foreground="#0F172A")
        self.tree.bind("<ButtonRelease-1>", self._xu_ly_click_bang)

        sb = ttk.Scrollbar(center_box, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.action_bar = tk.Frame(self, bg="#E2E8F0", padx=12, pady=8)
        self.action_bar.pack(fill=tk.X, padx=12, pady=(0, 10))
        self._render_action_bar()

    def _dat_bo_loc_ngay(self, mode):
        self.filter_mode = mode
        labels = {
            "all": "[Đang xem: Tất cả ngày]",
            "today": f"[Đang xem: Hôm nay ({datetime.now().strftime('%d/%m/%Y')})]",
            "tomorrow": f"[Đang xem: Ngày mai ({(datetime.now() + timedelta(days=1)).strftime('%d/%m/%Y')})]",
        }
        self.lbl_bo_loc_hien_tai.config(
            text=labels.get(mode, "[Đang xem: Tất cả ngày]")
        )
        self._nap_bang_phieu()

    def _ap_dung_khoang_ngay(self):
        tu_s = self.entry_tu_ngay.get().strip()
        den_s = self.entry_den_ngay.get().strip()
        d1 = self._parse_ngay_ddmmyyyy(tu_s) if tu_s else None
        d2 = self._parse_ngay_ddmmyyyy(den_s) if den_s else None

        if tu_s and not d1:
            messagebox.showwarning(
                "Ngày không hợp lệ",
                "Vui lòng nhập 'Từ ngày' đúng định dạng DD/MM/YYYY.",
                parent=self
            )
            return
        if den_s and not d2:
            messagebox.showwarning(
                "Ngày không hợp lệ",
                "Vui lòng nhập 'Đến ngày' đúng định dạng DD/MM/YYYY.",
                parent=self
            )
            return
        if d1 and d2 and d1 > d2:
            messagebox.showwarning(
                "Khoảng ngày sai",
                "'Từ ngày' không được lớn hơn 'Đến ngày'.",
                parent=self
            )
            return

        self.filter_mode = "range"
        self.from_date_str = tu_s
        self.to_date_str = den_s
        self.lbl_bo_loc_hien_tai.config(
            text=f"[Đang xem: {tu_s or '...'} – {den_s or '...'}]"
        )
        self._nap_bang_phieu()

    def _mo_popup_tim_kiem_nhanh(self):
        win = tk.Toplevel(self)
        win.title("Tìm kiếm nhanh phiếu đặt")
        win.geometry("760x440")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        top = tk.Frame(win, padx=12, pady=10, bg="#F8FAFC")
        top.pack(fill=tk.X)

        tk.Label(
            top,
            text="Từ khóa (Mã phiếu / SĐT / 4 số cuối / Tên KH):",
            bg="#F8FAFC",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT)
        var_kw = tk.StringVar()
        ent = ttk.Entry(top, textvariable=var_kw, width=34)
        ent.pack(side=tk.LEFT, padx=8)
        ent.focus_set()

        cols = ("ma", "ngay_gio", "ho_ten", "sdt", "trang_thai")
        tv = ttk.Treeview(win, columns=cols, show="headings", height=14)
        for c, title, w in [
            ("ma", "Mã phiếu", 100),
            ("ngay_gio", "Ngày giờ đặt", 150),
            ("ho_ten", "Họ tên", 190),
            ("sdt", "SĐT khách", 130),
            ("trang_thai", "Trạng thái", 150),
        ]:
            tv.heading(c, text=title)
            tv.column(c, width=w, anchor="center")
        tv.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)

        def cap_nhat_ket_qua(*_):
            kw = var_kw.get().strip().lower()
            for item in tv.get_children():
                tv.delete(item)
            for p in getattr(self.quan_ly, "ds_phieu", []):
                ma = str(getattr(p, "ma_phieu", ""))
                ten = str(getattr(p.khach_hang, "ten_kh", ""))
                sdt = str(getattr(p.khach_hang, "sdt", ""))
                tt_hien_thi = self._ten_hien_thi_trang_thai(p)
                ngay_gio = f"{getattr(p, 'ngay_dat', '')} {getattr(p, 'gio_dat', '')}".strip()

                khop = True
                if kw:
                    khop = (
                        kw in ma.lower()
                        or kw in ten.lower()
                        or kw in sdt.lower()
                        or (len(kw) <= 4 and sdt.endswith(kw))
                    )
                if khop:
                    tv.insert(
                        "", tk.END, iid=ma,
                        values=(ma, ngay_gio, ten, sdt, tt_hien_thi)
                    )

        def chon_phieu_ket_qua(_=None):
            sel = tv.selection()
            if not sel:
                return
            ma_chon = sel[0]
            phieu = self.quan_ly.tim_phieu_theo_ma(ma_chon)
            if not phieu:
                return
            tab_target = self._phan_loai_tab(phieu)
            win.destroy()
            self._chon_tab(tab_target)
            self._highlight_phieu(ma_chon)

        var_kw.trace_add("write", cap_nhat_ket_qua)
        tv.bind("<Double-1>", chon_phieu_ket_qua)
        ttk.Button(win, text="Chọn phiếu này", command=chon_phieu_ket_qua).pack(
            pady=(0, 10)
        )
        cap_nhat_ket_qua()

    def _highlight_phieu(self, ma_phieu):
        ma_str = str(ma_phieu)

        def tim_iid():
            for iid, p in self._phieu_theo_iid.items():
                if str(getattr(p, "ma_phieu", "")) == ma_str:
                    return iid
            return None

        iid = tim_iid()
        if iid is None and self.filter_mode != "all":
            # Phiếu bị bộ lọc ngày che mất: bỏ lọc để hiển thị được
            self.filter_mode = "all"
            self._nap_bang_phieu()
            iid = tim_iid()
        if iid is None or not self.tree.exists(iid):
            return
        self.tree.selection_set(iid)
        self.tree.focus(iid)
        self.tree.see(iid)
        self.highlighted_ma_phieu = ma_str
        self.tree.item(iid, tags=("highlight",))

        if self._highlight_after_id:
            try:
                self.after_cancel(self._highlight_after_id)
            except Exception:
                pass

        def clear_hl():
            if self.tree.exists(iid):
                self.tree.item(iid, tags=())
            self.highlighted_ma_phieu = None

        self._highlight_after_id = self.after(4000, clear_hl)

    # ==================================================
    # 2. LUỒNG POP-UP TẠO PHIẾU ĐẶT MỚI (3 BƯỚC)
    # ==================================================

    def _mo_popup_tao_phieu_buoc_1(self, draft=None):
        if draft is None:
            draft = {
                "sdt": "",
                "ten_kh": "",
                "email": "",
                "so_khach": 2,
                "ngay": datetime.now().strftime("%d/%m/%Y"),
                "gio": "18:00",
                "ma_ban": self.ban_duoc_chon_tu_so_do,
                "ds_mon": [],
            }

        win = tk.Toplevel(self)
        win.title("Tạo phiếu đặt mới - Bước 1/3: Thông tin đặt chỗ & Khách hàng")
        win.geometry("560x480")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        frame = tk.Frame(win, padx=16, pady=12, bg="#FFFFFF")
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            frame,
            text="BƯỚC 1/3: THÔNG TIN ĐẶT CHỖ & KHÁCH HÀNG",
            font=("Segoe UI", 12, "bold"),
            bg="#FFFFFF",
            fg="#1E3A8A"
        ).pack(anchor="w", pady=(0, 8))

        lbl_warning = tk.Label(
            frame,
            text="",
            bg="#FEF2F2",
            fg="#DC2626",
            font=("Segoe UI", 9, "bold"),
            wraplength=510,
            justify=tk.LEFT
        )
        lbl_warning.pack(fill=tk.X, pady=(0, 6))

        form = tk.Frame(frame, bg="#FFFFFF")
        form.pack(fill=tk.X)

        def add_row(r, label_txt, init_val=""):
            tk.Label(
                form, text=label_txt, bg="#FFFFFF",
                font=("Segoe UI", 9, "bold"), anchor="w"
            ).grid(row=r, column=0, sticky="w", pady=4, padx=(0, 8))
            var = tk.StringVar(value=str(init_val))
            ent = ttk.Entry(form, textvariable=var, width=36)
            ent.grid(row=r, column=1, sticky="ew", pady=4)
            return var, ent

        var_sdt, _ = add_row(0, "Số điện thoại (* 10 số):", draft.get("sdt", ""))
        var_ten, _ = add_row(1, "Họ tên khách hàng (*):", draft.get("ten_kh", ""))
        var_email, _ = add_row(2, "Email (không bắt buộc):", draft.get("email", ""))
        var_so_khach, _ = add_row(3, "Số người đi:", draft.get("so_khach", 2))
        var_ngay, _ = add_row(4, "Ngày đặt (DD/MM/YYYY):", draft.get("ngay", ""))
        var_gio, _ = add_row(5, "Giờ đặt (HH:MM):", draft.get("gio", "18:00"))

        tk.Label(
            frame,
            text="Gợi ý khách hàng cũ (bấm chọn để tự điền):",
            bg="#FFFFFF",
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", pady=(8, 2))
        listbox_kh = tk.Listbox(frame, height=5)
        listbox_kh.pack(fill=tk.X)

        def kiem_tra_no_show_khach(sdt_val, ten_val=""):
            kh = self.quan_ly.tim_khach_theo_sdt(sdt_val.strip()) if sdt_val.strip() else None
            if not kh and ten_val.strip():
                for k in getattr(self.quan_ly, "ds_khach", []):
                    if (
                        ten_val.strip().lower() in str(getattr(k, "ten_kh", "")).lower()
                        and getattr(k, "no_show_flag", False)
                    ):
                        kh = k
                        break
            if kh and getattr(kh, "no_show_flag", False):
                lbl_warning.config(
                    text=f"⚠️ CẢNH BÁO: Khách hàng '{kh.ten_kh}' ({kh.sdt}) có cờ NO-SHOW (bùng kèo) — hệ thống sẽ yêu cầu đặt cọc!"
                )
            else:
                lbl_warning.config(text="")

        def cap_nhat_goi_y(*_):
            q_sdt = var_sdt.get().strip().lower()
            q_ten = var_ten.get().strip().lower()
            listbox_kh.delete(0, tk.END)
            for k in getattr(self.quan_ly, "ds_khach", []):
                k_ten = str(getattr(k, "ten_kh", ""))
                k_sdt = str(getattr(k, "sdt", ""))
                if (
                    (not q_sdt and not q_ten)
                    or (q_sdt and q_sdt in k_sdt.lower())
                    or (q_ten and q_ten in k_ten.lower())
                ):
                    flag_txt = " [NO-SHOW]" if getattr(k, "no_show_flag", False) else ""
                    listbox_kh.insert(tk.END, f"{k_ten} - {k_sdt}{flag_txt}")
            kiem_tra_no_show_khach(var_sdt.get(), var_ten.get())

        def chon_khach_goi_y(_=None):
            sel = listbox_kh.curselection()
            if not sel:
                return
            dong = listbox_kh.get(sel[0])
            parts = dong.replace(" [NO-SHOW]", "").rsplit(" - ", 1)
            if len(parts) == 2:
                _, sdt_ch = parts[0].strip(), parts[1].strip()
                kh = self.quan_ly.tim_khach_theo_sdt(sdt_ch)
                if kh:
                    var_sdt.set(str(kh.sdt))
                    var_ten.set(str(kh.ten_kh))
                    var_email.set(str(getattr(kh, "email", "") or ""))
                    kiem_tra_no_show_khach(str(kh.sdt), str(kh.ten_kh))

        var_sdt.trace_add("write", cap_nhat_goi_y)
        var_ten.trace_add("write", cap_nhat_goi_y)
        listbox_kh.bind("<<ListboxSelect>>", chon_khach_goi_y)
        cap_nhat_goi_y()

        def thu_thap_va_validate():
            sdt = var_sdt.get().strip()
            ten = var_ten.get().strip()
            email = var_email.get().strip()
            ngay = var_ngay.get().strip()
            gio = var_gio.get().strip()

            if not ten:
                messagebox.showwarning(
                    "Thiếu thông tin", "Vui lòng nhập Họ tên khách hàng.", parent=win
                )
                return None

            ok_sdt, msg_sdt = kiem_tra_sdt(sdt)
            digits_only = "".join(ch for ch in sdt if ch.isdigit())
            if not ok_sdt or len(digits_only) != 10:
                messagebox.showerror(
                    "Số điện thoại",
                    msg_sdt or "Số điện thoại phải gồm đúng 10 chữ số.",
                    parent=win
                )
                return None

            ok_mail, msg_mail = kiem_tra_email(email, cho_phep_trong=True)
            if not ok_mail:
                messagebox.showerror("Email", msg_mail, parent=win)
                return None

            ok_dt, msg_dt = kiem_tra_ngay_gio(f"{ngay} {gio}")
            if not ok_dt:
                messagebox.showerror("Ngày giờ", msg_dt, parent=win)
                return None

            try:
                so_khach = int(var_so_khach.get().strip())
                if so_khach <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Số khách", "Số người đi phải là số nguyên dương.", parent=win
                )
                return None

            draft.update({
                "sdt": sdt,
                "ten_kh": ten,
                "email": email,
                "so_khach": so_khach,
                "ngay": ngay,
                "gio": gio,
            })
            return draft

        def sang_buoc_2():
            data = thu_thap_va_validate()
            if data:
                win.destroy()
                self._mo_popup_chon_ban_buoc_2(data)

        def sang_buoc_3():
            data = thu_thap_va_validate()
            if data:
                win.destroy()
                self._mo_popup_thuc_don_buoc_3(data)

        nav = tk.Frame(frame, bg="#FFFFFF")
        nav.pack(fill=tk.X, side=tk.BOTTOM, pady=(10, 0))
        ttk.Button(nav, text="Chọn bàn →", command=sang_buoc_2).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        ttk.Button(nav, text="Chọn món trước →", command=sang_buoc_3).pack(
            side=tk.LEFT
        )
        ttk.Button(nav, text="Hủy", command=win.destroy).pack(side=tk.RIGHT)

    def _lay_ds_ban_trong_phu_hop(self, ngay_str, gio_str, so_khach):
        ket_qua = []
        for b in getattr(self.quan_ly, "ds_ban", []):
            tt_ban = str(getattr(b, "trang_thai", "")).strip()
            if tt_ban in ("Bao tri", "Bảo trì"):
                continue
            if int(getattr(b, "so_ghe", 0) or 0) < int(so_khach):
                continue
            try:
                trung = self.quan_ly.kiem_tra_trung_lich(
                    b.ma_ban, ngay_str, gio_str
                )
            except Exception:
                trung = False
            if not trung:
                ket_qua.append(b)
        return ket_qua

    def _loai_ban_label(self, ban):
        loai = getattr(ban, "loai_ban", "")
        khu = getattr(ban, "khu_vuc", "")
        if (
            loai in ("BanVIP", "VIP")
            or ban.__class__.__name__ == "BanVIP"
            or khu == "Phòng VIP"
        ):
            return "Bàn VIP"
        return "Bàn Thường"

    def _mo_popup_chon_ban_buoc_2(self, draft):
        win = tk.Toplevel(self)
        win.title("Tạo phiếu đặt mới - Bước 2/3: Đề xuất & Chọn bàn trống")
        win.geometry("680x440")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        frame = tk.Frame(win, padx=16, pady=12, bg="#FFFFFF")
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            frame,
            text=f"BƯỚC 2/3: BÀN TRỐNG PHÙ HỢP ({draft['ngay']} {draft['gio']} - {draft['so_khach']} khách)",
            font=("Segoe UI", 11, "bold"),
            bg="#FFFFFF",
            fg="#1E3A8A"
        ).pack(anchor="w", pady=(0, 8))

        ds_ban = self._lay_ds_ban_trong_phu_hop(
            draft["ngay"], draft["gio"], draft["so_khach"]
        )

        cols = ("ma_ban", "loai", "so_ghe", "khu_vuc", "gia")
        tv = ttk.Treeview(frame, columns=cols, show="headings", height=11)
        for c, title, w in [
            ("ma_ban", "Mã bàn", 100),
            ("loai", "Loại bàn", 130),
            ("so_ghe", "Số ghế", 90),
            ("khu_vuc", "Khu vực", 150),
            ("gia", "Phụ phí phòng", 150),
        ]:
            tv.heading(c, text=title)
            tv.column(c, width=w, anchor="center")
        tv.pack(fill=tk.BOTH, expand=True)

        chon_san_iid = None
        for b in ds_ban:
            gia = float(getattr(b, "phu_phi", 0) or 0)
            iid = str(b.ma_ban)
            tv.insert("", tk.END, iid=iid, values=(
                iid,
                self._loai_ban_label(b),
                getattr(b, "so_ghe", 0),
                getattr(b, "khu_vuc", ""),
                f"{gia:,.0f}đ"
            ))
            if draft.get("ma_ban") and str(draft.get("ma_ban")) == iid:
                chon_san_iid = iid

        if chon_san_iid and tv.exists(chon_san_iid):
            tv.selection_set(chon_san_iid)
            tv.focus(chon_san_iid)
        elif ds_ban:
            first_iid = str(ds_ban[0].ma_ban)
            tv.selection_set(first_iid)
            tv.focus(first_iid)

        def lay_ma_ban_chon():
            sel = tv.selection()
            if not sel:
                messagebox.showwarning(
                    "Chưa chọn bàn",
                    "Vui lòng chọn một bàn trống trong danh sách.",
                    parent=win
                )
                return None
            return sel[0]

        def quay_lai_buoc_1():
            sel = tv.selection()
            if sel:
                draft["ma_ban"] = sel[0]
            win.destroy()
            self._mo_popup_tao_phieu_buoc_1(draft)

        def sang_buoc_3():
            ma_b = lay_ma_ban_chon()
            if not ma_b:
                return
            draft["ma_ban"] = ma_b
            win.destroy()
            self._mo_popup_thuc_don_buoc_3(draft)

        def hoan_tat_ngay():
            ma_b = lay_ma_ban_chon()
            if not ma_b:
                return
            draft["ma_ban"] = ma_b
            win.destroy()
            self._thuc_hien_tao_phieu(draft)

        nav = tk.Frame(frame, bg="#FFFFFF")
        nav.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(nav, text="← Quay lại", command=quay_lai_buoc_1).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(nav, text="Đặt món trước →", command=sang_buoc_3).pack(
            side=tk.LEFT, padx=6
        )
        tk.Button(
            nav,
            text="Hoàn tất đặt bàn ngay",
            font=("Segoe UI", 9, "bold"),
            bg="#16A34A",
            fg="white",
            relief=tk.FLAT,
            padx=12,
            pady=4,
            cursor="hand2",
            command=hoan_tat_ngay
        ).pack(side=tk.RIGHT)

    def _mo_popup_thuc_don_buoc_3(self, draft):
        win = tk.Toplevel(self)
        win.title("Tạo phiếu đặt mới - Bước 3/3: Thực đơn & Giỏ hàng đặt trước")
        win.geometry("760x520")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        gio_hang = [dict(m) for m in (draft.get("ds_mon") or [])]

        main_f = tk.Frame(win, padx=14, pady=10, bg="#FFFFFF")
        main_f.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            main_f,
            text="BƯỚC 3/3: CHỌN MÓN ĂN ĐẶT TRƯỚC",
            font=("Segoe UI", 12, "bold"),
            bg="#FFFFFF",
            fg="#1E3A8A"
        ).pack(anchor="w", pady=(0, 8))

        pick_row = tk.Frame(main_f, bg="#FFFFFF")
        pick_row.pack(fill=tk.X, pady=(0, 6))

        values_mon = [
            f"{m.get('ma_mon', '')} - {m.get('ten_mon', '')} ({float(m.get('don_gia', 0)):,.0f}đ)"
            for m in self.ds_thuc_don
        ]
        combo_mon = ttk.Combobox(pick_row, values=values_mon, state="readonly", width=46)
        combo_mon.pack(side=tk.LEFT, padx=(0, 6))
        if values_mon:
            combo_mon.current(0)

        tk.Label(pick_row, text="SL:", bg="#FFFFFF").pack(side=tk.LEFT)
        ent_sl = ttk.Entry(pick_row, width=6)
        ent_sl.insert(0, "1")
        ent_sl.pack(side=tk.LEFT, padx=4)

        cols = ("ma_mon", "ten_mon", "sl", "don_gia", "thanh_tien")
        tv_cart = ttk.Treeview(main_f, columns=cols, show="headings", height=10)
        for c, title, w in [
            ("ma_mon", "Mã món", 80),
            ("ten_mon", "Tên món", 260),
            ("sl", "Số lượng", 80),
            ("don_gia", "Đơn giá", 120),
            ("thanh_tien", "Thành tiền", 140),
        ]:
            tv_cart.heading(c, text=title)
            tv_cart.column(c, width=w, anchor="center")
        tv_cart.pack(fill=tk.BOTH, expand=True)

        cart_bar = tk.Frame(
            main_f, bg="#EFF6FF", bd=1, relief="solid", padx=12, pady=8, cursor="hand2"
        )
        cart_bar.pack(fill=tk.X, pady=(8, 6))
        lbl_cart = tk.Label(
            cart_bar, text="", bg="#EFF6FF", fg="#1E3A8A",
            font=("Segoe UI", 10, "bold"), cursor="hand2"
        )
        lbl_cart.pack(side=tk.LEFT)
        tk.Label(
            cart_bar,
            text="(Bấm vào thanh giỏ hàng để xem chi tiết & xác nhận)",
            bg="#EFF6FF",
            fg="#3B82F6",
            font=("Segoe UI", 9, "italic"),
            cursor="hand2"
        ).pack(side=tk.RIGHT)

        def refresh_cart():
            for item in tv_cart.get_children():
                tv_cart.delete(item)
            tong_sl = 0
            tam_tinh = 0.0
            for idx, m in enumerate(gio_hang):
                sl = int(m.get("so_luong", 1))
                gia = float(m.get("don_gia", 0))
                tt = sl * gia
                m["thanh_tien"] = tt
                tong_sl += sl
                tam_tinh += tt
                tv_cart.insert(
                    "", tk.END, iid=str(idx),
                    values=(m.get("ma_mon", ""), m.get("ten_mon", ""), sl, f"{gia:,.0f}đ", f"{tt:,.0f}đ")
                )
            lbl_cart.config(
                text=f"🛒 Giỏ hàng: {tong_sl} món  |  Tạm tính: {tam_tinh:,.0f}đ"
            )

        def them_mon():
            idx = combo_mon.current()
            if idx < 0 or idx >= len(self.ds_thuc_don):
                return
            try:
                sl = int(ent_sl.get().strip())
                if sl <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Số lượng", "Số lượng món phải là số nguyên dương.", parent=win
                )
                return
            mon = self.ds_thuc_don[idx]
            da_co = next(
                (x for x in gio_hang if x.get("ma_mon") == mon.get("ma_mon")), None
            )
            if da_co:
                da_co["so_luong"] = int(da_co.get("so_luong", 1)) + sl
            else:
                gio_hang.append({
                    "ma_mon": mon.get("ma_mon", ""),
                    "ten_mon": mon.get("ten_mon", ""),
                    "so_luong": sl,
                    "don_gia": float(mon.get("don_gia", 0)),
                    "thanh_tien": sl * float(mon.get("don_gia", 0)),
                })
            refresh_cart()

        def sua_sl_mon():
            sel = tv_cart.selection()
            if not sel:
                messagebox.showwarning(
                    "Chưa chọn món",
                    "Vui lòng chọn món trong giỏ để sửa số lượng.",
                    parent=win
                )
                return
            idx = int(sel[0])
            sl_moi = simpledialog.askinteger(
                "Sửa số lượng",
                "Nhập số lượng mới (0 để xóa):",
                initialvalue=gio_hang[idx]["so_luong"],
                minvalue=0,
                parent=win
            )
            if sl_moi is None:
                return
            if sl_moi == 0:
                gio_hang.pop(idx)
            else:
                gio_hang[idx]["so_luong"] = sl_moi
            refresh_cart()

        def xoa_mon():
            sel = tv_cart.selection()
            if not sel:
                return
            gio_hang.pop(int(sel[0]))
            refresh_cart()

        def mo_khung_xac_nhan_chi_tiet(_=None):
            draft["ds_mon"] = gio_hang
            pop = tk.Toplevel(win)
            pop.title("Xác nhận chi tiết món & tổng tiền")
            pop.geometry("460x380")
            pop.transient(win)
            pop.grab_set()

            pf = tk.Frame(pop, padx=14, pady=12, bg="#FFFFFF")
            pf.pack(fill=tk.BOTH, expand=True)
            tk.Label(
                pf,
                text="CHI TIẾT ĐƠN ĐẶT TRƯỚC",
                font=("Segoe UI", 12, "bold"),
                bg="#FFFFFF",
                fg="#0F172A"
            ).pack(anchor="w", pady=(0, 8))

            txt = tk.Text(pf, height=12, font=("Segoe UI", 9))
            txt.pack(fill=tk.BOTH, expand=True)

            ban_obj = (
                self.quan_ly.tim_ban_theo_ma(draft.get("ma_ban"))
                if draft.get("ma_ban") else None
            )
            gia_ban = (
                float(getattr(ban_obj, "phu_phi", 0) or 0)
            ) if ban_obj else 0.0
            tien_mon = sum(
                float(m.get("don_gia", 0)) * int(m.get("so_luong", 1))
                for m in gio_hang
            )

            lines = [
                f"Khách hàng: {draft['ten_kh']} - {draft['sdt']}",
                f"Thời gian: {draft['ngay']} {draft['gio']} | Số khách: {draft['so_khach']}",
                f"Bàn chọn: {draft.get('ma_ban') or 'Chưa chọn'}",
                "-" * 42,
            ]
            if gio_hang:
                for m in gio_hang:
                    tt = float(m.get("don_gia", 0)) * int(m.get("so_luong", 1))
                    lines.append(f"- {m.get('ten_mon')} x{m.get('so_luong')}: {tt:,.0f}đ")
            else:
                lines.append("(Không đặt món trước)")
            lines.append("-" * 42)
            lines.append(f"Tiền món đặt trước: {tien_mon:,.0f}đ")
            lines.append(f"Phụ phí phòng VIP: {gia_ban:,.0f}đ")
            lines.append(f"Tổng dự kiến: {tien_mon + gia_ban:,.0f}đ")

            txt.insert("1.0", "\n".join(lines))
            txt.config(state=tk.DISABLED)

            def xac_nhan_tu_khung():
                pop.destroy()
                win.destroy()
                self._thuc_hien_tao_phieu(draft)

            btn_f = tk.Frame(pf, bg="#FFFFFF")
            btn_f.pack(fill=tk.X, pady=(8, 0))
            tk.Button(
                btn_f,
                text="Xác nhận đặt bàn",
                font=("Segoe UI", 10, "bold"),
                bg="#16A34A",
                fg="white",
                relief=tk.FLAT,
                padx=12,
                pady=5,
                cursor="hand2",
                command=xac_nhan_tu_khung
            ).pack(side=tk.LEFT)
            ttk.Button(btn_f, text="Đóng", command=pop.destroy).pack(side=tk.RIGHT)

        ttk.Button(pick_row, text="Thêm món", command=them_mon).pack(side=tk.LEFT, padx=4)
        ttk.Button(pick_row, text="Sửa SL", command=sua_sl_mon).pack(side=tk.LEFT, padx=4)
        ttk.Button(pick_row, text="Xóa món", command=xoa_mon).pack(side=tk.LEFT, padx=4)

        cart_bar.bind("<Button-1>", mo_khung_xac_nhan_chi_tiet)
        lbl_cart.bind("<Button-1>", mo_khung_xac_nhan_chi_tiet)
        refresh_cart()

        def quay_lai_buoc_2():
            draft["ds_mon"] = gio_hang
            win.destroy()
            self._mo_popup_chon_ban_buoc_2(draft)

        def hoan_tat_dat_ban():
            draft["ds_mon"] = gio_hang
            win.destroy()
            self._thuc_hien_tao_phieu(draft)

        nav = tk.Frame(main_f, bg="#FFFFFF")
        nav.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(nav, text="← Quay lại chọn bàn", command=quay_lai_buoc_2).pack(
            side=tk.LEFT
        )
        tk.Button(
            nav,
            text="Xác nhận đặt bàn",
            font=("Segoe UI", 10, "bold"),
            bg="#16A34A",
            fg="white",
            relief=tk.FLAT,
            padx=14,
            pady=5,
            cursor="hand2",
            command=hoan_tat_dat_ban
        ).pack(side=tk.RIGHT)

    def _thuc_hien_tao_phieu(self, draft):
        ma_ban = draft.get("ma_ban")
        if not ma_ban:
            ds_ban = self._lay_ds_ban_trong_phu_hop(
                draft["ngay"], draft["gio"], draft["so_khach"]
            )
            if not ds_ban:
                messagebox.showwarning(
                    "Hết bàn",
                    "Không còn bàn trống phù hợp cho khung giờ này.",
                    parent=self
                )
                return
            ma_ban = ds_ban[0].ma_ban

        ds_so = [
            int(str(p.ma_phieu)[3:])
            for p in getattr(self.quan_ly, "ds_phieu", [])
            if str(p.ma_phieu).startswith("PDB") and str(p.ma_phieu)[3:].isdigit()
        ]
        ma_phieu = f"PDB{max(ds_so or [0]) + 1:03d}"

        try:
            phieu = self.quan_ly.dat_ban_moi(
                ma_phieu,
                draft["ten_kh"],
                draft["sdt"],
                draft["email"],
                ma_ban,
                draft["ngay"],
                draft["gio"],
                so_khach=draft["so_khach"],
                ds_mon_dat=draft.get("ds_mon") or [],
            )

            trang_thai = self._lay_trang_thai_raw(phieu)
            if trang_thai == "Cho coc":
                setattr(phieu, "ma_qr_coc", "QR-" + uuid.uuid4().hex[:10].upper())
                if not getattr(phieu, "han_thanh_toan", None):
                    setattr(
                        phieu,
                        "han_thanh_toan",
                        (datetime.now() + timedelta(minutes=20)).strftime("%Y-%m-%d %H:%M:%S")
                    )
                self.quan_ly.luu_tat_ca_du_lieu()

            self.ban_duoc_chon_tu_so_do = None
            tab_moi = self._phan_loai_tab(phieu)
            self._chon_tab(tab_moi)
            self._lam_moi_tat_ca()
            self._highlight_phieu(phieu.ma_phieu)

            messagebox.showinfo(
                "Đặt bàn thành công",
                f"Đã tạo phiếu {phieu.ma_phieu} (Bàn {phieu.ban.ma_ban}) — Trạng thái: {self._ten_hien_thi_trang_thai(phieu)}\nTiền cọc: {float(getattr(phieu, 'tien_coc', 0)):,.0f}đ",
                parent=self
            )

            self._hien_thi_qr(phieu)

        except Exception as e:
            messagebox.showerror("Không thể đặt bàn", str(e), parent=self)

    # ==================================================
    # 3. KHU VỰC CẢNH BÁO & ĐẾM NGƯỢC
    # ==================================================

    def _bat_dau_vong_lap_thoi_gian(self):
        self._cap_nhat_canh_bao_va_dem_nguoc()
        self._tick_after_id = self.after(1000, self._bat_dau_vong_lap_thoi_gian)

    def _parse_han_thanh_toan(self, han_str):
        if not han_str:
            return None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"):
            try:
                return datetime.strptime(str(han_str).strip(), fmt)
            except ValueError:
                continue
        return None

    def _cap_nhat_canh_bao_va_dem_nguoc(self):
        if not hasattr(self, "countdown_frame") or not hasattr(self, "late_frame"):
            return

        try:
            if self.quan_ly.xu_ly_tu_dong_het_han():
                self._nap_bang_phieu()
        except Exception:
            pass

        now_dt = datetime.now()

        # Mỗi mục: (khóa, nội dung, thông tin khách để gọi điện hoặc None)
        muc_coc = []
        for p in list(getattr(self.quan_ly, "ds_phieu", [])):
            if self._phan_loai_tab(p) != "cho_coc":
                continue
            han_dt = self._parse_han_thanh_toan(getattr(p, "han_thanh_toan", None))
            if han_dt is None:
                han_dt = now_dt + timedelta(minutes=20)
                setattr(p, "han_thanh_toan", han_dt.strftime("%Y-%m-%d %H:%M:%S"))
            con_lai_sec = max(int((han_dt - now_dt).total_seconds()), 0)
            muc_coc.append((
                p.ma_phieu,
                f"• {p.ma_phieu} (Bàn {p.ban.ma_ban}) — Còn "
                f"{con_lai_sec // 60:02d}:{con_lai_sec % 60:02d}",
                None
            ))

        muc_tre = []
        for p in getattr(self.quan_ly, "ds_phieu", []):
            if self._phan_loai_tab(p) != "da_dat":
                continue
            try:
                hen_dt = datetime.strptime(
                    f"{str(p.ngay_dat).strip()} {str(p.gio_dat).strip()}",
                    "%d/%m/%Y %H:%M"
                )
            except ValueError:
                continue
            phut_tre = int((now_dt - hen_dt).total_seconds() // 60)
            if TRE_CANH_BAO_PHUT <= phut_tre < TRE_NO_SHOW_PHUT:
                muc_tre.append((
                    p.ma_phieu,
                    f"• {p.ma_phieu} - {p.khach_hang.ten_kh} (Trễ {phut_tre}p)",
                    (p.khach_hang.ten_kh, p.khach_hang.sdt)
                ))

        self._ve_khung_canh_bao(
            self.countdown_frame, "coc", muc_coc,
            "Không có phiếu chờ cọc.", "#FFFBEB", "#78350F", "#92400E"
        )
        self._ve_khung_canh_bao(
            self.late_frame, "tre", muc_tre,
            f"Không có khách trễ {TRE_CANH_BAO_PHUT}–{TRE_NO_SHOW_PHUT} phút.",
            "#FEF2F2", "#7F1D1D", "#991B1B"
        )

    def _ve_khung_canh_bao(self, khung, ten, muc, thong_bao_rong, bg, fg, fg_rong):
        """Chỉ dựng lại widget khi tập phiếu đổi; còn lại chỉ cập nhật chữ tại chỗ."""
        if not hasattr(self, "_cache_canh_bao"):
            self._cache_canh_bao = {}

        khoa = tuple(m[0] for m in muc)
        cache = self._cache_canh_bao.get(ten)

        if cache is not None and cache["khoa"] == khoa:
            for nhan, m in zip(cache["nhan"], muc):
                if nhan.cget("text") != m[1]:
                    nhan.config(text=m[1])
            return

        for w in khung.winfo_children():
            w.destroy()

        ds_nhan = []
        if not muc:
            tk.Label(
                khung, text=thong_bao_rong, bg=bg, fg=fg_rong,
                font=("Segoe UI", 9, "italic")
            ).pack(anchor="w")
        for ma, noi_dung, lien_he in muc:
            if lien_he is None:
                nhan = tk.Label(
                    khung, text=noi_dung, bg=bg, fg=fg,
                    font=("Segoe UI", 9, "bold"), anchor="w"
                )
                nhan.pack(fill=tk.X)
            else:
                row = tk.Frame(khung, bg=bg)
                row.pack(fill=tk.X, pady=1)
                nhan = tk.Label(
                    row, text=noi_dung, bg=bg, fg=fg,
                    font=("Segoe UI", 9), anchor="w"
                )
                nhan.pack(side=tk.LEFT)
                ttk.Button(
                    row, text="Gọi điện",
                    command=lambda t=lien_he[0], s=lien_he[1]: self._goi_dien_khach(t, s)
                ).pack(side=tk.RIGHT)
            ds_nhan.append(nhan)

        self._cache_canh_bao[ten] = {"khoa": khoa, "nhan": ds_nhan}

    def _goi_dien_khach(self, ten_kh, sdt):
        try:
            self.clipboard_clear()
            self.clipboard_append(str(sdt))
        except Exception:
            pass
        messagebox.showinfo(
            "Gọi điện nhắc khách",
            f"Khách hàng: {ten_kh}\nSố điện thoại: {sdt}\nĐã sao chép SĐT vào clipboard để liên hệ.",
            parent=self
        )

    # ==================================================
    # 4. BẢNG 5 TAB & THAO TÁC ĐỘNG
    # ==================================================

    def _chon_tab(self, tab_key):
        self.current_tab_key = tab_key
        for k, (btn, _) in self.tab_buttons.items():
            if k == tab_key:
                btn.config(bg="#1E293B", fg="#FFFFFF")
            else:
                btn.config(bg="#E2E8F0", fg="#1E293B")
        self._render_action_bar()
        self._nap_bang_phieu()

    def _render_action_bar(self):
        for w in self.action_bar.winfo_children():
            w.destroy()

        tab = self.current_tab_key
        if tab == "cho_coc":
            tk.Button(
                self.action_bar, text="✅ Xác nhận đã nhận cọc",
                font=("Segoe UI", 9, "bold"), bg="#16A34A", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._xac_nhan_coc
            ).pack(side=tk.LEFT, padx=4)
            ttk.Button(
                self.action_bar, text="Hiển thị QR cọc",
                command=self._hien_thi_qr_phieu_chon
            ).pack(side=tk.LEFT, padx=4)
            tk.Button(
                self.action_bar, text="❌ Hủy phiếu",
                font=("Segoe UI", 9, "bold"), bg="#DC2626", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=lambda: self._huy_hoac_noshow(la_no_show=False)
            ).pack(side=tk.LEFT, padx=4)
        elif tab == "da_dat":
            tk.Button(
                self.action_bar, text="🍽️ Check-in (Nhận bàn)",
                font=("Segoe UI", 9, "bold"), bg="#2563EB", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._check_in
            ).pack(side=tk.LEFT, padx=4)
            ttk.Button(
                self.action_bar, text="🔄 Chuyển bàn", command=self._chuyen_ban
            ).pack(side=tk.LEFT, padx=4)
            ttk.Button(
                self.action_bar, text="⏰ Gia hạn trễ", command=self._gia_han_tre
            ).pack(side=tk.LEFT, padx=4)
            tk.Button(
                self.action_bar, text="❌ Hủy / Báo No-show",
                font=("Segoe UI", 9, "bold"), bg="#DC2626", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=lambda: self._huy_hoac_noshow(la_no_show=True)
            ).pack(side=tk.LEFT, padx=4)
        elif tab == "dang_phuc_vu":
            tk.Button(
                self.action_bar, text="💳 Thanh toán & Trả bàn",
                font=("Segoe UI", 9, "bold"), bg="#0D9488", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._thanh_toan_va_tra_ban
            ).pack(side=tk.LEFT, padx=4)
        elif tab == "hoan_thanh":
            tk.Button(
                self.action_bar, text="🗑️ Xóa phiếu đã chọn",
                font=("Segoe UI", 9, "bold"), bg="#DC2626", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._xoa_phieu_da_chon
            ).pack(side=tk.LEFT, padx=4)
            tk.Button(
                self.action_bar, text="🧹 Xóa hàng loạt",
                font=("Segoe UI", 9, "bold"), bg="#991B1B", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._xoa_hang_loat_hoan_thanh
            ).pack(side=tk.LEFT, padx=4)
        elif tab == "huy_noshow":
            tk.Label(
                self.action_bar,
                text="Danh sách phiếu đã hủy hoặc khách No-show (lưu phục vụ đối soát & thống kê).",
                bg="#E2E8F0",
                fg="#475569",
                font=("Segoe UI", 9, "italic")
            ).pack(side=tk.LEFT, padx=6)

    def _lam_moi_tat_ca(self):
        self._chon_tab(self.current_tab_key)
        self._cap_nhat_canh_bao_va_dem_nguoc()

    def _nap_bang_phieu(self):
        if not hasattr(self, "tree"):
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._phieu_theo_iid = {}

        for p in getattr(self.quan_ly, "ds_phieu", []):
            if self._phan_loai_tab(p) != self.current_tab_key:
                continue
            if not self._phieu_khop_bo_loc_ngay(p):
                continue

            ma = str(getattr(p, "ma_phieu", ""))
            ten_kh = str(getattr(p.khach_hang, "ten_kh", ""))
            sdt_kh = str(getattr(p.khach_hang, "sdt", ""))
            ma_ban = str(getattr(p.ban, "ma_ban", ""))
            loai_b = "VIP" if self._loai_ban_label(p.ban) == "Bàn VIP" else "Thường"
            ds_mon = getattr(p, "ds_mon_dat", []) or []
            tong_sl_mon = sum(
                int(m.get("so_luong", 1) or 1) for m in ds_mon if isinstance(m, dict)
            )
            tien_mon = self._tong_tien_mon_phieu(p)
            mon_txt = (
                f"{tong_sl_mon} món - {tien_mon:,.0f}đ"
                if tong_sl_mon > 0
                else "0 món - 0đ"
            )

            ngay_s = str(getattr(p, "ngay_dat", ""))
            gio_s = str(getattr(p, "gio_dat", ""))
            ngay_ngan = ngay_s[:5] if len(ngay_s) >= 5 else ngay_s
            so_kh = getattr(p, "so_khach", getattr(p.ban, "so_ghe", 2))
            coc = float(getattr(p, "tien_coc", 0) or 0)

            tags = ("highlight",) if self.highlighted_ma_phieu == ma else ()
            iid_phieu = f"phieu_{id(p)}"

            self.tree.insert(
                "",
                tk.END,
                iid=iid_phieu,
                tags=tags,
                values=(
                    ma,
                    f"{ten_kh} - {sdt_kh}",
                    f"{ma_ban} - {loai_b}",
                    mon_txt,
                    f"{gio_s} - {ngay_ngan}",
                    f"{so_kh} người",
                    f"{coc:,.0f}đ",
                ),
            )
            self._phieu_theo_iid[iid_phieu] = p

    def _xu_ly_click_bang(self, event):
        col = self.tree.identify_column(event.x)
        row_id = self.tree.identify_row(event.y)

        if not row_id:
            return

        if col == "#4":
            phieu = self._phieu_theo_iid.get(row_id)

            if phieu:
                self._mo_popup_chi_tiet_mon_phieu(phieu)

    def _mo_popup_chi_tiet_mon_phieu(self, phieu):
        tab_p = self._phan_loai_tab(phieu)
        cho_phep_sua = tab_p not in ("hoan_thanh", "huy_noshow")

        win = tk.Toplevel(self)
        win.title(f"Chi tiết món đặt - Phiếu {phieu.ma_phieu}")
        win.geometry("620x420")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        ds_mon = [dict(m) for m in (getattr(phieu, "ds_mon_dat", []) or [])]

        f = tk.Frame(win, padx=14, pady=12, bg="#FFFFFF")
        f.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            f,
            text=f"DANH SÁCH MÓN - PHIẾU {phieu.ma_phieu}",
            font=("Segoe UI", 12, "bold"),
            bg="#FFFFFF"
        ).pack(anchor="w", pady=(0, 6))

        if cho_phep_sua and self.ds_thuc_don:
            add_f = tk.Frame(f, bg="#FFFFFF")
            add_f.pack(fill=tk.X, pady=(0, 6))
            vals = [
                f"{m.get('ma_mon', '')} - {m.get('ten_mon', '')} ({float(m.get('don_gia', 0)):,.0f}đ)"
                for m in self.ds_thuc_don
            ]
            cb = ttk.Combobox(add_f, values=vals, state="readonly", width=40)
            cb.pack(side=tk.LEFT, padx=(0, 6))
            cb.current(0)
            ent_sl = ttk.Entry(add_f, width=5)
            ent_sl.insert(0, "1")
            ent_sl.pack(side=tk.LEFT, padx=4)

            def them():
                idx = cb.current()
                if idx < 0:
                    return
                try:
                    sl = int(ent_sl.get().strip())
                    if sl <= 0:
                        raise ValueError
                except ValueError:
                    messagebox.showerror(
                        "Số lượng", "Số lượng phải là số nguyên dương.", parent=win
                    )
                    return
                m_src = self.ds_thuc_don[idx]
                da_co = next(
                    (x for x in ds_mon if x.get("ma_mon") == m_src.get("ma_mon")), None
                )
                if da_co:
                    da_co["so_luong"] = int(da_co.get("so_luong", 1)) + sl
                    da_co["thanh_tien"] = da_co["so_luong"] * float(da_co.get("don_gia", 0))
                else:
                    ds_mon.append({
                        "ma_mon": m_src.get("ma_mon", ""),
                        "ten_mon": m_src.get("ten_mon", ""),
                        "so_luong": sl,
                        "don_gia": float(m_src.get("don_gia", 0)),
                        "thanh_tien": sl * float(m_src.get("don_gia", 0)),
                    })
                reload_tv()

            ttk.Button(add_f, text="Thêm món", command=them).pack(side=tk.LEFT, padx=4)

        tv = ttk.Treeview(f, columns=("ten", "sl", "gia", "tt"), show="headings", height=9)
        for c, t, w in [
            ("ten", "Tên món", 250),
            ("sl", "Số lượng", 80),
            ("gia", "Đơn giá", 120),
            ("tt", "Thành tiền", 130),
        ]:
            tv.heading(c, text=t)
            tv.column(c, width=w, anchor="center")
        tv.pack(fill=tk.BOTH, expand=True)

        lbl_tong = tk.Label(
            f, text="", bg="#FFFFFF", font=("Segoe UI", 10, "bold"), fg="#1E3A8A"
        )
        lbl_tong.pack(anchor="e", pady=6)

        def reload_tv():
            for i in tv.get_children():
                tv.delete(i)
            tong = 0.0
            for idx, m in enumerate(ds_mon):
                sl = int(m.get("so_luong", 1))
                gia = float(m.get("don_gia", 0))
                tt = sl * gia
                m["thanh_tien"] = tt
                tong += tt
                tv.insert(
                    "", tk.END, iid=str(idx),
                    values=(m.get("ten_mon", ""), sl, f"{gia:,.0f}đ", f"{tt:,.0f}đ")
                )
            lbl_tong.config(text=f"Tổng tiền món: {tong:,.0f}đ")

        reload_tv()

        btn_f = tk.Frame(f, bg="#FFFFFF")
        btn_f.pack(fill=tk.X)

        if cho_phep_sua:
            def xoa_chon():
                sel = tv.selection()
                if not sel:
                    return
                ds_mon.pop(int(sel[0]))
                reload_tv()

            def luu_mon():
                try:
                    self.quan_ly.cap_nhat_mon_an(phieu.ma_phieu, ds_mon)
                    self._nap_bang_phieu()
                    messagebox.showinfo(
                        "Đã lưu", "Đã cập nhật danh sách món cho phiếu.", parent=win
                    )
                    win.destroy()
                except Exception as e:
                    messagebox.showerror("Lỗi", str(e), parent=win)

            ttk.Button(btn_f, text="Xóa món chọn", command=xoa_chon).pack(
                side=tk.LEFT, padx=(0, 6)
            )
            tk.Button(
                btn_f, text="Lưu thay đổi", font=("Segoe UI", 9, "bold"),
                bg="#2563EB", fg="white", relief=tk.FLAT, padx=10, pady=4,
                cursor="hand2", command=luu_mon
            ).pack(side=tk.LEFT)

        ttk.Button(btn_f, text="Đóng", command=win.destroy).pack(side=tk.RIGHT)

    def _lay_phieu_chon(self):
        sel = self.tree.selection()

        if not sel:
            messagebox.showwarning(
                "Chưa chọn phiếu",
                "Vui lòng chọn một phiếu trong danh sách.",
                parent=self
            )
            return None

        return self._phieu_theo_iid.get(sel[0])

    def _xac_nhan_coc(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        so_tien = simpledialog.askfloat(
            "Xác nhận đã nhận cọc",
            f"Phiếu {phieu.ma_phieu} — Tiền cọc yêu cầu: {float(getattr(phieu, 'tien_coc', 0)):,.0f}đ\nNhập số tiền thực nhận:",
            initialvalue=float(getattr(phieu, "tien_coc", 0) or 10000),
            minvalue=1,
            parent=self
        )
        if so_tien is None:
            return
        try:
            self.quan_ly.xac_nhan_da_coc(phieu.ma_phieu, so_tien)
            self._chon_tab("da_dat")
            self._lam_moi_tat_ca()
            messagebox.showinfo(
                "Thành công",
                f"Phiếu {phieu.ma_phieu} đã chuyển sang tab Đã đặt.",
                parent=self
            )
        except Exception as e:
            messagebox.showerror("Lỗi xác nhận cọc", str(e), parent=self)

    def _hien_thi_qr_phieu_chon(self):
        phieu = self._lay_phieu_chon()
        if phieu:
            self._hien_thi_qr(phieu)

    def _hien_thi_qr(self, phieu):
        ma_qr = getattr(phieu, "ma_qr_coc", None)
        if not ma_qr:
            ma_qr = "QR-" + uuid.uuid4().hex[:10].upper()
            setattr(phieu, "ma_qr_coc", ma_qr)
            self.quan_ly.luu_tat_ca_du_lieu()

        popup = tk.Toplevel(self)
        popup.title("Mã QR xác nhận phiếu / tiền cọc")
        popup.geometry("420x540")
        popup.resizable(False, False)
        popup.transient(self.winfo_toplevel())
        popup.grab_set()

        tk.Label(
            popup, text="MÃ QR XÁC NHẬN PHIẾU ĐẶT",
            font=("Segoe UI", 14, "bold"), fg="#1E3A8A"
        ).pack(pady=12)
        tk.Label(
            popup,
            text=(
                f"Mã phiếu: {phieu.ma_phieu}\n"
                f"Khách hàng: {phieu.khach_hang.ten_kh} ({phieu.khach_hang.sdt})\n"
                f"Bàn: {phieu.ban.ma_ban} | Thời gian: {phieu.gio_dat} - {phieu.ngay_dat}\n"
                f"Tiền cọc: {float(getattr(phieu, 'tien_coc', 0)):,.0f}đ\n"
                f"Nội dung: {ma_qr}"
            ),
            font=("Segoe UI", 10),
            justify=tk.LEFT
        ).pack(pady=6)

        canvas = tk.Canvas(
            popup, width=220, height=220, bg="white",
            highlightthickness=1, highlightbackground="#CBD5E1"
        )
        canvas.pack(pady=8)

        seed = hashlib.sha256(ma_qr.encode()).digest()
        n = 27
        sz = 7
        for r in range(n):
            for c in range(n):
                b = seed[(r * n + c) % len(seed)]
                if (b >> ((r + c) % 8)) & 1:
                    canvas.create_rectangle(
                        c * sz + 10, r * sz + 10, c * sz + 10 + sz, r * sz + 10 + sz,
                        fill="#111827", outline="#111827"
                    )

        tk.Label(
            popup, text="QR MÔ PHỎNG NỘI BỘ",
            fg="#DC2626", font=("Segoe UI", 9, "bold")
        ).pack(pady=4)
        ttk.Button(popup, text="Đóng", command=popup.destroy).pack(pady=8)

    def _check_in(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        try:
            self.quan_ly.xac_nhan_check_in(phieu.ma_phieu)
            if messagebox.askyesno(
                "Gộp thêm bàn?",
                "Khách có đi đông hơn dự kiến và cần gộp thêm bàn khác không?",
                parent=self
            ):
                self._mo_popup_gop_them_ban(phieu)
            self._chon_tab("dang_phuc_vu")
            self._lam_moi_tat_ca()
            messagebox.showinfo(
                "Check-in thành công",
                f"Phiếu {phieu.ma_phieu} đã chuyển sang Đang phục vụ.",
                parent=self
            )
        except Exception as e:
            messagebox.showerror("Lỗi Check-in", str(e), parent=self)

    def _mo_popup_gop_them_ban(self, phieu_chinh):
        ban_trong_khac = [
            b for b in getattr(self.quan_ly, "ds_ban", [])
            if str(b.ma_ban) != str(phieu_chinh.ban.ma_ban)
            and self.quan_ly.ban_dang_ranh_luc(b.ma_ban)
        ]
        if not ban_trong_khac:
            messagebox.showinfo(
                "Thông báo", "Hiện không có bàn rảnh nào khác để gộp thêm.", parent=self
            )
            return

        win = tk.Toplevel(self)
        win.title(f"Gộp thêm bàn vào phiếu {phieu_chinh.ma_phieu}")
        win.geometry("420x240")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        tk.Label(
            win, text="Chọn bàn Trống cần gộp thêm:", font=("Segoe UI", 10, "bold")
        ).pack(pady=10)
        ds_str = [
            f"{b.ma_ban} - {self._loai_ban_label(b)} ({b.so_ghe} ghế)"
            for b in ban_trong_khac
        ]
        cb = ttk.Combobox(win, values=ds_str, state="readonly", width=42)
        cb.pack(pady=6)
        cb.current(0)

        def xac_nhan_gop():
            idx = cb.current()
            if idx < 0:
                return
            ban_phu = ban_trong_khac[idx]
            try:
                self.quan_ly.gop_them_ban_trong(phieu_chinh.ma_phieu, ban_phu.ma_ban)
                win.destroy()
                self._lam_moi_tat_ca()
                messagebox.showinfo(
                    "Đã gộp bàn",
                    f"Đã gộp bàn {ban_phu.ma_ban} vào phiếu {phieu_chinh.ma_phieu}.",
                    parent=self
                )
            except Exception as e:
                messagebox.showerror("Lỗi gộp bàn", str(e), parent=win)

        ttk.Button(win, text="Xác nhận gộp", command=xac_nhan_gop).pack(pady=12)

    def _chuyen_ban(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        ds_trong = self._lay_ds_ban_trong_phu_hop(
            phieu.ngay_dat,
            phieu.gio_dat,
            getattr(phieu, "so_khach", getattr(phieu.ban, "so_ghe", 1))
        )
        ds_khac = [b for b in ds_trong if str(b.ma_ban) != str(phieu.ban.ma_ban)]
        if not ds_khac:
            messagebox.showwarning(
                "Không có bàn trống",
                "Không có bàn trống khác phù hợp cùng khung giờ.",
                parent=self
            )
            return

        win = tk.Toplevel(self)
        win.title(f"Chuyển bàn cho phiếu {phieu.ma_phieu}")
        win.geometry("380x200")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        tk.Label(
            win,
            text=f"Bàn hiện tại: {phieu.ban.ma_ban} — Chọn bàn mới:",
            font=("Segoe UI", 10, "bold")
        ).pack(pady=12)
        vals = [
            f"{b.ma_ban} - {self._loai_ban_label(b)} ({b.so_ghe} ghế)"
            for b in ds_khac
        ]
        cb = ttk.Combobox(win, values=vals, state="readonly", width=36)
        cb.pack(pady=6)
        cb.current(0)

        def ap_dung():
            idx = cb.current()
            if idx < 0:
                return
            try:
                self.quan_ly.chuyen_ban(phieu.ma_phieu, ds_khac[idx].ma_ban)
                win.destroy()
                self._nap_bang_phieu()
                messagebox.showinfo(
                    "Thành công",
                    f"Đã chuyển phiếu {phieu.ma_phieu} sang bàn {ds_khac[idx].ma_ban}.",
                    parent=self
                )
            except Exception as e:
                messagebox.showerror("Lỗi chuyển bàn", str(e), parent=win)

        ttk.Button(win, text="Xác nhận chuyển bàn", command=ap_dung).pack(pady=12)

    def _gia_han_tre(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        so_phut = simpledialog.askinteger(
            "Gia hạn giờ hẹn",
            f"Phiếu {phieu.ma_phieu} (hiện tại {phieu.gio_dat} - {phieu.ngay_dat})\nNhập số phút cộng thêm:",
            initialvalue=15,
            minvalue=1,
            maxvalue=180,
            parent=self
        )
        if not so_phut:
            return
        try:
            self.quan_ly.gia_han_gio_hen(phieu.ma_phieu, so_phut)
            self._lam_moi_tat_ca()
            messagebox.showinfo(
                "Đã gia hạn",
                f"Đã cộng thêm {so_phut} phút cho phiếu {phieu.ma_phieu} (giờ mới: {phieu.gio_dat}).",
                parent=self
            )
        except Exception as e:
            messagebox.showerror("Không thể gia hạn", str(e), parent=self)

    def _huy_hoac_noshow(self, la_no_show=False):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        msg = (
            f"Xác nhận hủy phiếu {phieu.ma_phieu} và gắn cờ No-show (bùng kèo) cho khách {phieu.khach_hang.ten_kh}?"
            if la_no_show
            else f"Bạn có chắc muốn hủy phiếu {phieu.ma_phieu} và giải phóng bàn {phieu.ban.ma_ban}?"
        )
        if not messagebox.askyesno("Xác nhận", msg, parent=self):
            return
        try:
            self.quan_ly.huy_phieu_dat(phieu.ma_phieu, la_no_show=la_no_show)
            self._chon_tab("huy_noshow")
            self._lam_moi_tat_ca()
            messagebox.showinfo(
                "Hoàn tất",
                f"Phiếu {phieu.ma_phieu} đã chuyển sang Đã hủy / No-show.",
                parent=self
            )
        except Exception as e:
            messagebox.showerror("Lỗi", str(e), parent=self)

    def _thanh_toan_va_tra_ban(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return

        tien_mon = self._tong_tien_mon_phieu(phieu)
        tong_bill = self.quan_ly.tong_tien_phieu(phieu)
        gia_ban = max(tong_bill - tien_mon, 0.0)
        coc = float(getattr(phieu, "tien_coc", 0) or 0)
        con_lai = max(0.0, tong_bill - coc)

        win = tk.Toplevel(self)
        win.title(f"Thanh toán & Trả bàn - Phiếu {phieu.ma_phieu}")
        win.geometry("440x320")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        f = tk.Frame(win, padx=16, pady=14, bg="#FFFFFF")
        f.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            f, text="HÓA ĐƠN THANH TOÁN",
            font=("Segoe UI", 13, "bold"), bg="#FFFFFF", fg="#0F172A"
        ).pack(anchor="w", pady=(0, 8))
        tk.Label(
            f,
            text=(
                f"Mã phiếu: {phieu.ma_phieu} | Bàn: {phieu.ban.ma_ban}\n"
                f"Khách hàng: {phieu.khach_hang.ten_kh} ({phieu.khach_hang.sdt})\n"
                f"Tiền món: {tien_mon:,.0f}đ\n"
                f"Phụ phí phòng VIP: {gia_ban:,.0f}đ\n"
                f"Tổng hóa đơn: {tong_bill:,.0f}đ\n"
                f"Đã đặt cọc: -{coc:,.0f}đ"
            ),
            font=("Segoe UI", 10),
            justify=tk.LEFT,
            bg="#FFFFFF"
        ).pack(anchor="w")

        tk.Label(
            f, text=f"Cần thanh toán thêm: {con_lai:,.0f}đ",
            font=("Segoe UI", 11, "bold"), fg="#16A34A", bg="#FFFFFF"
        ).pack(anchor="w", pady=8)

        tk.Label(
            f, text="Phương thức thanh toán:", bg="#FFFFFF", font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")
        cb_pt = ttk.Combobox(
            f, values=["Tien mat", "Chuyen khoan", "The"], state="readonly", width=24
        )
        cb_pt.pack(anchor="w", pady=4)
        cb_pt.current(0)

        def xac_nhan_tt():
            try:
                self.quan_ly.thanh_toan_phieu(phieu.ma_phieu, phuong_thuc_tt=cb_pt.get())

                win.destroy()
                self._chon_tab("hoan_thanh")
                self._lam_moi_tat_ca()
                messagebox.showinfo(
                    "Thanh toán thành công",
                    f"Đã thanh toán phiếu {phieu.ma_phieu}, lưu lịch sử hóa đơn. Bàn chuyển sang Đang dọn, hãy xác nhận dọn xong trên sơ đồ bàn.",
                    parent=self
                )
            except Exception as e:
                messagebox.showerror("Lỗi thanh toán", str(e), parent=win)

        btn_f = tk.Frame(f, bg="#FFFFFF")
        btn_f.pack(fill=tk.X, side=tk.BOTTOM)
        tk.Button(
            btn_f, text="Xác nhận thanh toán", font=("Segoe UI", 10, "bold"),
            bg="#16A34A", fg="white", relief=tk.FLAT, padx=12, pady=5,
            cursor="hand2", command=xac_nhan_tt
        ).pack(side=tk.LEFT)
        ttk.Button(btn_f, text="Hủy", command=win.destroy).pack(side=tk.RIGHT)

    def _xoa_phieu_da_chon(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        if not messagebox.askyesno(
            "Xóa phiếu",
            f"Xóa phiếu hoàn thành {phieu.ma_phieu} khỏi danh sách?",
            parent=self
        ):
            return
        if phieu in self.quan_ly.ds_phieu:
            self.quan_ly.ds_phieu.remove(phieu)
            self.quan_ly.luu_tat_ca_du_lieu()
            self._nap_bang_phieu()

    def _xoa_hang_loat_hoan_thanh(self):
        ds_ht = [
            p for p in getattr(self.quan_ly, "ds_phieu", [])
            if self._phan_loai_tab(p) == "hoan_thanh"
            and self._phieu_khop_bo_loc_ngay(p)
        ]
        if not ds_ht:
            messagebox.showinfo(
                "Thông báo",
                "Không có phiếu Hoàn thành nào trong bộ lọc hiện tại để xóa.",
                parent=self
            )
            return
        if not messagebox.askyesno(
            "Xóa hàng loạt",
            f"Xóa {len(ds_ht)} phiếu đang hiển thị ở tab Hoàn thành?",
            parent=self
        ):
            return
        ma_xoa = {p.ma_phieu for p in ds_ht}
        self.quan_ly.ds_phieu = [
            p for p in self.quan_ly.ds_phieu if p.ma_phieu not in ma_xoa
        ]
        self.quan_ly.luu_tat_ca_du_lieu()
        self._nap_bang_phieu()
        messagebox.showinfo(
            "Đã xóa", f"Đã xóa {len(ma_xoa)} phiếu hoàn thành.", parent=self
        )

    
    # ==================================================
    # TÍCH HỢP SƠ ĐỒ BÀN (MainDashboard)
    # ==================================================

    def mo_thanh_toan_theo_ban(self, ma_ban):
        self._chon_tab("dang_phuc_vu")

        for iid, p in self._phieu_theo_iid.items():
            if (
                self._phieu_thuoc_ban(p, ma_ban)
                and self._phan_loai_tab(p) == "dang_phuc_vu"
                and self.tree.exists(iid)
            ):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
                self._thanh_toan_va_tra_ban()
                return

        messagebox.showwarning(
            "Không tìm thấy phiếu",
            f"Không có phiếu Đang phục vụ cho bàn {ma_ban}.",
            parent=self
        )

    def chon_ban_dat_truoc(self, ma_ban):
        self.ban_duoc_chon_tu_so_do = ma_ban
        self._mo_popup_tao_phieu_buoc_1()

    
    def _gia_tri_phieu(self, doi_tuong, ten, mac_dinh=""):
        if isinstance(doi_tuong, dict):
            return doi_tuong.get(ten, mac_dinh)

        return getattr(doi_tuong, ten, mac_dinh)


    def _ma_ban_phieu(self, phieu):
        ban = self._gia_tri_phieu(phieu, "ban", None)

        return str(
            self._gia_tri_phieu(ban, "ma_ban", "")
        ).strip()


    def _phieu_thuoc_ban(self, phieu, ma_ban):
        ma_ban = str(ma_ban).strip().casefold()

        # Kiểm tra bàn chính
        if self._ma_ban_phieu(phieu).casefold() == ma_ban:
            return True

        # Kiểm tra các bàn được gộp
        ds_ban_gop = self._gia_tri_phieu(
            phieu, "ds_ban_gop", []
        ) or []

        for ban in ds_ban_gop:
            if isinstance(ban, dict):
                ma_phu = ban.get("ma_ban", "")
            else:
                ma_phu = str(ban)

            if str(ma_phu).strip().casefold() == ma_ban:
                return True

        return False


    def mo_danh_sach_phieu_theo_ban(self, ma_ban):
        ds_phieu = [
            p for p in getattr(self.quan_ly, "ds_phieu", [])
            if self._phieu_thuoc_ban(p, ma_ban)
        ]

        win = tk.Toplevel(self)
        win.title(f"Danh sách phiếu - Bàn {ma_ban}")
        win.geometry("900x480")
        win.transient(self.winfo_toplevel())

        khung = tk.Frame(win, padx=15, pady=12)
        khung.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            khung,
            text=f"DANH SÁCH PHIẾU ĐẶT BÀN {ma_ban}",
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", pady=(0, 10))

        tk.Label(
            khung,
            text=f"Tổng số phiếu: {len(ds_phieu)}",
            font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(0, 8))

        cot = (
            "ma_phieu", "ten_kh", "sdt",
            "ngay_gio", "so_khach", "trang_thai"
        )

        tree = ttk.Treeview(
            khung,
            columns=cot,
            show="headings",
            height=12
        )

        headers = {
            "ma_phieu": "Mã phiếu",
            "ten_kh": "Tên khách hàng",
            "sdt": "Số điện thoại",
            "ngay_gio": "Ngày giờ đặt",
            "so_khach": "Số khách",
            "trang_thai": "Trạng thái"
        }

        widths = {
            "ma_phieu": 100,
            "ten_kh": 180,
            "sdt": 120,
            "ngay_gio": 150,
            "so_khach": 90,
            "trang_thai": 150
        }

        for c in cot:
            tree.heading(c, text=headers[c])
            tree.column(
                c,
                width=widths[c],
                anchor="center"
            )

        tree.pack(
            fill=tk.BOTH,
            expand=True,
            pady=5
        )

        phieu_theo_iid = {}

        for i, p in enumerate(ds_phieu):
            kh = self._gia_tri_phieu(
                p, "khach_hang", None
            )

            ten = self._gia_tri_phieu(kh, "ten_kh", "")
            sdt = self._gia_tri_phieu(kh, "sdt", "")

            ngay = self._gia_tri_phieu(p, "ngay_dat", "")
            gio = self._gia_tri_phieu(p, "gio_dat", "")
            so_khach = self._gia_tri_phieu(p, "so_khach", "")

            ma = self._gia_tri_phieu(p, "ma_phieu", "")
            trang_thai = self._ten_hien_thi_trang_thai(p)

            iid = f"ban_{ma_ban}_{i}"

            tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(
                    ma,
                    ten,
                    sdt,
                    f"{ngay} {gio}",
                    so_khach,
                    trang_thai
                )
            )

            phieu_theo_iid[iid] = p

        def xem_chi_tiet(event=None):
            selected = tree.selection()

            if not selected:
                messagebox.showwarning(
                    "Chưa chọn phiếu",
                    "Vui lòng chọn phiếu cần xem.",
                    parent=win
                )
                return

            phieu = phieu_theo_iid.get(selected[0])

            if phieu:
                self._mo_popup_chi_tiet_phieu_day_du(
                    phieu,
                    parent=win
                )

        tree.bind("<Double-1>", xem_chi_tiet)

        nut = tk.Frame(khung)
        nut.pack(fill=tk.X, pady=(8, 0))

        ttk.Button(
            nut,
            text="Xem chi tiết phiếu",
            command=xem_chi_tiet
        ).pack(side=tk.LEFT)

        ttk.Button(
            nut,
            text="Đóng",
            command=win.destroy
        ).pack(side=tk.RIGHT)

        if not ds_phieu:
            tk.Label(
                khung,
                text=f"Bàn {ma_ban} hiện chưa có phiếu đặt.",
                fg="#DC2626",
                font=("Segoe UI", 10)
            ).pack(anchor="w", pady=5)


    def _mo_popup_chi_tiet_phieu_day_du(self, phieu, parent=None):
        win = tk.Toplevel(parent or self)
        win.title(
            f"Chi tiết phiếu {self._gia_tri_phieu(phieu, 'ma_phieu', '')}"
        )
        win.geometry("700x570")
        win.transient(parent or self)

        khung = tk.Frame(win, padx=18, pady=15)
        khung.pack(fill=tk.BOTH, expand=True)

        ma = self._gia_tri_phieu(phieu, "ma_phieu", "")
        kh = self._gia_tri_phieu(phieu, "khach_hang", None)
        ban = self._gia_tri_phieu(phieu, "ban", None)

        ten = self._gia_tri_phieu(kh, "ten_kh", "")
        sdt = self._gia_tri_phieu(kh, "sdt", "")
        email = self._gia_tri_phieu(kh, "email", "")

        ma_ban = self._gia_tri_phieu(ban, "ma_ban", "")
        ngay = self._gia_tri_phieu(phieu, "ngay_dat", "")
        gio = self._gia_tri_phieu(phieu, "gio_dat", "")
        so_khach = self._gia_tri_phieu(phieu, "so_khach", "")

        tien_coc = float(
            self._gia_tri_phieu(phieu, "tien_coc", 0) or 0
        )

        trang_thai = self._ten_hien_thi_trang_thai(phieu)

        tk.Label(
            khung,
            text=f"CHI TIẾT PHIẾU ĐẶT BÀN {ma}",
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", pady=(0, 12))

        thong_tin = [
            ("Mã phiếu", ma),
            ("Trạng thái", trang_thai),
            ("Tên khách hàng", ten),
            ("Số điện thoại", sdt),
            ("Email", email),
            ("Bàn chính", ma_ban),
            ("Ngày đặt", ngay),
            ("Giờ đặt", gio),
            ("Số khách", so_khach),
            ("Tiền cọc", f"{tien_coc:,.0f} VNĐ"),
            (
                "Nguồn khách",
                self._gia_tri_phieu(phieu, "nguon_khach", "")
            ),
            (
                "Phương thức thanh toán",
                self._gia_tri_phieu(phieu, "phuong_thuc_tt", "")
            )
        ]

        for nhan, gia_tri in thong_tin:
            dong = tk.Frame(khung)
            dong.pack(fill=tk.X, pady=3)

            tk.Label(
                dong,
                text=f"{nhan}:",
                width=24,
                anchor="w",
                font=("Segoe UI", 10, "bold")
            ).pack(side=tk.LEFT)

            tk.Label(
                dong,
                text=str(gia_tri),
                anchor="w",
                font=("Segoe UI", 10)
            ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(
            khung,
            text="MÓN ĂN ĐẶT TRƯỚC",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", pady=(15, 6))

        cot = ("ten_mon", "so_luong", "don_gia", "thanh_tien")

        tree_mon = ttk.Treeview(
            khung,
            columns=cot,
            show="headings",
            height=7
        )

        tree_mon.heading("ten_mon", text="Tên món")
        tree_mon.heading("so_luong", text="Số lượng")
        tree_mon.heading("don_gia", text="Đơn giá")
        tree_mon.heading("thanh_tien", text="Thành tiền")

        tree_mon.column("ten_mon", width=260)
        tree_mon.column("so_luong", width=90, anchor="center")
        tree_mon.column("don_gia", width=130, anchor="center")
        tree_mon.column("thanh_tien", width=140, anchor="center")

        tree_mon.pack(fill=tk.BOTH, expand=True)

        ds_mon = self._gia_tri_phieu(
            phieu, "ds_mon_dat", []
        ) or []

        for mon in ds_mon:
            ten_mon = self._gia_tri_phieu(mon, "ten_mon", "")
            so_luong = self._gia_tri_phieu(mon, "so_luong", 1)
            don_gia = float(
                self._gia_tri_phieu(mon, "don_gia", 0) or 0
            )
            thanh_tien = float(
                self._gia_tri_phieu(
                    mon, "thanh_tien", don_gia * so_luong
                ) or 0
            )

            tree_mon.insert(
                "",
                tk.END,
                values=(
                    ten_mon,
                    so_luong,
                    f"{don_gia:,.0f}đ",
                    f"{thanh_tien:,.0f}đ"
                )
            )

        if not ds_mon:
            tree_mon.insert(
                "",
                tk.END,
                values=("Chưa đặt món trước", "", "", "")
            )

        ttk.Button(
            khung,
            text="Đóng",
            command=win.destroy
        ).pack(anchor="e", pady=(10, 0))


    def mo_checkin_theo_ban(self, ma_ban):
        self._chon_tab("da_dat")

        for iid, p in self._phieu_theo_iid.items():
            if (
                self._phieu_thuoc_ban(p, ma_ban)
                and self._phan_loai_tab(p) == "da_dat"
            ):
                if self.tree.exists(iid):
                    self.tree.selection_set(iid)
                    self.tree.focus(iid)
                    self.tree.see(iid)
                    self._check_in()
                    return

        messagebox.showwarning(
            "Không tìm thấy phiếu",
            f"Không tìm thấy phiếu Đã đặt hợp lệ cho bàn {ma_ban}.",
            parent=self
        )
=======
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta
import uuid
import hashlib

from services.validator import (
    kiem_tra_sdt,
    kiem_tra_email,
    kiem_tra_ngay_gio
)
from services.crawl_menu_service import lay_danh_sach_thuc_don


from services.quan_ly import TRE_CANH_BAO_PHUT, TRE_NO_SHOW_PHUT


class DatBanGUI(tk.Frame):
    """Giao diện quản lý đặt bàn hoàn chỉnh theo đặc tả."""

    TABS = [
        ("cho_coc", "Chờ cọc"),
        ("da_dat", "Đã đặt"),
        ("dang_phuc_vu", "Đang phục vụ"),
        ("hoan_thanh", "Hoàn thành"),
        ("huy_noshow", "Đã hủy / No-show"),
    ]

    def __init__(self, parent, quan_ly, nguoi_dung=None):
        super().__init__(parent, bg="#F8FAFC")

        self.quan_ly = quan_ly
        self.nguoi_dung = nguoi_dung

        self.ban_duoc_chon_tu_so_do = None
        self.filter_mode = "all"
        self.from_date_str = ""
        self.to_date_str = ""
        self.current_tab_key = "cho_coc"
        self.highlighted_ma_phieu = None
        self._highlight_after_id = None
        self._tick_after_id = None
        self._phieu_theo_iid = {}

        try:
            self.ds_thuc_don = (
                lay_danh_sach_thuc_don() or []
                if callable(lay_danh_sach_thuc_don)
                else []
            )
        except Exception as e:
            print(f"Lỗi nạp thực đơn: {e}")
            self.ds_thuc_don = []

        self._tao_giao_dien()
        self._lam_moi_tat_ca()
        self._bat_dau_vong_lap_thoi_gian()

    def destroy(self):
        if self._tick_after_id:
            try:
                self.after_cancel(self._tick_after_id)
            except Exception:
                pass
        if self._highlight_after_id:
            try:
                self.after_cancel(self._highlight_after_id)
            except Exception:
                pass
        super().destroy()

    # ==================================================
    # CHUẨN HÓA TRẠNG THÁI & LỌC DỮ LIỆU
    # ==================================================

    def _lay_trang_thai_raw(self, phieu):
        return str(
            getattr(phieu, "trang_thai_phieu", getattr(phieu, "trang_thai", "")) or ""
        ).strip()

    def _phan_loai_tab(self, phieu):
        tt = self._lay_trang_thai_raw(phieu).lower()
        da_tt = bool(getattr(phieu, "da_thanh_toan", False))

        if da_tt or tt in ("da thanh toan", "hoan tat", "hoàn thành"):
            return "hoan_thanh"
        if tt in (
            "da huy", "đã hủy", "bung keo", "no-show",
            "no show", "huy/no-show", "đã hủy / no-show"
        ):
            return "huy_noshow"
        if tt in ("dang phuc vu", "đang phục vụ"):
            return "dang_phuc_vu"
        if tt in ("cho coc", "chờ cọc"):
            return "cho_coc"
        return "da_dat"

    def _ten_hien_thi_trang_thai(self, phieu):
        key = self._phan_loai_tab(phieu)
        mapping = {
            "cho_coc": "Chờ cọc",
            "da_dat": "Đã đặt",
            "dang_phuc_vu": "Đang phục vụ",
            "hoan_thanh": "Hoàn thành",
            "huy_noshow": "Đã hủy / No-show",
        }
        return mapping.get(key, self._lay_trang_thai_raw(phieu))

    def _parse_ngay_ddmmyyyy(self, s):
        try:
            return datetime.strptime(str(s).strip(), "%d/%m/%Y").date()
        except Exception:
            return None

    def _phieu_khop_bo_loc_ngay(self, phieu):
        if self.filter_mode == "all":
            return True

        ngay_p = self._parse_ngay_ddmmyyyy(getattr(phieu, "ngay_dat", ""))
        if not ngay_p:
            return False

        today = datetime.now().date()
        if self.filter_mode == "today":
            return ngay_p == today
        if self.filter_mode == "tomorrow":
            return ngay_p == (today + timedelta(days=1))
        if self.filter_mode == "range":
            d_from = self._parse_ngay_ddmmyyyy(self.from_date_str)
            d_to = self._parse_ngay_ddmmyyyy(self.to_date_str)
            if d_from and ngay_p < d_from:
                return False
            if d_to and ngay_p > d_to:
                return False
            return True
        return True

    def _tong_tien_mon_phieu(self, phieu):
        ds = getattr(phieu, "ds_mon_dat", []) or []
        tong = 0.0
        for m in ds:
            if isinstance(m, dict):
                sl = float(m.get("so_luong", 1) or 1)
                gia = float(m.get("don_gia", m.get("gia", 0)) or 0)
                tt = m.get("thanh_tien")
                tong += float(tt) if tt is not None else (sl * gia)
        return tong

    # ==================================================
    # 1. HEADER & FILTER BAR
    # ==================================================

    def _tao_giao_dien(self):
        header_bar = tk.Frame(self, bg="#FFFFFF", bd=1, relief="solid", padx=14, pady=10)
        header_bar.pack(fill=tk.X, padx=12, pady=(10, 6))

        hang1 = tk.Frame(header_bar, bg="#FFFFFF")
        hang1.pack(fill=tk.X)
        hang2 = tk.Frame(header_bar, bg="#FFFFFF")
        hang2.pack(fill=tk.X, pady=(8, 0))

        tk.Label(
            hang1,
            text="QUẢN LÝ ĐẶT BÀN",
            font=("Segoe UI", 16, "bold"),
            bg="#FFFFFF",
            fg="#0F172A"
        ).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Button(
            hang1,
            text="🔍 Tìm kiếm nhanh",
            command=self._mo_popup_tim_kiem_nhanh
        ).pack(side=tk.LEFT, padx=4)

        filter_box = tk.Frame(hang2, bg="#F1F5F9", padx=8, pady=4)
        filter_box.pack(side=tk.LEFT, padx=(0, 8))

        tk.Label(
            filter_box, text="Ngày:", bg="#F1F5F9", font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            filter_box, text="Tất cả", command=lambda: self._dat_bo_loc_ngay("all")
        ).pack(side=tk.LEFT, padx=2)
        ttk.Button(
            filter_box, text="Hôm nay", command=lambda: self._dat_bo_loc_ngay("today")
        ).pack(side=tk.LEFT, padx=2)
        ttk.Button(
            filter_box, text="Ngày mai", command=lambda: self._dat_bo_loc_ngay("tomorrow")
        ).pack(side=tk.LEFT, padx=2)

        tk.Label(filter_box, text="Từ:", bg="#F1F5F9", font=("Segoe UI", 9)).pack(
            side=tk.LEFT, padx=(6, 2)
        )
        self.entry_tu_ngay = ttk.Entry(filter_box, width=10)
        self.entry_tu_ngay.pack(side=tk.LEFT)

        tk.Label(filter_box, text="Đến:", bg="#F1F5F9", font=("Segoe UI", 9)).pack(
            side=tk.LEFT, padx=(4, 2)
        )
        self.entry_den_ngay = ttk.Entry(filter_box, width=10)
        self.entry_den_ngay.pack(side=tk.LEFT)

        ttk.Button(
            filter_box, text="Lọc", command=self._ap_dung_khoang_ngay
        ).pack(side=tk.LEFT, padx=4)

        self.lbl_bo_loc_hien_tai = tk.Label(
            hang2,
            text="[Đang xem: Tất cả ngày]",
            bg="#FFFFFF",
            fg="#475569",
            font=("Segoe UI", 9, "italic")
        )
        self.lbl_bo_loc_hien_tai.pack(side=tk.LEFT, padx=4)

        tk.Button(
            hang1,
            text="+ Tạo phiếu đặt mới",
            font=("Segoe UI", 10, "bold"),
            bg="#2563EB",
            fg="white",
            relief=tk.FLAT,
            padx=12,
            pady=5,
            cursor="hand2",
            command=self._mo_popup_tao_phieu_buoc_1
        ).pack(side=tk.RIGHT)

        # Khu vực cảnh báo & đếm ngược
        alert_container = tk.Frame(self, bg="#F8FAFC")
        alert_container.pack(fill=tk.X, padx=12, pady=4)

        left_alert = tk.LabelFrame(
            alert_container,
            text="⏳ Đếm ngược giữ chỗ Chờ cọc (20 phút)",
            font=("Segoe UI", 9, "bold"),
            bg="#FFFBEB",
            fg="#92400E",
            padx=8,
            pady=6
        )
        left_alert.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

        self.countdown_frame = tk.Frame(left_alert, bg="#FFFBEB")
        self.countdown_frame.pack(fill=tk.BOTH, expand=True)

        right_alert = tk.LabelFrame(
            alert_container,
            text="⚠️ Cảnh báo khách trễ hẹn (15–30 phút)",
            font=("Segoe UI", 9, "bold"),
            bg="#FEF2F2",
            fg="#991B1B",
            padx=8,
            pady=6
        )
        right_alert.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))

        self.late_frame = tk.Frame(right_alert, bg="#FEF2F2")
        self.late_frame.pack(fill=tk.BOTH, expand=True)

        # Bảng danh sách phiếu đặt chia 5 tab
        center_box = tk.Frame(self, bg="#FFFFFF", bd=1, relief="solid", padx=8, pady=8)
        center_box.pack(fill=tk.BOTH, expand=True, padx=12, pady=(4, 10))

        self.tab_buttons = {}
        tab_bar = tk.Frame(center_box, bg="#F1F5F9", padx=4, pady=4)
        tab_bar.pack(fill=tk.X, pady=(0, 6))

        for key, label in self.TABS:
            btn = tk.Button(
                tab_bar,
                text=label,
                font=("Segoe UI", 9, "bold"),
                relief=tk.FLAT,
                padx=10,
                pady=5,
                cursor="hand2",
                command=lambda k=key: self._chon_tab(k)
            )
            btn.pack(side=tk.LEFT, padx=3)
            self.tab_buttons[key] = (btn, label)

        ttk.Button(
            tab_bar,
            text="↻ Làm mới",
            command=self._lam_moi_tat_ca
        ).pack(side=tk.RIGHT, padx=4)

        cols = (
            "ma_phieu", "khach_hang", "ban_an",
            "mon_dat", "thoi_gian", "so_khach", "tien_coc"
        )
        self.tree = ttk.Treeview(center_box, columns=cols, show="headings", height=11)

        headers = {
            "ma_phieu": "Mã phiếu",
            "khach_hang": "Khách hàng",
            "ban_an": "Bàn ăn",
            "mon_dat": "Món đã đặt",
            "thoi_gian": "Thời gian hẹn",
            "so_khach": "Số khách",
            "tien_coc": "Tiền cọc",
        }
        widths = {
            "ma_phieu": 95,
            "khach_hang": 210,
            "ban_an": 125,
            "mon_dat": 175,
            "thoi_gian": 140,
            "so_khach": 85,
            "tien_coc": 120,
        }

        for c in cols:
            self.tree.heading(c, text=headers[c])
            self.tree.column(c, width=widths[c], anchor="center")

        self.tree.tag_configure("highlight", background="#FEF08A", foreground="#0F172A")
        self.tree.bind("<ButtonRelease-1>", self._xu_ly_click_bang)

        sb = ttk.Scrollbar(center_box, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.action_bar = tk.Frame(self, bg="#E2E8F0", padx=12, pady=8)
        self.action_bar.pack(fill=tk.X, padx=12, pady=(0, 10))
        self._render_action_bar()

    def _dat_bo_loc_ngay(self, mode):
        self.filter_mode = mode
        labels = {
            "all": "[Đang xem: Tất cả ngày]",
            "today": f"[Đang xem: Hôm nay ({datetime.now().strftime('%d/%m/%Y')})]",
            "tomorrow": f"[Đang xem: Ngày mai ({(datetime.now() + timedelta(days=1)).strftime('%d/%m/%Y')})]",
        }
        self.lbl_bo_loc_hien_tai.config(
            text=labels.get(mode, "[Đang xem: Tất cả ngày]")
        )
        self._nap_bang_phieu()

    def _ap_dung_khoang_ngay(self):
        tu_s = self.entry_tu_ngay.get().strip()
        den_s = self.entry_den_ngay.get().strip()
        d1 = self._parse_ngay_ddmmyyyy(tu_s) if tu_s else None
        d2 = self._parse_ngay_ddmmyyyy(den_s) if den_s else None

        if tu_s and not d1:
            messagebox.showwarning(
                "Ngày không hợp lệ",
                "Vui lòng nhập 'Từ ngày' đúng định dạng DD/MM/YYYY.",
                parent=self
            )
            return
        if den_s and not d2:
            messagebox.showwarning(
                "Ngày không hợp lệ",
                "Vui lòng nhập 'Đến ngày' đúng định dạng DD/MM/YYYY.",
                parent=self
            )
            return
        if d1 and d2 and d1 > d2:
            messagebox.showwarning(
                "Khoảng ngày sai",
                "'Từ ngày' không được lớn hơn 'Đến ngày'.",
                parent=self
            )
            return

        self.filter_mode = "range"
        self.from_date_str = tu_s
        self.to_date_str = den_s
        self.lbl_bo_loc_hien_tai.config(
            text=f"[Đang xem: {tu_s or '...'} – {den_s or '...'}]"
        )
        self._nap_bang_phieu()

    def _mo_popup_tim_kiem_nhanh(self):
        win = tk.Toplevel(self)
        win.title("Tìm kiếm nhanh phiếu đặt")
        win.geometry("760x440")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        top = tk.Frame(win, padx=12, pady=10, bg="#F8FAFC")
        top.pack(fill=tk.X)

        tk.Label(
            top,
            text="Từ khóa (Mã phiếu / SĐT / 4 số cuối / Tên KH):",
            bg="#F8FAFC",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT)
        var_kw = tk.StringVar()
        ent = ttk.Entry(top, textvariable=var_kw, width=34)
        ent.pack(side=tk.LEFT, padx=8)
        ent.focus_set()

        cols = ("ma", "ngay_gio", "ho_ten", "sdt", "trang_thai")
        tv = ttk.Treeview(win, columns=cols, show="headings", height=14)
        for c, title, w in [
            ("ma", "Mã phiếu", 100),
            ("ngay_gio", "Ngày giờ đặt", 150),
            ("ho_ten", "Họ tên", 190),
            ("sdt", "SĐT khách", 130),
            ("trang_thai", "Trạng thái", 150),
        ]:
            tv.heading(c, text=title)
            tv.column(c, width=w, anchor="center")
        tv.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)

        def cap_nhat_ket_qua(*_):
            kw = var_kw.get().strip().lower()
            for item in tv.get_children():
                tv.delete(item)
            for p in getattr(self.quan_ly, "ds_phieu", []):
                ma = str(getattr(p, "ma_phieu", ""))
                ten = str(getattr(p.khach_hang, "ten_kh", ""))
                sdt = str(getattr(p.khach_hang, "sdt", ""))
                tt_hien_thi = self._ten_hien_thi_trang_thai(p)
                ngay_gio = f"{getattr(p, 'ngay_dat', '')} {getattr(p, 'gio_dat', '')}".strip()

                khop = True
                if kw:
                    khop = (
                        kw in ma.lower()
                        or kw in ten.lower()
                        or kw in sdt.lower()
                        or (len(kw) <= 4 and sdt.endswith(kw))
                    )
                if khop:
                    tv.insert(
                        "", tk.END, iid=ma,
                        values=(ma, ngay_gio, ten, sdt, tt_hien_thi)
                    )

        def chon_phieu_ket_qua(_=None):
            sel = tv.selection()
            if not sel:
                return
            ma_chon = sel[0]
            phieu = self.quan_ly.tim_phieu_theo_ma(ma_chon)
            if not phieu:
                return
            tab_target = self._phan_loai_tab(phieu)
            win.destroy()
            self._chon_tab(tab_target)
            self._highlight_phieu(ma_chon)

        var_kw.trace_add("write", cap_nhat_ket_qua)
        tv.bind("<Double-1>", chon_phieu_ket_qua)
        ttk.Button(win, text="Chọn phiếu này", command=chon_phieu_ket_qua).pack(
            pady=(0, 10)
        )
        cap_nhat_ket_qua()

    def _highlight_phieu(self, ma_phieu):
        ma_str = str(ma_phieu)

        def tim_iid():
            for iid, p in self._phieu_theo_iid.items():
                if str(getattr(p, "ma_phieu", "")) == ma_str:
                    return iid
            return None

        iid = tim_iid()
        if iid is None and self.filter_mode != "all":
            # Phiếu bị bộ lọc ngày che mất: bỏ lọc để hiển thị được
            self.filter_mode = "all"
            self._nap_bang_phieu()
            iid = tim_iid()
        if iid is None or not self.tree.exists(iid):
            return
        self.tree.selection_set(iid)
        self.tree.focus(iid)
        self.tree.see(iid)
        self.highlighted_ma_phieu = ma_str
        self.tree.item(iid, tags=("highlight",))

        if self._highlight_after_id:
            try:
                self.after_cancel(self._highlight_after_id)
            except Exception:
                pass

        def clear_hl():
            if self.tree.exists(iid):
                self.tree.item(iid, tags=())
            self.highlighted_ma_phieu = None

        self._highlight_after_id = self.after(4000, clear_hl)

    # ==================================================
    # 2. LUỒNG POP-UP TẠO PHIẾU ĐẶT MỚI (3 BƯỚC)
    # ==================================================

    def _mo_popup_tao_phieu_buoc_1(self, draft=None):
        if draft is None:
            draft = {
                "sdt": "",
                "ten_kh": "",
                "email": "",
                "so_khach": 2,
                "ngay": datetime.now().strftime("%d/%m/%Y"),
                "gio": "18:00",
                "ma_ban": self.ban_duoc_chon_tu_so_do,
                "ds_mon": [],
            }

        win = tk.Toplevel(self)
        win.title("Tạo phiếu đặt mới - Bước 1/3: Thông tin đặt chỗ & Khách hàng")
        win.geometry("560x480")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        frame = tk.Frame(win, padx=16, pady=12, bg="#FFFFFF")
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            frame,
            text="BƯỚC 1/3: THÔNG TIN ĐẶT CHỖ & KHÁCH HÀNG",
            font=("Segoe UI", 12, "bold"),
            bg="#FFFFFF",
            fg="#1E3A8A"
        ).pack(anchor="w", pady=(0, 8))

        lbl_warning = tk.Label(
            frame,
            text="",
            bg="#FEF2F2",
            fg="#DC2626",
            font=("Segoe UI", 9, "bold"),
            wraplength=510,
            justify=tk.LEFT
        )
        lbl_warning.pack(fill=tk.X, pady=(0, 6))

        form = tk.Frame(frame, bg="#FFFFFF")
        form.pack(fill=tk.X)

        def add_row(r, label_txt, init_val=""):
            tk.Label(
                form, text=label_txt, bg="#FFFFFF",
                font=("Segoe UI", 9, "bold"), anchor="w"
            ).grid(row=r, column=0, sticky="w", pady=4, padx=(0, 8))
            var = tk.StringVar(value=str(init_val))
            ent = ttk.Entry(form, textvariable=var, width=36)
            ent.grid(row=r, column=1, sticky="ew", pady=4)
            return var, ent

        var_sdt, _ = add_row(0, "Số điện thoại (* 10 số):", draft.get("sdt", ""))
        var_ten, _ = add_row(1, "Họ tên khách hàng (*):", draft.get("ten_kh", ""))
        var_email, _ = add_row(2, "Email (không bắt buộc):", draft.get("email", ""))
        var_so_khach, _ = add_row(3, "Số người đi:", draft.get("so_khach", 2))
        var_ngay, _ = add_row(4, "Ngày đặt (DD/MM/YYYY):", draft.get("ngay", ""))
        var_gio, _ = add_row(5, "Giờ đặt (HH:MM):", draft.get("gio", "18:00"))

        tk.Label(
            frame,
            text="Gợi ý khách hàng cũ (bấm chọn để tự điền):",
            bg="#FFFFFF",
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", pady=(8, 2))
        listbox_kh = tk.Listbox(frame, height=5)
        listbox_kh.pack(fill=tk.X)

        def kiem_tra_no_show_khach(sdt_val, ten_val=""):
            kh = self.quan_ly.tim_khach_theo_sdt(sdt_val.strip()) if sdt_val.strip() else None
            if not kh and ten_val.strip():
                for k in getattr(self.quan_ly, "ds_khach", []):
                    if (
                        ten_val.strip().lower() in str(getattr(k, "ten_kh", "")).lower()
                        and getattr(k, "no_show_flag", False)
                    ):
                        kh = k
                        break
            if kh and getattr(kh, "no_show_flag", False):
                lbl_warning.config(
                    text=f"⚠️ CẢNH BÁO: Khách hàng '{kh.ten_kh}' ({kh.sdt}) có cờ NO-SHOW (bùng kèo) — hệ thống sẽ yêu cầu đặt cọc!"
                )
            else:
                lbl_warning.config(text="")

        def cap_nhat_goi_y(*_):
            q_sdt = var_sdt.get().strip().lower()
            q_ten = var_ten.get().strip().lower()
            listbox_kh.delete(0, tk.END)
            for k in getattr(self.quan_ly, "ds_khach", []):
                k_ten = str(getattr(k, "ten_kh", ""))
                k_sdt = str(getattr(k, "sdt", ""))
                if (
                    (not q_sdt and not q_ten)
                    or (q_sdt and q_sdt in k_sdt.lower())
                    or (q_ten and q_ten in k_ten.lower())
                ):
                    flag_txt = " [NO-SHOW]" if getattr(k, "no_show_flag", False) else ""
                    listbox_kh.insert(tk.END, f"{k_ten} - {k_sdt}{flag_txt}")
            kiem_tra_no_show_khach(var_sdt.get(), var_ten.get())

        def chon_khach_goi_y(_=None):
            sel = listbox_kh.curselection()
            if not sel:
                return
            dong = listbox_kh.get(sel[0])
            parts = dong.replace(" [NO-SHOW]", "").rsplit(" - ", 1)
            if len(parts) == 2:
                _, sdt_ch = parts[0].strip(), parts[1].strip()
                kh = self.quan_ly.tim_khach_theo_sdt(sdt_ch)
                if kh:
                    var_sdt.set(str(kh.sdt))
                    var_ten.set(str(kh.ten_kh))
                    var_email.set(str(getattr(kh, "email", "") or ""))
                    kiem_tra_no_show_khach(str(kh.sdt), str(kh.ten_kh))

        var_sdt.trace_add("write", cap_nhat_goi_y)
        var_ten.trace_add("write", cap_nhat_goi_y)
        listbox_kh.bind("<<ListboxSelect>>", chon_khach_goi_y)
        cap_nhat_goi_y()

        def thu_thap_va_validate():
            sdt = var_sdt.get().strip()
            ten = var_ten.get().strip()
            email = var_email.get().strip()
            ngay = var_ngay.get().strip()
            gio = var_gio.get().strip()

            if not ten:
                messagebox.showwarning(
                    "Thiếu thông tin", "Vui lòng nhập Họ tên khách hàng.", parent=win
                )
                return None

            ok_sdt, msg_sdt = kiem_tra_sdt(sdt)
            digits_only = "".join(ch for ch in sdt if ch.isdigit())
            if not ok_sdt or len(digits_only) != 10:
                messagebox.showerror(
                    "Số điện thoại",
                    msg_sdt or "Số điện thoại phải gồm đúng 10 chữ số.",
                    parent=win
                )
                return None

            ok_mail, msg_mail = kiem_tra_email(email, cho_phep_trong=True)
            if not ok_mail:
                messagebox.showerror("Email", msg_mail, parent=win)
                return None

            ok_dt, msg_dt = kiem_tra_ngay_gio(f"{ngay} {gio}")
            if not ok_dt:
                messagebox.showerror("Ngày giờ", msg_dt, parent=win)
                return None

            try:
                so_khach = int(var_so_khach.get().strip())
                if so_khach <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Số khách", "Số người đi phải là số nguyên dương.", parent=win
                )
                return None

            draft.update({
                "sdt": sdt,
                "ten_kh": ten,
                "email": email,
                "so_khach": so_khach,
                "ngay": ngay,
                "gio": gio,
            })
            return draft

        def sang_buoc_2():
            data = thu_thap_va_validate()
            if data:
                win.destroy()
                self._mo_popup_chon_ban_buoc_2(data)

        def sang_buoc_3():
            data = thu_thap_va_validate()
            if data:
                win.destroy()
                self._mo_popup_thuc_don_buoc_3(data)

        nav = tk.Frame(frame, bg="#FFFFFF")
        nav.pack(fill=tk.X, side=tk.BOTTOM, pady=(10, 0))
        ttk.Button(nav, text="Chọn bàn →", command=sang_buoc_2).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        ttk.Button(nav, text="Chọn món trước →", command=sang_buoc_3).pack(
            side=tk.LEFT
        )
        ttk.Button(nav, text="Hủy", command=win.destroy).pack(side=tk.RIGHT)

    def _lay_ds_ban_trong_phu_hop(self, ngay_str, gio_str, so_khach):
        ket_qua = []
        for b in getattr(self.quan_ly, "ds_ban", []):
            tt_ban = str(getattr(b, "trang_thai", "")).strip()
            if tt_ban in ("Bao tri", "Bảo trì"):
                continue
            if int(getattr(b, "so_ghe", 0) or 0) < int(so_khach):
                continue
            try:
                trung = self.quan_ly.kiem_tra_trung_lich(
                    b.ma_ban, ngay_str, gio_str
                )
            except Exception:
                trung = False
            if not trung:
                ket_qua.append(b)
        return ket_qua

    def _loai_ban_label(self, ban):
        loai = getattr(ban, "loai_ban", "")
        khu = getattr(ban, "khu_vuc", "")
        if (
            loai in ("BanVIP", "VIP")
            or ban.__class__.__name__ == "BanVIP"
            or khu == "Phòng VIP"
        ):
            return "Bàn VIP"
        return "Bàn Thường"

    def _mo_popup_chon_ban_buoc_2(self, draft):
        win = tk.Toplevel(self)
        win.title("Tạo phiếu đặt mới - Bước 2/3: Đề xuất & Chọn bàn trống")
        win.geometry("680x440")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        frame = tk.Frame(win, padx=16, pady=12, bg="#FFFFFF")
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            frame,
            text=f"BƯỚC 2/3: BÀN TRỐNG PHÙ HỢP ({draft['ngay']} {draft['gio']} - {draft['so_khach']} khách)",
            font=("Segoe UI", 11, "bold"),
            bg="#FFFFFF",
            fg="#1E3A8A"
        ).pack(anchor="w", pady=(0, 8))

        ds_ban = self._lay_ds_ban_trong_phu_hop(
            draft["ngay"], draft["gio"], draft["so_khach"]
        )

        cols = ("ma_ban", "loai", "so_ghe", "khu_vuc", "gia")
        tv = ttk.Treeview(frame, columns=cols, show="headings", height=11)
        for c, title, w in [
            ("ma_ban", "Mã bàn", 100),
            ("loai", "Loại bàn", 130),
            ("so_ghe", "Số ghế", 90),
            ("khu_vuc", "Khu vực", 150),
            ("gia", "Phụ phí phòng", 150),
        ]:
            tv.heading(c, text=title)
            tv.column(c, width=w, anchor="center")
        tv.pack(fill=tk.BOTH, expand=True)

        chon_san_iid = None
        for b in ds_ban:
            gia = float(getattr(b, "phu_phi", 0) or 0)
            iid = str(b.ma_ban)
            tv.insert("", tk.END, iid=iid, values=(
                iid,
                self._loai_ban_label(b),
                getattr(b, "so_ghe", 0),
                getattr(b, "khu_vuc", ""),
                f"{gia:,.0f}đ"
            ))
            if draft.get("ma_ban") and str(draft.get("ma_ban")) == iid:
                chon_san_iid = iid

        if chon_san_iid and tv.exists(chon_san_iid):
            tv.selection_set(chon_san_iid)
            tv.focus(chon_san_iid)
        elif ds_ban:
            first_iid = str(ds_ban[0].ma_ban)
            tv.selection_set(first_iid)
            tv.focus(first_iid)

        def lay_ma_ban_chon():
            sel = tv.selection()
            if not sel:
                messagebox.showwarning(
                    "Chưa chọn bàn",
                    "Vui lòng chọn một bàn trống trong danh sách.",
                    parent=win
                )
                return None
            return sel[0]

        def quay_lai_buoc_1():
            sel = tv.selection()
            if sel:
                draft["ma_ban"] = sel[0]
            win.destroy()
            self._mo_popup_tao_phieu_buoc_1(draft)

        def sang_buoc_3():
            ma_b = lay_ma_ban_chon()
            if not ma_b:
                return
            draft["ma_ban"] = ma_b
            win.destroy()
            self._mo_popup_thuc_don_buoc_3(draft)

        def hoan_tat_ngay():
            ma_b = lay_ma_ban_chon()
            if not ma_b:
                return
            draft["ma_ban"] = ma_b
            win.destroy()
            self._thuc_hien_tao_phieu(draft)

        nav = tk.Frame(frame, bg="#FFFFFF")
        nav.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(nav, text="← Quay lại", command=quay_lai_buoc_1).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(nav, text="Đặt món trước →", command=sang_buoc_3).pack(
            side=tk.LEFT, padx=6
        )
        tk.Button(
            nav,
            text="Hoàn tất đặt bàn ngay",
            font=("Segoe UI", 9, "bold"),
            bg="#16A34A",
            fg="white",
            relief=tk.FLAT,
            padx=12,
            pady=4,
            cursor="hand2",
            command=hoan_tat_ngay
        ).pack(side=tk.RIGHT)

    def _mo_popup_thuc_don_buoc_3(self, draft):
        win = tk.Toplevel(self)
        win.title("Tạo phiếu đặt mới - Bước 3/3: Thực đơn & Giỏ hàng đặt trước")
        win.geometry("760x520")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        gio_hang = [dict(m) for m in (draft.get("ds_mon") or [])]

        main_f = tk.Frame(win, padx=14, pady=10, bg="#FFFFFF")
        main_f.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            main_f,
            text="BƯỚC 3/3: CHỌN MÓN ĂN ĐẶT TRƯỚC",
            font=("Segoe UI", 12, "bold"),
            bg="#FFFFFF",
            fg="#1E3A8A"
        ).pack(anchor="w", pady=(0, 8))

        pick_row = tk.Frame(main_f, bg="#FFFFFF")
        pick_row.pack(fill=tk.X, pady=(0, 6))

        values_mon = [
            f"{m.get('ma_mon', '')} - {m.get('ten_mon', '')} ({float(m.get('don_gia', 0)):,.0f}đ)"
            for m in self.ds_thuc_don
        ]
        combo_mon = ttk.Combobox(pick_row, values=values_mon, state="readonly", width=46)
        combo_mon.pack(side=tk.LEFT, padx=(0, 6))
        if values_mon:
            combo_mon.current(0)

        tk.Label(pick_row, text="SL:", bg="#FFFFFF").pack(side=tk.LEFT)
        ent_sl = ttk.Entry(pick_row, width=6)
        ent_sl.insert(0, "1")
        ent_sl.pack(side=tk.LEFT, padx=4)

        cols = ("ma_mon", "ten_mon", "sl", "don_gia", "thanh_tien")
        tv_cart = ttk.Treeview(main_f, columns=cols, show="headings", height=10)
        for c, title, w in [
            ("ma_mon", "Mã món", 80),
            ("ten_mon", "Tên món", 260),
            ("sl", "Số lượng", 80),
            ("don_gia", "Đơn giá", 120),
            ("thanh_tien", "Thành tiền", 140),
        ]:
            tv_cart.heading(c, text=title)
            tv_cart.column(c, width=w, anchor="center")
        tv_cart.pack(fill=tk.BOTH, expand=True)

        cart_bar = tk.Frame(
            main_f, bg="#EFF6FF", bd=1, relief="solid", padx=12, pady=8, cursor="hand2"
        )
        cart_bar.pack(fill=tk.X, pady=(8, 6))
        lbl_cart = tk.Label(
            cart_bar, text="", bg="#EFF6FF", fg="#1E3A8A",
            font=("Segoe UI", 10, "bold"), cursor="hand2"
        )
        lbl_cart.pack(side=tk.LEFT)
        tk.Label(
            cart_bar,
            text="(Bấm vào thanh giỏ hàng để xem chi tiết & xác nhận)",
            bg="#EFF6FF",
            fg="#3B82F6",
            font=("Segoe UI", 9, "italic"),
            cursor="hand2"
        ).pack(side=tk.RIGHT)

        def refresh_cart():
            for item in tv_cart.get_children():
                tv_cart.delete(item)
            tong_sl = 0
            tam_tinh = 0.0
            for idx, m in enumerate(gio_hang):
                sl = int(m.get("so_luong", 1))
                gia = float(m.get("don_gia", 0))
                tt = sl * gia
                m["thanh_tien"] = tt
                tong_sl += sl
                tam_tinh += tt
                tv_cart.insert(
                    "", tk.END, iid=str(idx),
                    values=(m.get("ma_mon", ""), m.get("ten_mon", ""), sl, f"{gia:,.0f}đ", f"{tt:,.0f}đ")
                )
            lbl_cart.config(
                text=f"🛒 Giỏ hàng: {tong_sl} món  |  Tạm tính: {tam_tinh:,.0f}đ"
            )

        def them_mon():
            idx = combo_mon.current()
            if idx < 0 or idx >= len(self.ds_thuc_don):
                return
            try:
                sl = int(ent_sl.get().strip())
                if sl <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Số lượng", "Số lượng món phải là số nguyên dương.", parent=win
                )
                return
            mon = self.ds_thuc_don[idx]
            da_co = next(
                (x for x in gio_hang if x.get("ma_mon") == mon.get("ma_mon")), None
            )
            if da_co:
                da_co["so_luong"] = int(da_co.get("so_luong", 1)) + sl
            else:
                gio_hang.append({
                    "ma_mon": mon.get("ma_mon", ""),
                    "ten_mon": mon.get("ten_mon", ""),
                    "so_luong": sl,
                    "don_gia": float(mon.get("don_gia", 0)),
                    "thanh_tien": sl * float(mon.get("don_gia", 0)),
                })
            refresh_cart()

        def sua_sl_mon():
            sel = tv_cart.selection()
            if not sel:
                messagebox.showwarning(
                    "Chưa chọn món",
                    "Vui lòng chọn món trong giỏ để sửa số lượng.",
                    parent=win
                )
                return
            idx = int(sel[0])
            sl_moi = simpledialog.askinteger(
                "Sửa số lượng",
                "Nhập số lượng mới (0 để xóa):",
                initialvalue=gio_hang[idx]["so_luong"],
                minvalue=0,
                parent=win
            )
            if sl_moi is None:
                return
            if sl_moi == 0:
                gio_hang.pop(idx)
            else:
                gio_hang[idx]["so_luong"] = sl_moi
            refresh_cart()

        def xoa_mon():
            sel = tv_cart.selection()
            if not sel:
                return
            gio_hang.pop(int(sel[0]))
            refresh_cart()

        def mo_khung_xac_nhan_chi_tiet(_=None):
            draft["ds_mon"] = gio_hang
            pop = tk.Toplevel(win)
            pop.title("Xác nhận chi tiết món & tổng tiền")
            pop.geometry("460x380")
            pop.transient(win)
            pop.grab_set()

            pf = tk.Frame(pop, padx=14, pady=12, bg="#FFFFFF")
            pf.pack(fill=tk.BOTH, expand=True)
            tk.Label(
                pf,
                text="CHI TIẾT ĐƠN ĐẶT TRƯỚC",
                font=("Segoe UI", 12, "bold"),
                bg="#FFFFFF",
                fg="#0F172A"
            ).pack(anchor="w", pady=(0, 8))

            txt = tk.Text(pf, height=12, font=("Segoe UI", 9))
            txt.pack(fill=tk.BOTH, expand=True)

            ban_obj = (
                self.quan_ly.tim_ban_theo_ma(draft.get("ma_ban"))
                if draft.get("ma_ban") else None
            )
            gia_ban = (
                float(getattr(ban_obj, "phu_phi", 0) or 0)
            ) if ban_obj else 0.0
            tien_mon = sum(
                float(m.get("don_gia", 0)) * int(m.get("so_luong", 1))
                for m in gio_hang
            )

            lines = [
                f"Khách hàng: {draft['ten_kh']} - {draft['sdt']}",
                f"Thời gian: {draft['ngay']} {draft['gio']} | Số khách: {draft['so_khach']}",
                f"Bàn chọn: {draft.get('ma_ban') or 'Chưa chọn'}",
                "-" * 42,
            ]
            if gio_hang:
                for m in gio_hang:
                    tt = float(m.get("don_gia", 0)) * int(m.get("so_luong", 1))
                    lines.append(f"- {m.get('ten_mon')} x{m.get('so_luong')}: {tt:,.0f}đ")
            else:
                lines.append("(Không đặt món trước)")
            lines.append("-" * 42)
            lines.append(f"Tiền món đặt trước: {tien_mon:,.0f}đ")
            lines.append(f"Phụ phí phòng VIP: {gia_ban:,.0f}đ")
            lines.append(f"Tổng dự kiến: {tien_mon + gia_ban:,.0f}đ")

            txt.insert("1.0", "\n".join(lines))
            txt.config(state=tk.DISABLED)

            def xac_nhan_tu_khung():
                pop.destroy()
                win.destroy()
                self._thuc_hien_tao_phieu(draft)

            btn_f = tk.Frame(pf, bg="#FFFFFF")
            btn_f.pack(fill=tk.X, pady=(8, 0))
            tk.Button(
                btn_f,
                text="Xác nhận đặt bàn",
                font=("Segoe UI", 10, "bold"),
                bg="#16A34A",
                fg="white",
                relief=tk.FLAT,
                padx=12,
                pady=5,
                cursor="hand2",
                command=xac_nhan_tu_khung
            ).pack(side=tk.LEFT)
            ttk.Button(btn_f, text="Đóng", command=pop.destroy).pack(side=tk.RIGHT)

        ttk.Button(pick_row, text="Thêm món", command=them_mon).pack(side=tk.LEFT, padx=4)
        ttk.Button(pick_row, text="Sửa SL", command=sua_sl_mon).pack(side=tk.LEFT, padx=4)
        ttk.Button(pick_row, text="Xóa món", command=xoa_mon).pack(side=tk.LEFT, padx=4)

        cart_bar.bind("<Button-1>", mo_khung_xac_nhan_chi_tiet)
        lbl_cart.bind("<Button-1>", mo_khung_xac_nhan_chi_tiet)
        refresh_cart()

        def quay_lai_buoc_2():
            draft["ds_mon"] = gio_hang
            win.destroy()
            self._mo_popup_chon_ban_buoc_2(draft)

        def hoan_tat_dat_ban():
            draft["ds_mon"] = gio_hang
            win.destroy()
            self._thuc_hien_tao_phieu(draft)

        nav = tk.Frame(main_f, bg="#FFFFFF")
        nav.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(nav, text="← Quay lại chọn bàn", command=quay_lai_buoc_2).pack(
            side=tk.LEFT
        )
        tk.Button(
            nav,
            text="Xác nhận đặt bàn",
            font=("Segoe UI", 10, "bold"),
            bg="#16A34A",
            fg="white",
            relief=tk.FLAT,
            padx=14,
            pady=5,
            cursor="hand2",
            command=hoan_tat_dat_ban
        ).pack(side=tk.RIGHT)

    def _thuc_hien_tao_phieu(self, draft):
        ma_ban = draft.get("ma_ban")
        if not ma_ban:
            ds_ban = self._lay_ds_ban_trong_phu_hop(
                draft["ngay"], draft["gio"], draft["so_khach"]
            )
            if not ds_ban:
                messagebox.showwarning(
                    "Hết bàn",
                    "Không còn bàn trống phù hợp cho khung giờ này.",
                    parent=self
                )
                return
            ma_ban = ds_ban[0].ma_ban

        ds_so = [
            int(str(p.ma_phieu)[3:])
            for p in getattr(self.quan_ly, "ds_phieu", [])
            if str(p.ma_phieu).startswith("PDB") and str(p.ma_phieu)[3:].isdigit()
        ]
        ma_phieu = f"PDB{max(ds_so or [0]) + 1:03d}"

        try:
            phieu = self.quan_ly.dat_ban_moi(
                ma_phieu,
                draft["ten_kh"],
                draft["sdt"],
                draft["email"],
                ma_ban,
                draft["ngay"],
                draft["gio"],
                so_khach=draft["so_khach"],
                ds_mon_dat=draft.get("ds_mon") or [],
            )

            trang_thai = self._lay_trang_thai_raw(phieu)
            if trang_thai == "Cho coc":
                setattr(phieu, "ma_qr_coc", "QR-" + uuid.uuid4().hex[:10].upper())
                if not getattr(phieu, "han_thanh_toan", None):
                    setattr(
                        phieu,
                        "han_thanh_toan",
                        (datetime.now() + timedelta(minutes=20)).strftime("%Y-%m-%d %H:%M:%S")
                    )
                self.quan_ly.luu_tat_ca_du_lieu()

            self.ban_duoc_chon_tu_so_do = None
            tab_moi = self._phan_loai_tab(phieu)
            self._chon_tab(tab_moi)
            self._lam_moi_tat_ca()
            self._highlight_phieu(phieu.ma_phieu)

            messagebox.showinfo(
                "Đặt bàn thành công",
                f"Đã tạo phiếu {phieu.ma_phieu} (Bàn {phieu.ban.ma_ban}) — Trạng thái: {self._ten_hien_thi_trang_thai(phieu)}\nTiền cọc: {float(getattr(phieu, 'tien_coc', 0)):,.0f}đ",
                parent=self
            )

            self._hien_thi_qr(phieu)

        except Exception as e:
            messagebox.showerror("Không thể đặt bàn", str(e), parent=self)

    # ==================================================
    # 3. KHU VỰC CẢNH BÁO & ĐẾM NGƯỢC
    # ==================================================

    def _bat_dau_vong_lap_thoi_gian(self):
        self._cap_nhat_canh_bao_va_dem_nguoc()
        self._tick_after_id = self.after(1000, self._bat_dau_vong_lap_thoi_gian)

    def _parse_han_thanh_toan(self, han_str):
        if not han_str:
            return None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"):
            try:
                return datetime.strptime(str(han_str).strip(), fmt)
            except ValueError:
                continue
        return None

    def _cap_nhat_canh_bao_va_dem_nguoc(self):
        if not hasattr(self, "countdown_frame") or not hasattr(self, "late_frame"):
            return

        try:
            if self.quan_ly.xu_ly_tu_dong_het_han():
                self._nap_bang_phieu()
        except Exception:
            pass

        now_dt = datetime.now()

        # Mỗi mục: (khóa, nội dung, thông tin khách để gọi điện hoặc None)
        muc_coc = []
        for p in list(getattr(self.quan_ly, "ds_phieu", [])):
            if self._phan_loai_tab(p) != "cho_coc":
                continue
            han_dt = self._parse_han_thanh_toan(getattr(p, "han_thanh_toan", None))
            if han_dt is None:
                han_dt = now_dt + timedelta(minutes=20)
                setattr(p, "han_thanh_toan", han_dt.strftime("%Y-%m-%d %H:%M:%S"))
            con_lai_sec = max(int((han_dt - now_dt).total_seconds()), 0)
            muc_coc.append((
                p.ma_phieu,
                f"• {p.ma_phieu} (Bàn {p.ban.ma_ban}) — Còn "
                f"{con_lai_sec // 60:02d}:{con_lai_sec % 60:02d}",
                None
            ))

        muc_tre = []
        for p in getattr(self.quan_ly, "ds_phieu", []):
            if self._phan_loai_tab(p) != "da_dat":
                continue
            try:
                hen_dt = datetime.strptime(
                    f"{str(p.ngay_dat).strip()} {str(p.gio_dat).strip()}",
                    "%d/%m/%Y %H:%M"
                )
            except ValueError:
                continue
            phut_tre = int((now_dt - hen_dt).total_seconds() // 60)
            if TRE_CANH_BAO_PHUT <= phut_tre < TRE_NO_SHOW_PHUT:
                muc_tre.append((
                    p.ma_phieu,
                    f"• {p.ma_phieu} - {p.khach_hang.ten_kh} (Trễ {phut_tre}p)",
                    (p.khach_hang.ten_kh, p.khach_hang.sdt)
                ))

        self._ve_khung_canh_bao(
            self.countdown_frame, "coc", muc_coc,
            "Không có phiếu chờ cọc.", "#FFFBEB", "#78350F", "#92400E"
        )
        self._ve_khung_canh_bao(
            self.late_frame, "tre", muc_tre,
            f"Không có khách trễ {TRE_CANH_BAO_PHUT}–{TRE_NO_SHOW_PHUT} phút.",
            "#FEF2F2", "#7F1D1D", "#991B1B"
        )

    def _ve_khung_canh_bao(self, khung, ten, muc, thong_bao_rong, bg, fg, fg_rong):
        """Chỉ dựng lại widget khi tập phiếu đổi; còn lại chỉ cập nhật chữ tại chỗ."""
        if not hasattr(self, "_cache_canh_bao"):
            self._cache_canh_bao = {}

        khoa = tuple(m[0] for m in muc)
        cache = self._cache_canh_bao.get(ten)

        if cache is not None and cache["khoa"] == khoa:
            for nhan, m in zip(cache["nhan"], muc):
                if nhan.cget("text") != m[1]:
                    nhan.config(text=m[1])
            return

        for w in khung.winfo_children():
            w.destroy()

        ds_nhan = []
        if not muc:
            tk.Label(
                khung, text=thong_bao_rong, bg=bg, fg=fg_rong,
                font=("Segoe UI", 9, "italic")
            ).pack(anchor="w")
        for ma, noi_dung, lien_he in muc:
            if lien_he is None:
                nhan = tk.Label(
                    khung, text=noi_dung, bg=bg, fg=fg,
                    font=("Segoe UI", 9, "bold"), anchor="w"
                )
                nhan.pack(fill=tk.X)
            else:
                row = tk.Frame(khung, bg=bg)
                row.pack(fill=tk.X, pady=1)
                nhan = tk.Label(
                    row, text=noi_dung, bg=bg, fg=fg,
                    font=("Segoe UI", 9), anchor="w"
                )
                nhan.pack(side=tk.LEFT)
                ttk.Button(
                    row, text="Gọi điện",
                    command=lambda t=lien_he[0], s=lien_he[1]: self._goi_dien_khach(t, s)
                ).pack(side=tk.RIGHT)
            ds_nhan.append(nhan)

        self._cache_canh_bao[ten] = {"khoa": khoa, "nhan": ds_nhan}

    def _goi_dien_khach(self, ten_kh, sdt):
        try:
            self.clipboard_clear()
            self.clipboard_append(str(sdt))
        except Exception:
            pass
        messagebox.showinfo(
            "Gọi điện nhắc khách",
            f"Khách hàng: {ten_kh}\nSố điện thoại: {sdt}\nĐã sao chép SĐT vào clipboard để liên hệ.",
            parent=self
        )

    # ==================================================
    # 4. BẢNG 5 TAB & THAO TÁC ĐỘNG
    # ==================================================

    def _chon_tab(self, tab_key):
        self.current_tab_key = tab_key
        for k, (btn, _) in self.tab_buttons.items():
            if k == tab_key:
                btn.config(bg="#1E293B", fg="#FFFFFF")
            else:
                btn.config(bg="#E2E8F0", fg="#1E293B")
        self._render_action_bar()
        self._nap_bang_phieu()

    def _render_action_bar(self):
        for w in self.action_bar.winfo_children():
            w.destroy()

        tab = self.current_tab_key
        if tab == "cho_coc":
            tk.Button(
                self.action_bar, text="✅ Xác nhận đã nhận cọc",
                font=("Segoe UI", 9, "bold"), bg="#16A34A", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._xac_nhan_coc
            ).pack(side=tk.LEFT, padx=4)
            ttk.Button(
                self.action_bar, text="Hiển thị QR cọc",
                command=self._hien_thi_qr_phieu_chon
            ).pack(side=tk.LEFT, padx=4)
            tk.Button(
                self.action_bar, text="❌ Hủy phiếu",
                font=("Segoe UI", 9, "bold"), bg="#DC2626", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=lambda: self._huy_hoac_noshow(la_no_show=False)
            ).pack(side=tk.LEFT, padx=4)
        elif tab == "da_dat":
            tk.Button(
                self.action_bar, text="🍽️ Check-in (Nhận bàn)",
                font=("Segoe UI", 9, "bold"), bg="#2563EB", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._check_in
            ).pack(side=tk.LEFT, padx=4)
            ttk.Button(
                self.action_bar, text="🔄 Chuyển bàn", command=self._chuyen_ban
            ).pack(side=tk.LEFT, padx=4)
            ttk.Button(
                self.action_bar, text="⏰ Gia hạn trễ", command=self._gia_han_tre
            ).pack(side=tk.LEFT, padx=4)
            tk.Button(
                self.action_bar, text="❌ Hủy / Báo No-show",
                font=("Segoe UI", 9, "bold"), bg="#DC2626", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=lambda: self._huy_hoac_noshow(la_no_show=True)
            ).pack(side=tk.LEFT, padx=4)
        elif tab == "dang_phuc_vu":
            tk.Button(
                self.action_bar, text="💳 Thanh toán & Trả bàn",
                font=("Segoe UI", 9, "bold"), bg="#0D9488", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._thanh_toan_va_tra_ban
            ).pack(side=tk.LEFT, padx=4)
        elif tab == "hoan_thanh":
            tk.Button(
                self.action_bar, text="🗑️ Xóa phiếu đã chọn",
                font=("Segoe UI", 9, "bold"), bg="#DC2626", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._xoa_phieu_da_chon
            ).pack(side=tk.LEFT, padx=4)
            tk.Button(
                self.action_bar, text="🧹 Xóa hàng loạt",
                font=("Segoe UI", 9, "bold"), bg="#991B1B", fg="white",
                relief=tk.FLAT, padx=10, pady=4, cursor="hand2",
                command=self._xoa_hang_loat_hoan_thanh
            ).pack(side=tk.LEFT, padx=4)
        elif tab == "huy_noshow":
            tk.Label(
                self.action_bar,
                text="Danh sách phiếu đã hủy hoặc khách No-show (lưu phục vụ đối soát & thống kê).",
                bg="#E2E8F0",
                fg="#475569",
                font=("Segoe UI", 9, "italic")
            ).pack(side=tk.LEFT, padx=6)

    def _lam_moi_tat_ca(self):
        self._chon_tab(self.current_tab_key)
        self._cap_nhat_canh_bao_va_dem_nguoc()

    def _nap_bang_phieu(self):
        if not hasattr(self, "tree"):
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._phieu_theo_iid = {}

        for p in getattr(self.quan_ly, "ds_phieu", []):
            if self._phan_loai_tab(p) != self.current_tab_key:
                continue
            if not self._phieu_khop_bo_loc_ngay(p):
                continue

            ma = str(getattr(p, "ma_phieu", ""))
            ten_kh = str(getattr(p.khach_hang, "ten_kh", ""))
            sdt_kh = str(getattr(p.khach_hang, "sdt", ""))
            ma_ban = str(getattr(p.ban, "ma_ban", ""))
            loai_b = "VIP" if self._loai_ban_label(p.ban) == "Bàn VIP" else "Thường"
            ds_mon = getattr(p, "ds_mon_dat", []) or []
            tong_sl_mon = sum(
                int(m.get("so_luong", 1) or 1) for m in ds_mon if isinstance(m, dict)
            )
            tien_mon = self._tong_tien_mon_phieu(p)
            mon_txt = (
                f"{tong_sl_mon} món - {tien_mon:,.0f}đ"
                if tong_sl_mon > 0
                else "0 món - 0đ"
            )

            ngay_s = str(getattr(p, "ngay_dat", ""))
            gio_s = str(getattr(p, "gio_dat", ""))
            ngay_ngan = ngay_s[:5] if len(ngay_s) >= 5 else ngay_s
            so_kh = getattr(p, "so_khach", getattr(p.ban, "so_ghe", 2))
            coc = float(getattr(p, "tien_coc", 0) or 0)

            tags = ("highlight",) if self.highlighted_ma_phieu == ma else ()
            iid_phieu = f"phieu_{id(p)}"

            self.tree.insert(
                "",
                tk.END,
                iid=iid_phieu,
                tags=tags,
                values=(
                    ma,
                    f"{ten_kh} - {sdt_kh}",
                    f"{ma_ban} - {loai_b}",
                    mon_txt,
                    f"{gio_s} - {ngay_ngan}",
                    f"{so_kh} người",
                    f"{coc:,.0f}đ",
                ),
            )
            self._phieu_theo_iid[iid_phieu] = p

    def _xu_ly_click_bang(self, event):
        col = self.tree.identify_column(event.x)
        row_id = self.tree.identify_row(event.y)

        if not row_id:
            return

        if col == "#4":
            phieu = self._phieu_theo_iid.get(row_id)

            if phieu:
                self._mo_popup_chi_tiet_mon_phieu(phieu)

    def _mo_popup_chi_tiet_mon_phieu(self, phieu):
        tab_p = self._phan_loai_tab(phieu)
        cho_phep_sua = tab_p not in ("hoan_thanh", "huy_noshow")

        win = tk.Toplevel(self)
        win.title(f"Chi tiết món đặt - Phiếu {phieu.ma_phieu}")
        win.geometry("620x420")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        ds_mon = [dict(m) for m in (getattr(phieu, "ds_mon_dat", []) or [])]

        f = tk.Frame(win, padx=14, pady=12, bg="#FFFFFF")
        f.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            f,
            text=f"DANH SÁCH MÓN - PHIẾU {phieu.ma_phieu}",
            font=("Segoe UI", 12, "bold"),
            bg="#FFFFFF"
        ).pack(anchor="w", pady=(0, 6))

        if cho_phep_sua and self.ds_thuc_don:
            add_f = tk.Frame(f, bg="#FFFFFF")
            add_f.pack(fill=tk.X, pady=(0, 6))
            vals = [
                f"{m.get('ma_mon', '')} - {m.get('ten_mon', '')} ({float(m.get('don_gia', 0)):,.0f}đ)"
                for m in self.ds_thuc_don
            ]
            cb = ttk.Combobox(add_f, values=vals, state="readonly", width=40)
            cb.pack(side=tk.LEFT, padx=(0, 6))
            cb.current(0)
            ent_sl = ttk.Entry(add_f, width=5)
            ent_sl.insert(0, "1")
            ent_sl.pack(side=tk.LEFT, padx=4)

            def them():
                idx = cb.current()
                if idx < 0:
                    return
                try:
                    sl = int(ent_sl.get().strip())
                    if sl <= 0:
                        raise ValueError
                except ValueError:
                    messagebox.showerror(
                        "Số lượng", "Số lượng phải là số nguyên dương.", parent=win
                    )
                    return
                m_src = self.ds_thuc_don[idx]
                da_co = next(
                    (x for x in ds_mon if x.get("ma_mon") == m_src.get("ma_mon")), None
                )
                if da_co:
                    da_co["so_luong"] = int(da_co.get("so_luong", 1)) + sl
                    da_co["thanh_tien"] = da_co["so_luong"] * float(da_co.get("don_gia", 0))
                else:
                    ds_mon.append({
                        "ma_mon": m_src.get("ma_mon", ""),
                        "ten_mon": m_src.get("ten_mon", ""),
                        "so_luong": sl,
                        "don_gia": float(m_src.get("don_gia", 0)),
                        "thanh_tien": sl * float(m_src.get("don_gia", 0)),
                    })
                reload_tv()

            ttk.Button(add_f, text="Thêm món", command=them).pack(side=tk.LEFT, padx=4)

        tv = ttk.Treeview(f, columns=("ten", "sl", "gia", "tt"), show="headings", height=9)
        for c, t, w in [
            ("ten", "Tên món", 250),
            ("sl", "Số lượng", 80),
            ("gia", "Đơn giá", 120),
            ("tt", "Thành tiền", 130),
        ]:
            tv.heading(c, text=t)
            tv.column(c, width=w, anchor="center")
        tv.pack(fill=tk.BOTH, expand=True)

        lbl_tong = tk.Label(
            f, text="", bg="#FFFFFF", font=("Segoe UI", 10, "bold"), fg="#1E3A8A"
        )
        lbl_tong.pack(anchor="e", pady=6)

        def reload_tv():
            for i in tv.get_children():
                tv.delete(i)
            tong = 0.0
            for idx, m in enumerate(ds_mon):
                sl = int(m.get("so_luong", 1))
                gia = float(m.get("don_gia", 0))
                tt = sl * gia
                m["thanh_tien"] = tt
                tong += tt
                tv.insert(
                    "", tk.END, iid=str(idx),
                    values=(m.get("ten_mon", ""), sl, f"{gia:,.0f}đ", f"{tt:,.0f}đ")
                )
            lbl_tong.config(text=f"Tổng tiền món: {tong:,.0f}đ")

        reload_tv()

        btn_f = tk.Frame(f, bg="#FFFFFF")
        btn_f.pack(fill=tk.X)

        if cho_phep_sua:
            def xoa_chon():
                sel = tv.selection()
                if not sel:
                    return
                ds_mon.pop(int(sel[0]))
                reload_tv()

            def luu_mon():
                try:
                    self.quan_ly.cap_nhat_mon_an(phieu.ma_phieu, ds_mon)
                    self._nap_bang_phieu()
                    messagebox.showinfo(
                        "Đã lưu", "Đã cập nhật danh sách món cho phiếu.", parent=win
                    )
                    win.destroy()
                except Exception as e:
                    messagebox.showerror("Lỗi", str(e), parent=win)

            ttk.Button(btn_f, text="Xóa món chọn", command=xoa_chon).pack(
                side=tk.LEFT, padx=(0, 6)
            )
            tk.Button(
                btn_f, text="Lưu thay đổi", font=("Segoe UI", 9, "bold"),
                bg="#2563EB", fg="white", relief=tk.FLAT, padx=10, pady=4,
                cursor="hand2", command=luu_mon
            ).pack(side=tk.LEFT)

        ttk.Button(btn_f, text="Đóng", command=win.destroy).pack(side=tk.RIGHT)

    def _lay_phieu_chon(self):
        sel = self.tree.selection()

        if not sel:
            messagebox.showwarning(
                "Chưa chọn phiếu",
                "Vui lòng chọn một phiếu trong danh sách.",
                parent=self
            )
            return None

        return self._phieu_theo_iid.get(sel[0])

    def _xac_nhan_coc(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        so_tien = simpledialog.askfloat(
            "Xác nhận đã nhận cọc",
            f"Phiếu {phieu.ma_phieu} — Tiền cọc yêu cầu: {float(getattr(phieu, 'tien_coc', 0)):,.0f}đ\nNhập số tiền thực nhận:",
            initialvalue=float(getattr(phieu, "tien_coc", 0) or 10000),
            minvalue=1,
            parent=self
        )
        if so_tien is None:
            return
        try:
            self.quan_ly.xac_nhan_da_coc(phieu.ma_phieu, so_tien)
            self._chon_tab("da_dat")
            self._lam_moi_tat_ca()
            messagebox.showinfo(
                "Thành công",
                f"Phiếu {phieu.ma_phieu} đã chuyển sang tab Đã đặt.",
                parent=self
            )
        except Exception as e:
            messagebox.showerror("Lỗi xác nhận cọc", str(e), parent=self)

    def _hien_thi_qr_phieu_chon(self):
        phieu = self._lay_phieu_chon()
        if phieu:
            self._hien_thi_qr(phieu)

    def _hien_thi_qr(self, phieu):
        ma_qr = getattr(phieu, "ma_qr_coc", None)
        if not ma_qr:
            ma_qr = "QR-" + uuid.uuid4().hex[:10].upper()
            setattr(phieu, "ma_qr_coc", ma_qr)
            self.quan_ly.luu_tat_ca_du_lieu()

        popup = tk.Toplevel(self)
        popup.title("Mã QR xác nhận phiếu / tiền cọc")
        popup.geometry("420x540")
        popup.resizable(False, False)
        popup.transient(self.winfo_toplevel())
        popup.grab_set()

        tk.Label(
            popup, text="MÃ QR XÁC NHẬN PHIẾU ĐẶT",
            font=("Segoe UI", 14, "bold"), fg="#1E3A8A"
        ).pack(pady=12)
        tk.Label(
            popup,
            text=(
                f"Mã phiếu: {phieu.ma_phieu}\n"
                f"Khách hàng: {phieu.khach_hang.ten_kh} ({phieu.khach_hang.sdt})\n"
                f"Bàn: {phieu.ban.ma_ban} | Thời gian: {phieu.gio_dat} - {phieu.ngay_dat}\n"
                f"Tiền cọc: {float(getattr(phieu, 'tien_coc', 0)):,.0f}đ\n"
                f"Nội dung: {ma_qr}"
            ),
            font=("Segoe UI", 10),
            justify=tk.LEFT
        ).pack(pady=6)

        canvas = tk.Canvas(
            popup, width=220, height=220, bg="white",
            highlightthickness=1, highlightbackground="#CBD5E1"
        )
        canvas.pack(pady=8)

        seed = hashlib.sha256(ma_qr.encode()).digest()
        n = 27
        sz = 7
        for r in range(n):
            for c in range(n):
                b = seed[(r * n + c) % len(seed)]
                if (b >> ((r + c) % 8)) & 1:
                    canvas.create_rectangle(
                        c * sz + 10, r * sz + 10, c * sz + 10 + sz, r * sz + 10 + sz,
                        fill="#111827", outline="#111827"
                    )

        tk.Label(
            popup, text="QR MÔ PHỎNG NỘI BỘ",
            fg="#DC2626", font=("Segoe UI", 9, "bold")
        ).pack(pady=4)
        ttk.Button(popup, text="Đóng", command=popup.destroy).pack(pady=8)

    def _check_in(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        try:
            self.quan_ly.xac_nhan_check_in(phieu.ma_phieu)
            if messagebox.askyesno(
                "Gộp thêm bàn?",
                "Khách có đi đông hơn dự kiến và cần gộp thêm bàn khác không?",
                parent=self
            ):
                self._mo_popup_gop_them_ban(phieu)
            self._chon_tab("dang_phuc_vu")
            self._lam_moi_tat_ca()
            messagebox.showinfo(
                "Check-in thành công",
                f"Phiếu {phieu.ma_phieu} đã chuyển sang Đang phục vụ.",
                parent=self
            )
        except Exception as e:
            messagebox.showerror("Lỗi Check-in", str(e), parent=self)

    def _mo_popup_gop_them_ban(self, phieu_chinh):
        ban_trong_khac = [
            b for b in getattr(self.quan_ly, "ds_ban", [])
            if str(b.ma_ban) != str(phieu_chinh.ban.ma_ban)
            and self.quan_ly.ban_dang_ranh_luc(b.ma_ban)
        ]
        if not ban_trong_khac:
            messagebox.showinfo(
                "Thông báo", "Hiện không có bàn rảnh nào khác để gộp thêm.", parent=self
            )
            return

        win = tk.Toplevel(self)
        win.title(f"Gộp thêm bàn vào phiếu {phieu_chinh.ma_phieu}")
        win.geometry("420x240")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        tk.Label(
            win, text="Chọn bàn Trống cần gộp thêm:", font=("Segoe UI", 10, "bold")
        ).pack(pady=10)
        ds_str = [
            f"{b.ma_ban} - {self._loai_ban_label(b)} ({b.so_ghe} ghế)"
            for b in ban_trong_khac
        ]
        cb = ttk.Combobox(win, values=ds_str, state="readonly", width=42)
        cb.pack(pady=6)
        cb.current(0)

        def xac_nhan_gop():
            idx = cb.current()
            if idx < 0:
                return
            ban_phu = ban_trong_khac[idx]
            try:
                self.quan_ly.gop_them_ban_trong(phieu_chinh.ma_phieu, ban_phu.ma_ban)
                win.destroy()
                self._lam_moi_tat_ca()
                messagebox.showinfo(
                    "Đã gộp bàn",
                    f"Đã gộp bàn {ban_phu.ma_ban} vào phiếu {phieu_chinh.ma_phieu}.",
                    parent=self
                )
            except Exception as e:
                messagebox.showerror("Lỗi gộp bàn", str(e), parent=win)

        ttk.Button(win, text="Xác nhận gộp", command=xac_nhan_gop).pack(pady=12)

    def _chuyen_ban(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        ds_trong = self._lay_ds_ban_trong_phu_hop(
            phieu.ngay_dat,
            phieu.gio_dat,
            getattr(phieu, "so_khach", getattr(phieu.ban, "so_ghe", 1))
        )
        ds_khac = [b for b in ds_trong if str(b.ma_ban) != str(phieu.ban.ma_ban)]
        if not ds_khac:
            messagebox.showwarning(
                "Không có bàn trống",
                "Không có bàn trống khác phù hợp cùng khung giờ.",
                parent=self
            )
            return

        win = tk.Toplevel(self)
        win.title(f"Chuyển bàn cho phiếu {phieu.ma_phieu}")
        win.geometry("380x200")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        tk.Label(
            win,
            text=f"Bàn hiện tại: {phieu.ban.ma_ban} — Chọn bàn mới:",
            font=("Segoe UI", 10, "bold")
        ).pack(pady=12)
        vals = [
            f"{b.ma_ban} - {self._loai_ban_label(b)} ({b.so_ghe} ghế)"
            for b in ds_khac
        ]
        cb = ttk.Combobox(win, values=vals, state="readonly", width=36)
        cb.pack(pady=6)
        cb.current(0)

        def ap_dung():
            idx = cb.current()
            if idx < 0:
                return
            try:
                self.quan_ly.chuyen_ban(phieu.ma_phieu, ds_khac[idx].ma_ban)
                win.destroy()
                self._nap_bang_phieu()
                messagebox.showinfo(
                    "Thành công",
                    f"Đã chuyển phiếu {phieu.ma_phieu} sang bàn {ds_khac[idx].ma_ban}.",
                    parent=self
                )
            except Exception as e:
                messagebox.showerror("Lỗi chuyển bàn", str(e), parent=win)

        ttk.Button(win, text="Xác nhận chuyển bàn", command=ap_dung).pack(pady=12)

    def _gia_han_tre(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        so_phut = simpledialog.askinteger(
            "Gia hạn giờ hẹn",
            f"Phiếu {phieu.ma_phieu} (hiện tại {phieu.gio_dat} - {phieu.ngay_dat})\nNhập số phút cộng thêm:",
            initialvalue=15,
            minvalue=1,
            maxvalue=180,
            parent=self
        )
        if not so_phut:
            return
        try:
            self.quan_ly.gia_han_gio_hen(phieu.ma_phieu, so_phut)
            self._lam_moi_tat_ca()
            messagebox.showinfo(
                "Đã gia hạn",
                f"Đã cộng thêm {so_phut} phút cho phiếu {phieu.ma_phieu} (giờ mới: {phieu.gio_dat}).",
                parent=self
            )
        except Exception as e:
            messagebox.showerror("Không thể gia hạn", str(e), parent=self)

    def _huy_hoac_noshow(self, la_no_show=False):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        msg = (
            f"Xác nhận hủy phiếu {phieu.ma_phieu} và gắn cờ No-show (bùng kèo) cho khách {phieu.khach_hang.ten_kh}?"
            if la_no_show
            else f"Bạn có chắc muốn hủy phiếu {phieu.ma_phieu} và giải phóng bàn {phieu.ban.ma_ban}?"
        )
        if not messagebox.askyesno("Xác nhận", msg, parent=self):
            return
        try:
            self.quan_ly.huy_phieu_dat(phieu.ma_phieu, la_no_show=la_no_show)
            self._chon_tab("huy_noshow")
            self._lam_moi_tat_ca()
            messagebox.showinfo(
                "Hoàn tất",
                f"Phiếu {phieu.ma_phieu} đã chuyển sang Đã hủy / No-show.",
                parent=self
            )
        except Exception as e:
            messagebox.showerror("Lỗi", str(e), parent=self)

    def _thanh_toan_va_tra_ban(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return

        tien_mon = self._tong_tien_mon_phieu(phieu)
        tong_bill = self.quan_ly.tong_tien_phieu(phieu)
        gia_ban = max(tong_bill - tien_mon, 0.0)
        coc = float(getattr(phieu, "tien_coc", 0) or 0)
        con_lai = max(0.0, tong_bill - coc)

        win = tk.Toplevel(self)
        win.title(f"Thanh toán & Trả bàn - Phiếu {phieu.ma_phieu}")
        win.geometry("440x320")
        win.transient(self.winfo_toplevel())
        win.grab_set()

        f = tk.Frame(win, padx=16, pady=14, bg="#FFFFFF")
        f.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            f, text="HÓA ĐƠN THANH TOÁN",
            font=("Segoe UI", 13, "bold"), bg="#FFFFFF", fg="#0F172A"
        ).pack(anchor="w", pady=(0, 8))
        tk.Label(
            f,
            text=(
                f"Mã phiếu: {phieu.ma_phieu} | Bàn: {phieu.ban.ma_ban}\n"
                f"Khách hàng: {phieu.khach_hang.ten_kh} ({phieu.khach_hang.sdt})\n"
                f"Tiền món: {tien_mon:,.0f}đ\n"
                f"Phụ phí phòng VIP: {gia_ban:,.0f}đ\n"
                f"Tổng hóa đơn: {tong_bill:,.0f}đ\n"
                f"Đã đặt cọc: -{coc:,.0f}đ"
            ),
            font=("Segoe UI", 10),
            justify=tk.LEFT,
            bg="#FFFFFF"
        ).pack(anchor="w")

        tk.Label(
            f, text=f"Cần thanh toán thêm: {con_lai:,.0f}đ",
            font=("Segoe UI", 11, "bold"), fg="#16A34A", bg="#FFFFFF"
        ).pack(anchor="w", pady=8)

        tk.Label(
            f, text="Phương thức thanh toán:", bg="#FFFFFF", font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")
        cb_pt = ttk.Combobox(
            f, values=["Tien mat", "Chuyen khoan", "The"], state="readonly", width=24
        )
        cb_pt.pack(anchor="w", pady=4)
        cb_pt.current(0)

        def xac_nhan_tt():
            try:
                self.quan_ly.thanh_toan_phieu(phieu.ma_phieu, phuong_thuc_tt=cb_pt.get())

                win.destroy()
                self._chon_tab("hoan_thanh")
                self._lam_moi_tat_ca()
                messagebox.showinfo(
                    "Thanh toán thành công",
                    f"Đã thanh toán phiếu {phieu.ma_phieu}, lưu lịch sử hóa đơn. Bàn chuyển sang Đang dọn, hãy xác nhận dọn xong trên sơ đồ bàn.",
                    parent=self
                )
            except Exception as e:
                messagebox.showerror("Lỗi thanh toán", str(e), parent=win)

        btn_f = tk.Frame(f, bg="#FFFFFF")
        btn_f.pack(fill=tk.X, side=tk.BOTTOM)
        tk.Button(
            btn_f, text="Xác nhận thanh toán", font=("Segoe UI", 10, "bold"),
            bg="#16A34A", fg="white", relief=tk.FLAT, padx=12, pady=5,
            cursor="hand2", command=xac_nhan_tt
        ).pack(side=tk.LEFT)
        ttk.Button(btn_f, text="Hủy", command=win.destroy).pack(side=tk.RIGHT)

    def _xoa_phieu_da_chon(self):
        phieu = self._lay_phieu_chon()
        if not phieu:
            return
        if not messagebox.askyesno(
            "Xóa phiếu",
            f"Xóa phiếu hoàn thành {phieu.ma_phieu} khỏi danh sách?",
            parent=self
        ):
            return
        if phieu in self.quan_ly.ds_phieu:
            self.quan_ly.ds_phieu.remove(phieu)
            self.quan_ly.luu_tat_ca_du_lieu()
            self._nap_bang_phieu()

    def _xoa_hang_loat_hoan_thanh(self):
        ds_ht = [
            p for p in getattr(self.quan_ly, "ds_phieu", [])
            if self._phan_loai_tab(p) == "hoan_thanh"
            and self._phieu_khop_bo_loc_ngay(p)
        ]
        if not ds_ht:
            messagebox.showinfo(
                "Thông báo",
                "Không có phiếu Hoàn thành nào trong bộ lọc hiện tại để xóa.",
                parent=self
            )
            return
        if not messagebox.askyesno(
            "Xóa hàng loạt",
            f"Xóa {len(ds_ht)} phiếu đang hiển thị ở tab Hoàn thành?",
            parent=self
        ):
            return
        ma_xoa = {p.ma_phieu for p in ds_ht}
        self.quan_ly.ds_phieu = [
            p for p in self.quan_ly.ds_phieu if p.ma_phieu not in ma_xoa
        ]
        self.quan_ly.luu_tat_ca_du_lieu()
        self._nap_bang_phieu()
        messagebox.showinfo(
            "Đã xóa", f"Đã xóa {len(ma_xoa)} phiếu hoàn thành.", parent=self
        )

    
    # ==================================================
    # TÍCH HỢP SƠ ĐỒ BÀN (MainDashboard)
    # ==================================================

    def mo_thanh_toan_theo_ban(self, ma_ban):
        self._chon_tab("dang_phuc_vu")

        for iid, p in self._phieu_theo_iid.items():
            if (
                self._phieu_thuoc_ban(p, ma_ban)
                and self._phan_loai_tab(p) == "dang_phuc_vu"
                and self.tree.exists(iid)
            ):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
                self._thanh_toan_va_tra_ban()
                return

        messagebox.showwarning(
            "Không tìm thấy phiếu",
            f"Không có phiếu Đang phục vụ cho bàn {ma_ban}.",
            parent=self
        )

    def chon_ban_dat_truoc(self, ma_ban):
        self.ban_duoc_chon_tu_so_do = ma_ban
        self._mo_popup_tao_phieu_buoc_1()

    
    def _gia_tri_phieu(self, doi_tuong, ten, mac_dinh=""):
        if isinstance(doi_tuong, dict):
            return doi_tuong.get(ten, mac_dinh)

        return getattr(doi_tuong, ten, mac_dinh)


    def _ma_ban_phieu(self, phieu):
        ban = self._gia_tri_phieu(phieu, "ban", None)

        return str(
            self._gia_tri_phieu(ban, "ma_ban", "")
        ).strip()


    def _phieu_thuoc_ban(self, phieu, ma_ban):
        ma_ban = str(ma_ban).strip().casefold()

        # Kiểm tra bàn chính
        if self._ma_ban_phieu(phieu).casefold() == ma_ban:
            return True

        # Kiểm tra các bàn được gộp
        ds_ban_gop = self._gia_tri_phieu(
            phieu, "ds_ban_gop", []
        ) or []

        for ban in ds_ban_gop:
            if isinstance(ban, dict):
                ma_phu = ban.get("ma_ban", "")
            else:
                ma_phu = str(ban)

            if str(ma_phu).strip().casefold() == ma_ban:
                return True

        return False


    def mo_danh_sach_phieu_theo_ban(self, ma_ban):
        ds_phieu = [
            p for p in getattr(self.quan_ly, "ds_phieu", [])
            if self._phieu_thuoc_ban(p, ma_ban)
        ]

        win = tk.Toplevel(self)
        win.title(f"Danh sách phiếu - Bàn {ma_ban}")
        win.geometry("900x480")
        win.transient(self.winfo_toplevel())

        khung = tk.Frame(win, padx=15, pady=12)
        khung.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            khung,
            text=f"DANH SÁCH PHIẾU ĐẶT BÀN {ma_ban}",
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", pady=(0, 10))

        tk.Label(
            khung,
            text=f"Tổng số phiếu: {len(ds_phieu)}",
            font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(0, 8))

        cot = (
            "ma_phieu", "ten_kh", "sdt",
            "ngay_gio", "so_khach", "trang_thai"
        )

        tree = ttk.Treeview(
            khung,
            columns=cot,
            show="headings",
            height=12
        )

        headers = {
            "ma_phieu": "Mã phiếu",
            "ten_kh": "Tên khách hàng",
            "sdt": "Số điện thoại",
            "ngay_gio": "Ngày giờ đặt",
            "so_khach": "Số khách",
            "trang_thai": "Trạng thái"
        }

        widths = {
            "ma_phieu": 100,
            "ten_kh": 180,
            "sdt": 120,
            "ngay_gio": 150,
            "so_khach": 90,
            "trang_thai": 150
        }

        for c in cot:
            tree.heading(c, text=headers[c])
            tree.column(
                c,
                width=widths[c],
                anchor="center"
            )

        tree.pack(
            fill=tk.BOTH,
            expand=True,
            pady=5
        )

        phieu_theo_iid = {}

        for i, p in enumerate(ds_phieu):
            kh = self._gia_tri_phieu(
                p, "khach_hang", None
            )

            ten = self._gia_tri_phieu(kh, "ten_kh", "")
            sdt = self._gia_tri_phieu(kh, "sdt", "")

            ngay = self._gia_tri_phieu(p, "ngay_dat", "")
            gio = self._gia_tri_phieu(p, "gio_dat", "")
            so_khach = self._gia_tri_phieu(p, "so_khach", "")

            ma = self._gia_tri_phieu(p, "ma_phieu", "")
            trang_thai = self._ten_hien_thi_trang_thai(p)

            iid = f"ban_{ma_ban}_{i}"

            tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(
                    ma,
                    ten,
                    sdt,
                    f"{ngay} {gio}",
                    so_khach,
                    trang_thai
                )
            )

            phieu_theo_iid[iid] = p

        def xem_chi_tiet(event=None):
            selected = tree.selection()

            if not selected:
                messagebox.showwarning(
                    "Chưa chọn phiếu",
                    "Vui lòng chọn phiếu cần xem.",
                    parent=win
                )
                return

            phieu = phieu_theo_iid.get(selected[0])

            if phieu:
                self._mo_popup_chi_tiet_phieu_day_du(
                    phieu,
                    parent=win
                )

        tree.bind("<Double-1>", xem_chi_tiet)

        nut = tk.Frame(khung)
        nut.pack(fill=tk.X, pady=(8, 0))

        ttk.Button(
            nut,
            text="Xem chi tiết phiếu",
            command=xem_chi_tiet
        ).pack(side=tk.LEFT)

        ttk.Button(
            nut,
            text="Đóng",
            command=win.destroy
        ).pack(side=tk.RIGHT)

        if not ds_phieu:
            tk.Label(
                khung,
                text=f"Bàn {ma_ban} hiện chưa có phiếu đặt.",
                fg="#DC2626",
                font=("Segoe UI", 10)
            ).pack(anchor="w", pady=5)


    def _mo_popup_chi_tiet_phieu_day_du(self, phieu, parent=None):
        win = tk.Toplevel(parent or self)
        win.title(
            f"Chi tiết phiếu {self._gia_tri_phieu(phieu, 'ma_phieu', '')}"
        )
        win.geometry("700x570")
        win.transient(parent or self)

        khung = tk.Frame(win, padx=18, pady=15)
        khung.pack(fill=tk.BOTH, expand=True)

        ma = self._gia_tri_phieu(phieu, "ma_phieu", "")
        kh = self._gia_tri_phieu(phieu, "khach_hang", None)
        ban = self._gia_tri_phieu(phieu, "ban", None)

        ten = self._gia_tri_phieu(kh, "ten_kh", "")
        sdt = self._gia_tri_phieu(kh, "sdt", "")
        email = self._gia_tri_phieu(kh, "email", "")

        ma_ban = self._gia_tri_phieu(ban, "ma_ban", "")
        ngay = self._gia_tri_phieu(phieu, "ngay_dat", "")
        gio = self._gia_tri_phieu(phieu, "gio_dat", "")
        so_khach = self._gia_tri_phieu(phieu, "so_khach", "")

        tien_coc = float(
            self._gia_tri_phieu(phieu, "tien_coc", 0) or 0
        )

        trang_thai = self._ten_hien_thi_trang_thai(phieu)

        tk.Label(
            khung,
            text=f"CHI TIẾT PHIẾU ĐẶT BÀN {ma}",
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", pady=(0, 12))

        thong_tin = [
            ("Mã phiếu", ma),
            ("Trạng thái", trang_thai),
            ("Tên khách hàng", ten),
            ("Số điện thoại", sdt),
            ("Email", email),
            ("Bàn chính", ma_ban),
            ("Ngày đặt", ngay),
            ("Giờ đặt", gio),
            ("Số khách", so_khach),
            ("Tiền cọc", f"{tien_coc:,.0f} VNĐ"),
            (
                "Nguồn khách",
                self._gia_tri_phieu(phieu, "nguon_khach", "")
            ),
            (
                "Phương thức thanh toán",
                self._gia_tri_phieu(phieu, "phuong_thuc_tt", "")
            )
        ]

        for nhan, gia_tri in thong_tin:
            dong = tk.Frame(khung)
            dong.pack(fill=tk.X, pady=3)

            tk.Label(
                dong,
                text=f"{nhan}:",
                width=24,
                anchor="w",
                font=("Segoe UI", 10, "bold")
            ).pack(side=tk.LEFT)

            tk.Label(
                dong,
                text=str(gia_tri),
                anchor="w",
                font=("Segoe UI", 10)
            ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(
            khung,
            text="MÓN ĂN ĐẶT TRƯỚC",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", pady=(15, 6))

        cot = ("ten_mon", "so_luong", "don_gia", "thanh_tien")

        tree_mon = ttk.Treeview(
            khung,
            columns=cot,
            show="headings",
            height=7
        )

        tree_mon.heading("ten_mon", text="Tên món")
        tree_mon.heading("so_luong", text="Số lượng")
        tree_mon.heading("don_gia", text="Đơn giá")
        tree_mon.heading("thanh_tien", text="Thành tiền")

        tree_mon.column("ten_mon", width=260)
        tree_mon.column("so_luong", width=90, anchor="center")
        tree_mon.column("don_gia", width=130, anchor="center")
        tree_mon.column("thanh_tien", width=140, anchor="center")

        tree_mon.pack(fill=tk.BOTH, expand=True)

        ds_mon = self._gia_tri_phieu(
            phieu, "ds_mon_dat", []
        ) or []

        for mon in ds_mon:
            ten_mon = self._gia_tri_phieu(mon, "ten_mon", "")
            so_luong = self._gia_tri_phieu(mon, "so_luong", 1)
            don_gia = float(
                self._gia_tri_phieu(mon, "don_gia", 0) or 0
            )
            thanh_tien = float(
                self._gia_tri_phieu(
                    mon, "thanh_tien", don_gia * so_luong
                ) or 0
            )

            tree_mon.insert(
                "",
                tk.END,
                values=(
                    ten_mon,
                    so_luong,
                    f"{don_gia:,.0f}đ",
                    f"{thanh_tien:,.0f}đ"
                )
            )

        if not ds_mon:
            tree_mon.insert(
                "",
                tk.END,
                values=("Chưa đặt món trước", "", "", "")
            )

        ttk.Button(
            khung,
            text="Đóng",
            command=win.destroy
        ).pack(anchor="e", pady=(10, 0))


    def mo_checkin_theo_ban(self, ma_ban):
        self._chon_tab("da_dat")

        for iid, p in self._phieu_theo_iid.items():
            if (
                self._phieu_thuoc_ban(p, ma_ban)
                and self._phan_loai_tab(p) == "da_dat"
            ):
                if self.tree.exists(iid):
                    self.tree.selection_set(iid)
                    self.tree.focus(iid)
                    self.tree.see(iid)
                    self._check_in()
                    return

        messagebox.showwarning(
            "Không tìm thấy phiếu",
            f"Không tìm thấy phiếu Đã đặt hợp lệ cho bàn {ma_ban}.",
            parent=self
        )
>>>>>>> 95df8264054d551f7ee9940b02d01be71e99260f
