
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

        # Trạng thái bộ lọc ngày giờ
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

    def _xu_ly_nhan_doi(self, ban_hien_thi):
        """Xử lý nhấn đúp theo trạng thái bàn thật."""

        # Lấy bàn thật từ mã bàn, tránh thao tác trên bản sao hiển thị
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
        """
        Xác định trạng thái bàn tại thời điểm được chọn.

        Thời gian sử dụng bàn:
        90 phút phục vụ + 15 phút đệm.
        """

        if ban.trang_thai == "Bao tri":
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

            # Chỉ xét phiếu đã xác nhận hoặc đang phục vụ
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

            # Xác định các bàn thuộc phiếu, kể cả bàn đã gộp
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
                    or ban.trang_thai == "Dang phuc vu"
                ):
                    return "Dang phuc vu"

                return "Da dat"

        return "Trong"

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

            # Tạo bản sao để không thay đổi dữ liệu bàn thật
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

    def _gan_su_kien_keo(self, widget):
        """Gắn sự kiện kéo thả cho thẻ bàn."""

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
        """Bắt đầu kéo bàn."""

        ma_ban = self._tim_widget_ban(event)

        if ma_ban is None:
            return

        ban = next(
            (
                b for b in self.quan_ly.ds_ban
                if b.ma_ban == ma_ban
            ),
            None
        )

        if ban is None or ban.trang_thai == "Bao tri":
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

    def lam_moi(self):
        """Làm mới sơ đồ bàn."""

        self.hien_thi_ban()
