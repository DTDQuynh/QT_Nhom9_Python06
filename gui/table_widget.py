
import tkinter as tk
from datetime import datetime


class TableWidget(tk.Frame):
    """
    Custom Widget hiển thị thông tin một bàn ăn.

    Chức năng:
    - Hiển thị mã bàn, số ghế, đơn giá và trạng thái.
    - Thay đổi màu viền khi di chuột vào thẻ.
    - Nhấn đúp để mở chức năng tương ứng.
    - Hiển thị thời gian khách đã ngồi.
    - Đếm ngược thời gian đến giờ đặt bàn.
    - Cảnh báo khách trễ hẹn quá 15 phút.
    """

    STATUS_COLORS = {
        "trong": {
            "background": "#E8F5E9",
            "foreground": "#2E7D32"
        },
        "da dat": {
            "background": "#FFF8E1",
            "foreground": "#F9A825"
        },
        "dang phuc vu": {
            "background": "#FFEBEE",
            "foreground": "#C62828"
        },
        "cho thanh toan": {
            "background": "#E3F2FD",
            "foreground": "#1565C0"
        },
        "dang don": {
            "background": "#F3E5F5",
            "foreground": "#7B1FA2"
        },
        "bao tri": {
            "background": "#EEEEEE",
            "foreground": "#616161"
        }
    }

    def __init__(
        self,
        master,
        ban,
        on_double_click=None,
        on_double_click_callback=None,
        thoi_diem_check_in=None,
        thoi_diem_dat=None,
        **kwargs
    ):
        super().__init__(
            master,
            bg="white",
            highlightthickness=1,
            highlightbackground="#BDBDBD",
            highlightcolor="#2196F3",
            bd=0,
            padx=12,
            pady=8,
            **kwargs
        )

        required_attributes = (
            "ma_ban",
            "so_ghe",
            "don_gia_ban",
            "trang_thai"
        )

        for attribute in required_attributes:
            if not hasattr(ban, attribute):
                raise AttributeError(
                    f"Đối tượng bàn thiếu thuộc tính: {attribute}"
                )

        self.ban = ban

        self.on_double_click = on_double_click
        self.on_double_click_callback = (
            on_double_click_callback or on_double_click
        )

        self._is_hovered = False
        self._timer_id = None

        self.thoi_diem_check_in = self._chuyen_datetime(
            thoi_diem_check_in
        )

        self.thoi_diem_dat = self._chuyen_datetime(
            thoi_diem_dat
        )

        self.status_color = self.STATUS_COLORS.get(
            self._lay_trang_thai(),
            {
                "background": "#EEEEEE",
                "foreground": "#616161"
            }
        )

        self._create_widgets()
        self._bind_events()
        self._cap_nhat_thoi_gian()

        self.bind(
            "<Destroy>",
            self._on_destroy,
            add="+"
        )

    def _lay_trang_thai(self):
        """Chuẩn hóa trạng thái bàn."""

        return " ".join(
            str(self.ban.trang_thai).strip().lower().split()
        )

    @staticmethod
    def _chuyen_datetime(gia_tri):
        """Chuyển dữ liệu thời gian thành datetime."""

        if gia_tri is None:
            return None

        if isinstance(gia_tri, datetime):
            return gia_tri

        if not isinstance(gia_tri, str):
            return None

        gia_tri = gia_tri.strip()

        if not gia_tri:
            return None

        try:
            return datetime.fromisoformat(gia_tri)
        except ValueError:
            pass

        cac_dinh_dang = (
            "%d/%m/%Y %H:%M",
            "%d/%m/%Y %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d %H:%M:%S"
        )

        for dinh_dang in cac_dinh_dang:
            try:
                return datetime.strptime(
                    gia_tri,
                    dinh_dang
                )
            except ValueError:
                continue

        return None

    def _format_price(self):
        """Định dạng đơn giá bàn."""

        return f"{self.ban.don_gia_ban:,.0f} đ"

    def _create_widgets(self):
        """Tạo các thành phần trên thẻ bàn."""

        self.lbl_ma_ban = tk.Label(
            self,
            text=f"BÀN {self.ban.ma_ban}",
            font=("Arial", 13, "bold"),
            bg="white",
            fg="#263238"
        )
        self.lbl_ma_ban.pack(
            anchor="w",
            pady=(0, 5)
        )

        self.lbl_so_ghe = tk.Label(
            self,
            text=f"Số ghế: {self.ban.so_ghe}",
            font=("Arial", 10),
            bg="white",
            fg="#455A64"
        )
        self.lbl_so_ghe.pack(
            anchor="w",
            pady=2
        )

        self.lbl_don_gia = tk.Label(
            self,
            text=f"Đơn giá: {self._format_price()}",
            font=("Arial", 10),
            bg="white",
            fg="#455A64"
        )
        self.lbl_don_gia.pack(
            anchor="w",
            pady=2
        )

        self.lbl_trang_thai = tk.Label(
            self,
            text=f"● {self.ban.trang_thai}",
            font=("Arial", 10, "bold"),
            bg=self.status_color["background"],
            fg=self.status_color["foreground"],
            padx=6,
            pady=4
        )
        self.lbl_trang_thai.pack(
            anchor="w",
            pady=(6, 0),
            fill="x"
        )

        self.lbl_thoi_gian = tk.Label(
            self,
            text="",
            font=("Arial", 9, "bold"),
            bg="white",
            fg="#455A64",
            justify="left",
            wraplength=155
        )

    def _bind_events(self):
        """Gắn sự kiện hover và nhấn đúp."""

        widgets = [
            self,
            self.lbl_ma_ban,
            self.lbl_so_ghe,
            self.lbl_don_gia,
            self.lbl_trang_thai,
            self.lbl_thoi_gian
        ]

        for widget in widgets:
            widget.bind(
                "<Enter>",
                self._on_mouse_enter,
                add="+"
            )

            widget.bind(
                "<Leave>",
                self._on_mouse_leave,
                add="+"
            )

            widget.bind(
                "<Double-Button-1>",
                self._on_double_click,
                add="+"
            )

    @staticmethod
    def _format_khoang_thoi_gian(so_giay):
        """Đổi số giây thành giờ và phút."""

        so_giay = max(0, int(so_giay))

        gio = so_giay // 3600
        phut = (so_giay % 3600) // 60

        if gio > 0:
            return f"{gio} giờ {phut} phút"

        return f"{phut} phút"

    def _cap_nhat_thoi_gian(self):
        """Cập nhật thời gian ngồi hoặc thời gian đặt bàn."""

        if not self.winfo_exists():
            return

        # Hủy bộ hẹn giờ cũ để tránh tạo nhiều lịch cập nhật
        if self._timer_id is not None:
            try:
                self.after_cancel(self._timer_id)
            except tk.TclError:
                pass

            self._timer_id = None

        trang_thai = self._lay_trang_thai()

        hien_thi = ""
        mau_chu = "#455A64"

        bay_gio = datetime.now()

        # Bàn đang phục vụ
        if trang_thai == "dang phuc vu":

            if self.thoi_diem_check_in is not None:
                so_giay = (
                    bay_gio - self.thoi_diem_check_in
                ).total_seconds()

                hien_thi = (
                    "Đã ngồi: "
                    + self._format_khoang_thoi_gian(so_giay)
                )

                mau_chu = "#C62828"

        # Bàn đã đặt
        elif trang_thai == "da dat":

            if self.thoi_diem_dat is not None:
                so_giay = (
                    self.thoi_diem_dat - bay_gio
                ).total_seconds()

                if so_giay > 0:
                    hien_thi = (
                        "Còn "
                        + self._format_khoang_thoi_gian(so_giay)
                        + " đến giờ hẹn"
                    )

                    mau_chu = "#F9A825"

                else:
                    so_phut_tre = abs(so_giay) / 60

                    if so_phut_tre > 15:
                        hien_thi = (
                            "⚠ TRỄ HẸN 15P\n"
                            f"Đã trễ {int(so_phut_tre)} phút"
                        )

                        mau_chu = "#D32F2F"

                    else:
                        hien_thi = "Đã đến giờ hẹn"

                        mau_chu = "#F9A825"

        if hien_thi:
            self.lbl_thoi_gian.configure(
                text=hien_thi,
                fg=mau_chu
            )

            if not self.lbl_thoi_gian.winfo_manager():
                self.lbl_thoi_gian.pack(
                    anchor="w",
                    pady=(5, 0),
                    fill="x"
                )

        else:
            self.lbl_thoi_gian.pack_forget()

        # Cập nhật lại sau mỗi phút
        self._timer_id = self.after(
            60000,
            self._cap_nhat_thoi_gian
        )

    def cap_nhat_thong_tin_thoi_gian(
        self,
        thoi_diem_check_in=None,
        thoi_diem_dat=None
    ):
        """Cập nhật thời gian từ CanvasBan."""

        self.thoi_diem_check_in = self._chuyen_datetime(
            thoi_diem_check_in
        )

        self.thoi_diem_dat = self._chuyen_datetime(
            thoi_diem_dat
        )

        self._cap_nhat_thoi_gian()

    def _on_mouse_enter(self, event):
        """Khi chuột đi vào thẻ bàn."""

        self._is_hovered = True
        self._update_border()

    def _on_mouse_leave(self, event):
        """Kiểm tra vị trí chuột trước khi bỏ hover."""

        self.after_idle(self._check_hover)

    def _check_hover(self):
        """Kiểm tra chuột còn nằm trong thẻ bàn không."""

        if not self.winfo_exists():
            return

        widget = self.winfo_containing(
            self.winfo_pointerx(),
            self.winfo_pointery()
        )

        inside = False

        while widget is not None:
            if widget is self:
                inside = True
                break

            widget = widget.master

        self._is_hovered = inside
        self._update_border()

    def _update_border(self):
        """Cập nhật màu viền khi hover."""

        if self._is_hovered:
            self.configure(
                highlightbackground="#2196F3",
                highlightthickness=3
            )
        else:
            self.configure(
                highlightbackground="#BDBDBD",
                highlightthickness=1
            )

    def _on_double_click(self, event):
        """Xử lý nhấn đúp."""

        callback = (
            self.on_double_click_callback
            or self.on_double_click
        )

        if callback:
            callback(self.ban)

        return "break"

    def _on_destroy(self, event):
        """Hủy bộ hẹn giờ khi thẻ bàn bị xóa."""

        if event.widget is not self:
            return

        if self._timer_id is not None:
            try:
                self.after_cancel(self._timer_id)
            except tk.TclError:
                pass

            self._timer_id = None
