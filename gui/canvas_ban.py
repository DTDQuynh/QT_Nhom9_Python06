
import tkinter as tk
from tkinter import ttk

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

        self._tao_giao_dien()
        self._ve_khu_vuc()
        self.hien_thi_ban()

    def _tao_giao_dien(self):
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

        self.canvas.grid(row=0, column=0, sticky="nsew")
        thanh_doc.grid(row=0, column=1, sticky="ns")
        thanh_ngang.grid(row=1, column=0, sticky="ew")

        self.grid_rowconfigure(0, weight=1)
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

    def _xu_ly_nhan_doi(self, ban):
        """Xử lý nhấn đúp theo trạng thái bàn."""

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

            widget = TableWidget(
                self.canvas,
                ban,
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
                "<Button-1>", self._bat_dau_keo, add="+"
            )
            widget_con.bind(
                "<B1-Motion>", self._dang_keo, add="+"
            )
            widget_con.bind(
                "<ButtonRelease-1>", self._ket_thuc_keo, add="+"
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
            (b for b in self.quan_ly.ds_ban if b.ma_ban == ma_ban),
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

        x_moi = max(0, min(x_moi, self.CHIEU_RONG - 180))
        y_moi = max(0, min(y_moi, self.CHIEU_CAO - 145))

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

            if x1 <= tam_x <= x2 and y1 <= tam_y <= y2:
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