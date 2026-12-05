
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from copy import copy


from gui.table_widget import TableWidget


class CanvasBan(tk.Frame):
    """Giao diện sơ đồ bàn nhà hàng."""

    CHIEU_RONG = 1500
    CHIEU_CAO = 950

    KHU_VUC = {
        "Tầng 1": (20, 30, 470, 900, "#E3F2FD"),
        "Tầng 2": (500, 30, 950, 900, "#E8F5E9"),
        "Phòng VIP": (980, 30, 1450, 900, "#FFF3E0")
    }

    TRANG_THAI_PHIEU_HOAT_DONG = (
        "da dat",
        "dang phuc vu"
    )

    def __init__(
        self,
        master,
        quan_ly,
        on_dat_ban=None,
        on_checkin=None,
        on_thanh_toan=None
    ):
        super().__init__(master)

        self.quan_ly = quan_ly
        self.master_dashboard = master
        self.on_dat_ban = on_dat_ban
        self.on_checkin = on_checkin
        self.on_thanh_toan = on_thanh_toan

        self.widgets = {}
        self.canvas_items = {}
        self.ban_dang_keo = None
        self.vi_tri_keo = None

        self.bo_loc_ap_dung = False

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
    # GIAO DIỆN VÀ BỘ LỌC
    # =====================================================

    def _tao_bo_loc(self):
        """Tạo thanh lọc bàn theo ngày và giờ."""

        khung_loc = ttk.LabelFrame(
            self,
            text="Lọc trạng thái bàn theo thời gian",
            padding=8
        )

        khung_loc.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=5,
            pady=5
        )

        ttk.Label(
            khung_loc,
            text="Ngày (DD/MM/YYYY):"
        ).pack(side="left", padx=5)

        self.entry_ngay = ttk.Entry(
            khung_loc,
            textvariable=self.ngay_loc_var,
            width=14
        )
        self.entry_ngay.pack(side="left", padx=5)

        ttk.Label(
            khung_loc,
            text="Giờ:"
        ).pack(side="left", padx=5)

        danh_sach_gio = [
            f"{gio:02d}:{phut:02d}"
            for gio in range(24)
            for phut in (0, 30)
        ]

        self.combo_gio = ttk.Combobox(
            khung_loc,
            textvariable=self.gio_loc_var,
            values=danh_sach_gio,
            width=8,
            state="readonly"
        )
        self.combo_gio.pack(side="left", padx=5)

        ttk.Button(
            khung_loc,
            text="Lọc bàn",
            command=self.loc_ban_theo_thoi_gian
        ).pack(side="left", padx=10)

        ttk.Button(
            khung_loc,
            text="Hiện trạng hiện tại",
            command=self.hien_thi_trang_thai_thuc
        ).pack(side="left", padx=5)

    def _tao_giao_dien(self):
        """Tạo Canvas và thanh cuộn."""

        self.canvas = tk.Canvas(
            self,
            width=1100,
            height=650,
            bg="#F5F5F5",
            scrollregion=(0, 0, self.CHIEU_RONG, self.CHIEU_CAO)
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

        self.canvas.grid(row=1, column=0, sticky="nsew")
        thanh_doc.grid(row=1, column=1, sticky="ns")
        thanh_ngang.grid(row=2, column=0, sticky="ew")

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def _ve_khu_vuc(self):
        """Vẽ ba khu vực nhà hàng."""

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
        """Tạo vị trí mặc định cho bàn."""

        vi_tri_goc = {
            "Tầng 1": (40, 120),
            "Tầng 2": (520, 120),
            "Phòng VIP": (1000, 120)
        }

        x_goc, y_goc = vi_tri_goc[khu_vuc]

        cot = index % 2
        hang = index // 2

        return x_goc + cot * 205, y_goc + hang * 175

    # =====================================================
    # XỬ LÝ NHẤN ĐÚP
    # =====================================================

    def _xu_ly_nhan_doi(self, ban_hien_thi):
        """Xử lý nhấn đúp theo trạng thái bàn thật."""

        ban = self.quan_ly.tim_ban_theo_ma(
            ban_hien_thi.ma_ban
        )

        if ban is None:
            return

        trang_thai = str(ban.trang_thai).strip().lower()

        if trang_thai == "trong":
            if self.on_dat_ban:
                self.on_dat_ban(ban)

        elif trang_thai == "da dat":
            if self.on_checkin:
                self.on_checkin(ban)

        elif trang_thai == "dang phuc vu":
            if self.on_thanh_toan:
                self.on_thanh_toan(ban)

    # =====================================================
    # BỘ LỌC NGÀY GIỜ
    # =====================================================

    def loc_ban_theo_thoi_gian(self):
        """Lọc trạng thái bàn theo ngày và giờ được chọn."""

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
                "Ngày hoặc giờ không hợp lệ!\n"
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
        """Quay lại trạng thái thực tế của các bàn."""

        self.bo_loc_ap_dung = False
        self.hien_thi_ban()

    def _lay_trang_thai_theo_thoi_gian(
        self,
        ban,
        thoi_diem_chon
    ):
        """Xác định trạng thái bàn tại thời điểm được chọn."""

        if str(ban.trang_thai).strip().lower() == "bao tri":
            return "Bao tri"

        ma_ban = str(ban.ma_ban).strip().lower()

        for phieu in self.quan_ly.ds_phieu:

            trang_thai_phieu = str(
                getattr(
                    phieu,
                    "trang_thai_phieu",
                    getattr(phieu, "trang_thai", "")
                )
            ).strip().lower()

            if trang_thai_phieu not in (
                "da dat",
                "dang phuc vu"
            ):
                continue

            if getattr(phieu, "da_thanh_toan", False):
                continue

            try:
                thoi_diem_dat = datetime.strptime(
                    f"{phieu.ngay_dat} {phieu.gio_dat}",
                    "%d/%m/%Y %H:%M"
                )
            except (ValueError, AttributeError):
                continue

            thoi_diem_ket_thuc = (
                thoi_diem_dat + timedelta(minutes=105)
            )

            ds_ma_ban = {
                str(phieu.ban.ma_ban).strip().lower()
            }

            for ma_phu in getattr(phieu, "ds_ban_gop", []):
                ds_ma_ban.add(
                    str(ma_phu).strip().lower()
                )

            if (
                ma_ban in ds_ma_ban
                and thoi_diem_dat <= thoi_diem_chon
                < thoi_diem_ket_thuc
            ):
                if (
                    trang_thai_phieu == "dang phuc vu"
                    or str(ban.trang_thai).strip().lower()
                    == "dang phuc vu"
                ):
                    return "Dang phuc vu"

                return "Da dat"

        return "Trong"

    # =====================================================
    # HIỂN THỊ BÀN
    # =====================================================

    def hien_thi_ban(self):
        """Hiển thị danh sách bàn lên sơ đồ."""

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
            khu_vuc = ban.khu_vuc

            if khu_vuc not in self.KHU_VUC:
                khu_vuc = "Tầng 1"

            if ban.x is not None and ban.y is not None:
                x, y = ban.x, ban.y
            else:
                x, y = self._vi_tri_mac_dinh(
                    khu_vuc,
                    so_luong[khu_vuc]
                )

            ban_hien_thi = copy(ban)

            if thoi_diem_chon is not None:
                ban_hien_thi.trang_thai = (
                    self._lay_trang_thai_theo_thoi_gian(
                        ban,
                        thoi_diem_chon
                    )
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

            self._gan_su_kien_keo(widget)
            so_luong[khu_vuc] += 1

    # =====================================================
    # KÉO THẢ BÀN
    # =====================================================

    def _gan_su_kien_keo(self, widget):
        """Gắn sự kiện kéo thả và chuột phải cho thẻ bàn."""

        def gan(widget_con):
            widget_con.bind(
                "<Button-1>",
                self._bat_dau_keo,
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

            # Hỗ trợ chuột phụ trên một số hệ điều hành
            widget_con.bind(
                "<Button-2>",
                self._hien_menu_chuot_phai,
                add="+"
            )

            for child in widget_con.winfo_children():
                gan(child)

        gan(widget)

    def _tim_widget_ban(self, event):
        """Tìm mã bàn từ widget được nhấn."""

        widget = event.widget

        while widget is not None:
            for ma_ban, table_widget in self.widgets.items():
                if widget is table_widget:
                    return ma_ban

            widget = widget.master

        return None

    def _bat_dau_keo(self, event):
    """Bắt đầu kéo bàn, bỏ qua thao tác nhấn đúp."""

    if getattr(event, "num", None) == 1:
        ma_ban = self._tim_widget_ban(event)

        if ma_ban is None:
            return

        ban = self.quan_ly.tim_ban_theo_ma(ma_ban)

        if ban is None or str(ban.trang_thai).strip().lower() == "bao tri":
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
        self.vi_tri_keo = (x, y, chuot_x, chuot_y)

    def _dang_keo(self, event):
        """Di chuyển bàn theo chuột."""

        if self.ban_dang_keo is None:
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
        """Xác định khu vực bàn sau khi kéo."""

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
        """Lưu vị trí bàn sau khi thả."""

        if self.ban_dang_keo is None:
            return

        ma_ban = self.ban_dang_keo
        item = self.canvas_items[ma_ban]

        x, y = self.canvas.coords(item)
        khu_vuc = self._xac_dinh_khu_vuc(x, y)

        if khu_vuc is None:
            x_cu, y_cu, _, _ = self.vi_tri_keo
            self.canvas.coords(item, x_cu, y_cu)

        else:
            try:
                self.quan_ly.cap_nhat_vi_tri_ban(
                    ma_ban,
                    int(x),
                    int(y),
                    khu_vuc
                )

            except (ValueError, AttributeError) as loi:
                x_cu, y_cu, _, _ = self.vi_tri_keo
                self.canvas.coords(item, x_cu, y_cu)
                print(f"Lỗi cập nhật vị trí bàn: {loi}")

        self.ban_dang_keo = None
        self.vi_tri_keo = None

    # =====================================================
    # CÁC HÀM HỖ TRỢ CONTEXT MENU
    # =====================================================

    def _lay_ma_ban_phieu(self, phieu):
        """Lấy mã bàn chính của phiếu."""

        ban = getattr(phieu, "ban", None)

        if ban is None:
            return None

        return str(getattr(ban, "ma_ban", "")).strip()

    def _phieu_con_hieu_luc(self, phieu):
        """Kiểm tra phiếu còn hiệu lực."""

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
        """Tìm phiếu đang hoạt động của một bàn."""

        ma_ban = str(ma_ban).strip().lower()

        for phieu in self.quan_ly.ds_phieu:
            if not self._phieu_con_hieu_luc(phieu):
                continue

            ds_ma_ban = {
                self._lay_ma_ban_phieu(phieu).lower()
            }

            for ma_phu in getattr(phieu, "ds_ban_gop", []):
                ds_ma_ban.add(str(ma_phu).strip().lower())

            if ma_ban in ds_ma_ban:
                return phieu

        return None

    def _lay_ban_trong(self, bo_qua=None):
        """Lấy danh sách bàn đang trống."""

        bo_qua = str(bo_qua).strip().lower() if bo_qua else None

        ket_qua = []

        for ban in self.quan_ly.ds_ban:
            ma_ban = str(ban.ma_ban).strip()

            if ma_ban.lower() == bo_qua:
                continue

            if str(ban.trang_thai).strip().lower() == "trong":
                ket_qua.append(ban)

        return ket_qua

    def _mo_hop_chon(
        self,
        tieu_de,
        nhan,
        danh_sach,
        khi_chon
    ):
        """Tạo hộp thoại chọn một giá trị."""

        if not danh_sach:
            messagebox.showwarning(
                tieu_de,
                "Không có dữ liệu phù hợp để lựa chọn."
            )
            return

        cua_so = tk.Toplevel(self)
        cua_so.title(tieu_de)
        cua_so.geometry("380x160")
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
            width=38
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

        cua_so.wait_window()

    def _thong_bao_ket_qua(self, tieu_de, ket_qua):
        """Thông báo kết quả gọi nghiệp vụ."""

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
    # CONTEXT MENU - CHUỘT PHẢI
    # =====================================================

    def _hien_menu_chuot_phai(self, event):
        """Hiển thị menu thao tác nhanh tại vị trí con trỏ."""

        ma_ban = self._tim_widget_ban(event)

        if ma_ban is None:
            return

        ban = self.quan_ly.tim_ban_theo_ma(ma_ban)

        if ban is None:
            return

        menu = tk.Menu(self, tearoff=0)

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

        menu.add_command(
            label="Gia hạn giữ bàn (+15 phút)",
            command=lambda: self._gia_han_giu_ban(ma_ban)
        )

        menu.add_separator()

        menu.add_command(
            label="Xác nhận dọn xong",
            command=lambda: self._xac_nhan_don_xong(ma_ban)
        )

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

        return "break"

    # =====================================================
    # 2.3.1 - GỘP BÀN
    # =====================================================

    def _gop_ban(self, ma_ban):
        """Chọn phiếu khác để gộp chung hóa đơn."""

        phieu_chinh = self._tim_phieu_theo_ban(ma_ban)

        if phieu_chinh is None:
            messagebox.showwarning(
                "Gộp bàn",
                "Bàn này chưa có phiếu đặt đang hoạt động."
            )
            return

        ds_lua_chon = []

        for phieu in self.quan_ly.ds_phieu:
            if phieu is phieu_chinh:
                continue

            if not self._phieu_con_hieu_luc(phieu):
                continue

            ma_ban_khac = self._lay_ma_ban_phieu(phieu)

            if not ma_ban_khac:
                continue

            ds_lua_chon.append(
                (
                    f"Phiếu {phieu.ma_phieu} - Bàn {ma_ban_khac}",
                    phieu
                )
            )

        if not ds_lua_chon:
            messagebox.showwarning(
                "Gộp bàn",
                "Không có phiếu đặt khác phù hợp để gộp."
            )
            return

        def thuc_hien(phieu_phu):
            xac_nhan = messagebox.askyesno(
                "Xác nhận gộp bàn",
                f"Bạn có chắc muốn gộp phiếu "
                f"{phieu_phu.ma_phieu} vào phiếu "
                f"{phieu_chinh.ma_phieu} không?"
            )

            if not xac_nhan:
                return

            try:
                ket_qua = self.quan_ly.gop_ban(
                    phieu_chinh.ma_phieu,
                    phieu_phu.ma_phieu
                )

                self._thong_bao_ket_qua(
                    "Gộp bàn",
                    ket_qua
                )

            except Exception as loi:
                messagebox.showerror(
                    "Lỗi gộp bàn",
                    str(loi)
                )

        self._mo_hop_chon(
            "Gộp bàn",
            "Chọn phiếu muốn gộp:",
            ds_lua_chon,
            thuc_hien
        )

    # =====================================================
    # 2.3.2 - TÁCH BÀN
    # =====================================================

    def _tach_ban(self, ma_ban):
        """Mở form chọn món và bàn mới để tách."""

        phieu = self._tim_phieu_theo_ban(ma_ban)

        if phieu is None:
            messagebox.showwarning(
                "Tách bàn",
                "Bàn này chưa có phiếu đặt đang hoạt động."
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
        khung_mon.pack(fill="both", expand=True, padx=15, pady=5)

        khung_mon.columnconfigure(0, weight=1)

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
            ).grid(row=index, column=0, sticky="w", padx=5, pady=5)

            ttk.Label(
                khung_mon,
                text=str(so_luong)
            ).grid(row=index, column=1, padx=5)

            so_luong_var = tk.StringVar(value="0")

            spin = ttk.Spinbox(
                khung_mon,
                from_=0,
                to=so_luong,
                textvariable=so_luong_var,
                width=8
            )
            spin.grid(row=index, column=2, padx=5, pady=5)

            cac_o_so_luong.append(
                (ten_mon, so_luong_var, so_luong)
            )

        ttk.Label(
            cua_so,
            text="Chọn bàn nhận món:"
        ).pack(anchor="w", padx=15, pady=(10, 3))

        ds_hien_thi_ban = [
            (
                f"{ban.ma_ban} - {ban.so_ghe} ghế",
                ban.ma_ban
            )
            for ban in ds_ban_trong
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

        if ds_hien_thi_ban:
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
                        f"Số lượng tách món {ten_mon} không hợp lệ.",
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

            xac_nhan = messagebox.askyesno(
                "Xác nhận tách bàn",
                f"Chuyển {len(ds_mon_tach)} loại món "
                f"sang bàn {ma_ban_moi}?",
                parent=cua_so
            )

            if not xac_nhan:
                return

            try:
                ket_qua = self.quan_ly.tach_ban(
                    phieu.ma_phieu,
                    ds_mon_tach,
                    ma_ban_moi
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
    # 2.3.3 - ĐỔI BÀN
    # =====================================================

    def _doi_ban(self, ma_ban):
        """Chuyển toàn bộ phiếu sang một bàn trống khác."""

        phieu = self._tim_phieu_theo_ban(ma_ban)

        if phieu is None:
            messagebox.showwarning(
                "Đổi bàn",
                "Bàn này chưa có phiếu đặt đang hoạt động."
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
            xac_nhan = messagebox.askyesno(
                "Xác nhận đổi bàn",
                f"Chuyển phiếu {phieu.ma_phieu} "
                f"từ bàn {ma_ban} sang bàn {ma_ban_moi}?"
            )

            if not xac_nhan:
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
    # 2.3.4 - GIA HẠN GIỮ BÀN
    # =====================================================

    def _gia_han_giu_ban(self, ma_ban):
        """Gia hạn thời gian chờ thêm 15 phút."""

        phieu = self._tim_phieu_theo_ban(ma_ban)

        if phieu is None:
            messagebox.showwarning(
                "Gia hạn giữ bàn",
                "Không tìm thấy phiếu đặt đang hoạt động "
                "của bàn này."
            )
            return

        xac_nhan = messagebox.askyesno(
            "Gia hạn giữ bàn",
            f"Gia hạn thêm 15 phút cho phiếu "
            f"{phieu.ma_phieu}?"
        )

        if not xac_nhan:
            return

        try:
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
    # 2.3.5 - XÁC NHẬN DỌN BÀN XONG
    # =====================================================

    def _xac_nhan_don_xong(self, ma_ban):
        """Chuyển bàn từ Đang dọn về Trống."""

        ban = self.quan_ly.tim_ban_theo_ma(ma_ban)

        if ban is None:
            return

        if str(ban.trang_thai).strip().lower() != "dang don":
            messagebox.showwarning(
                "Xác nhận dọn bàn",
                "Chỉ có thể xác nhận dọn xong "
                "đối với bàn đang ở trạng thái Đang dọn."
            )
            return

        xac_nhan = messagebox.askyesno(
            "Xác nhận dọn bàn",
            f"Bạn xác nhận bàn {ma_ban} đã được dọn sạch?"
        )

        if not xac_nhan:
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
        """Làm mới sơ đồ bàn."""

        self.hien_thi_ban()
