
import tkinter as tk
from datetime import datetime


class TableWidget(tk.Frame):
    """
    Widget hiển thị thông tin bàn ăn.

    Chức năng:
    - Hiển thị mã bàn, loại bàn, số ghế, đơn giá.
    - Hiển thị đủ 7 trạng thái bằng màu sắc.
    - Hiển thị thời gian khách đã ngồi.
    - Đếm ngược thời gian chờ cọc và dọn dẹp.
    - Cảnh báo nhấp nháy khi khách trễ hẹn quá 15 phút.
    - Hỗ trợ hover và nhấn đúp.
    """

    STATUS_COLORS = {
        "trong": {
            "background": "#E8F5E9",
            "foreground": "#2E7D32"
        },
        "cho coc": {
            "background": "#FFF3E0",
            "foreground": "#EF6C00"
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
            "background": "#F3E5F5",
            "foreground": "#7B1FA2"
        },
        "dang don": {
            "background": "#E3F2FD",
            "foreground": "#1565C0"
        },
        "bao tri": {
            "background": "#212121",
            "foreground": "#FFFFFF"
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
        thoi_diem_cho_coc=None,
        thoi_diem_don=None,
        **kwargs
    ):
        super().__init__(
            master,
            bg="white",
            highlightthickness=1,
            highlightbackground="#BDBDBD",
            highlightcolor="#2196F3",
            bd=0,
            padx=10,
            pady=8,
            **kwargs
        )

        required_attributes = (
            "ma_ban",
            "so_ghe",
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
        self._blink = False

        self.thoi_diem_check_in = self._chuyen_datetime(
            thoi_diem_check_in
        )

        self.thoi_diem_dat = self._chuyen_datetime(
            thoi_diem_dat
        )

        # Nếu không truyền thời gian thì thử lấy từ đối tượng bàn.
        self.thoi_diem_cho_coc = self._chuyen_datetime(
            thoi_diem_cho_coc or self._lay_thuoc_tinh(
                "thoi_diem_cho_coc",
                "thoi_diem_tao",
                "thoi_gian_tao"
            )
        )

        self.thoi_diem_don = self._chuyen_datetime(
            thoi_diem_don or self._lay_thuoc_tinh(
                "thoi_diem_don",
                "thoi_diem_bat_dau_don",
                "thoi_diem_thanh_toan",
                "thoi_gian_don"
            )
        )

        self.status_color = self._lay_mau_trang_thai()

        self._create_widgets()
        self._bind_events()
        self._cap_nhat_thoi_gian()

        self.bind(
            "<Destroy>",
            self._on_destroy,
            add="+"
        )

    # =====================================================
    # XỬ LÝ DỮ LIỆU
    # =====================================================

    def _lay_thuoc_tinh(self, *ten_thuoc_tinh):
        """Lấy giá trị thuộc tính đầu tiên tồn tại trên bàn."""

        for ten in ten_thuoc_tinh:
            gia_tri = getattr(self.ban, ten, None)

            if gia_tri is not None:
                return gia_tri

        return None

    def _lay_trang_thai(self):
        """Chuẩn hóa trạng thái bàn."""

        trang_thai = str(
            getattr(self.ban, "trang_thai", "")
        ).strip().lower()

        trang_thai = " ".join(trang_thai.split())

        # Chuẩn hóa một số cách ghi trạng thái.
        cac_trang_thai = {
            "cho coc (tam khoa)": "cho coc",
            "chờ cọc": "cho coc",
            "chờ cọc (tạm khóa)": "cho coc",
            "đã đặt": "da dat",
            "đang phục vụ": "dang phuc vu",
            "chờ thanh toán": "cho thanh toan",
            "đang dọn": "dang don",
            "đang dọn dẹp": "dang don",
            "bảo trì": "bao tri",
            "trống": "trong"
        }

        return cac_trang_thai.get(
            trang_thai,
            trang_thai
        )

    def _lay_mau_trang_thai(self):
        """Lấy màu tương ứng trạng thái."""

        return self.STATUS_COLORS.get(
            self._lay_trang_thai(),
            {
                "background": "#EEEEEE",
                "foreground": "#616161"
            }
        )

    @staticmethod
    def _chuyen_datetime(gia_tri):
        """Chuyển dữ liệu thành datetime."""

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
        """Bàn không tính tiền; chỉ hiển thị phụ phí phòng VIP (nếu có)."""

        phu_phi = getattr(self.ban, "phu_phi", 0) or 0
        try:
            return f"{float(phu_phi):,.0f} đ" if float(phu_phi) > 0 else "Không"
        except (ValueError, TypeError):
            return str(phu_phi)

    @staticmethod
    def _format_khoang_thoi_gian(so_giay):
        """Đổi số giây thành giờ, phút, giây."""

        so_giay = max(0, int(so_giay))

        gio = so_giay // 3600
        phut = (so_giay % 3600) // 60
        giay = so_giay % 60

        if gio > 0:
            return f"{gio} giờ {phut} phút"

        if phut > 0:
            return f"{phut} phút {giay} giây"

        return f"{giay} giây"

    # =====================================================
    # TẠO GIAO DIỆN
    # =====================================================

    def _create_widgets(self):
        """Tạo các thành phần trên thẻ bàn."""

        mau_nen = self.status_color["background"]

        self.configure(bg=mau_nen)

        self.lbl_ma_ban = tk.Label(
            self,
            text=f"BÀN {self.ban.ma_ban}",
            font=("Arial", 13, "bold"),
            bg=mau_nen,
            fg="#263238"
        )
        self.lbl_ma_ban.pack(
            anchor="w",
            pady=(0, 3)
        )

        loai_ban = self._lay_loai_ban()

        self.lbl_loai_ban = tk.Label(
            self,
            text=f"Loại bàn: {loai_ban}",
            font=("Arial", 9),
            bg=mau_nen,
            fg="#455A64"
        )
        self.lbl_loai_ban.pack(anchor="w")

        self.lbl_so_ghe = tk.Label(
            self,
            text=f"Số ghế: {self.ban.so_ghe}",
            font=("Arial", 10),
            bg=mau_nen,
            fg="#455A64"
        )
        self.lbl_so_ghe.pack(
            anchor="w",
            pady=2
        )

        self.lbl_don_gia = tk.Label(
            self,
            text=f"Phụ phí: {self._format_price()}",
            font=("Arial", 9),
            bg=mau_nen,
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
            bg=mau_nen,
            fg=self.status_color["foreground"],
            padx=5,
            pady=4
        )
        self.lbl_trang_thai.pack(
            anchor="w",
            pady=(4, 0),
            fill="x"
        )

        self.lbl_thoi_gian = tk.Label(
            self,
            text="",
            font=("Arial", 9, "bold"),
            bg=mau_nen,
            fg="#455A64",
            justify="left",
            wraplength=155
        )

    def _lay_loai_ban(self):
        """Lấy loại bàn Thường hoặc VIP."""

        loai_ban = self._lay_thuoc_tinh(
            "loai_ban",
            "ten_loai",
            "loai"
        )

        if loai_ban:
            return str(loai_ban)

        ten_lop = type(self.ban).__name__.lower()

        if "vip" in ten_lop:
            return "VIP"

        return "Thường"

    # =====================================================
    # CẬP NHẬT MÀU SẮC VÀ TRẠNG THÁI
    # =====================================================

    def cap_nhat_trang_thai(self):
        """
        Cập nhật màu sắc khi trạng thái bàn thay đổi.
        Có thể được CanvasBan gọi sau khi làm mới dữ liệu.
        """

        self.status_color = self._lay_mau_trang_thai()

        mau_nen = self.status_color["background"]
        mau_chu = self.status_color["foreground"]

        self.configure(bg=mau_nen)

        self.lbl_ma_ban.configure(bg=mau_nen)
        self.lbl_loai_ban.configure(bg=mau_nen)
        self.lbl_so_ghe.configure(bg=mau_nen)
        self.lbl_don_gia.configure(bg=mau_nen)

        self.lbl_trang_thai.configure(
            text=f"● {self.ban.trang_thai}",
            bg=mau_nen,
            fg=mau_chu
        )

        self.lbl_thoi_gian.configure(bg=mau_nen)

        self._cap_nhat_thoi_gian()

    def cap_nhat_thong_tin(self, ban=None):
        """Cập nhật thông tin bàn khi dữ liệu thay đổi."""

        if ban is not None:
            self.ban = ban

        self.lbl_ma_ban.configure(
            text=f"BÀN {self.ban.ma_ban}"
        )

        self.lbl_loai_ban.configure(
            text=f"Loại bàn: {self._lay_loai_ban()}"
        )

        self.lbl_so_ghe.configure(
            text=f"Số ghế: {self.ban.so_ghe}"
        )

        self.lbl_don_gia.configure(
            text=f"Phụ phí: {self._format_price()}"
        )

        self.cap_nhat_trang_thai()

    # =====================================================
    # SỰ KIỆN CHUỘT
    # =====================================================

    def _bind_events(self):
        """Gắn sự kiện hover và nhấn đúp."""

        widgets = [
            self,
            self.lbl_ma_ban,
            self.lbl_loai_ban,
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

    def _on_mouse_enter(self, event):
        self._is_hovered = True
        self._update_border()

    def _on_mouse_leave(self, event):
        self.after_idle(self._check_hover)

    def _check_hover(self):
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
        """Xử lý nhấn đúp vào bàn."""

        callback = (
            self.on_double_click_callback
            or self.on_double_click
        )

        if callback:
            callback(self.ban)

        return "break"

    # =====================================================
    # ĐỒNG HỒ VÀ CẢNH BÁO
    # =====================================================

    def _lay_thoi_diem_cho_coc(self):
        if self.thoi_diem_cho_coc is not None:
            return self.thoi_diem_cho_coc

        return self._chuyen_datetime(
            self._lay_thuoc_tinh(
                "thoi_diem_cho_coc",
                "thoi_diem_tao",
                "thoi_gian_tao"
            )
        )

    def _lay_thoi_diem_don(self):
        if self.thoi_diem_don is not None:
            return self.thoi_diem_don

        return self._chuyen_datetime(
            self._lay_thuoc_tinh(
                "thoi_diem_don",
                "thoi_diem_bat_dau_don",
                "thoi_diem_thanh_toan",
                "thoi_gian_don"
            )
        )

    def _cap_nhat_thoi_gian(self):
        """Cập nhật đồng hồ và cảnh báo mỗi giây."""

        if not self.winfo_exists():
            return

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

        # ---------------------------------------------
        # 1. BÀN ĐANG PHỤC VỤ
        # ---------------------------------------------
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

        # ---------------------------------------------
        # 2. BÀN ĐÃ ĐẶT
        # ---------------------------------------------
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
                            "⚠ TRỄ HẸN!\n"
                            f"Đã trễ {int(so_phut_tre)} phút"
                        )

                        self._blink = not self._blink

                        if self._blink:
                            mau_chu = "#D32F2F"
                        else:
                            mau_chu = "#FFFFFF"

                    else:
                        hien_thi = "Đã đến giờ hẹn"
                        mau_chu = "#F9A825"

        # ---------------------------------------------
        # 3. BÀN CHỜ CỌC - ĐẾM NGƯỢC 20 PHÚT
        # ---------------------------------------------
        elif trang_thai == "cho coc":

            thoi_diem_bat_dau = self._lay_thoi_diem_cho_coc()

            if thoi_diem_bat_dau is not None:
                da_qua = (
                    bay_gio - thoi_diem_bat_dau
                ).total_seconds()

                con_lai = 20 * 60 - da_qua

                if con_lai > 0:
                    hien_thi = (
                        "Chờ cọc: "
                        + self._format_khoang_thoi_gian(con_lai)
                    )
                    mau_chu = "#EF6C00"
                else:
                    hien_thi = "Đã hết thời gian chờ cọc"
                    mau_chu = "#D32F2F"
            else:
                hien_thi = "Đang chờ khách đặt cọc"
                mau_chu = "#EF6C00"

        # ---------------------------------------------
        # 4. BÀN ĐANG DỌN - ĐẾM NGƯỢC 10 PHÚT
        # ---------------------------------------------
        elif trang_thai == "dang don":

            thoi_diem_bat_dau = self._lay_thoi_diem_don()

            if thoi_diem_bat_dau is not None:
                da_qua = (
                    bay_gio - thoi_diem_bat_dau
                ).total_seconds()

                con_lai = 10 * 60 - da_qua

                if con_lai > 0:
                    hien_thi = (
                        "Đang dọn: "
                        + self._format_khoang_thoi_gian(con_lai)
                    )
                    mau_chu = "#1565C0"
                else:
                    hien_thi = "Đã đủ 10 phút - Chờ xác nhận"
                    mau_chu = "#1565C0"
            else:
                hien_thi = "Đang dọn dẹp"
                mau_chu = "#1565C0"

        # ---------------------------------------------
        # HIỂN THỊ THỜI GIAN
        # ---------------------------------------------
        if hien_thi:
            self.lbl_thoi_gian.configure(
                text=hien_thi,
                fg=mau_chu
            )

            if not self.lbl_thoi_gian.winfo_manager():
                self.lbl_thoi_gian.pack(
                    anchor="w",
                    pady=(4, 0),
                    fill="x"
                )
        else:
            self.lbl_thoi_gian.pack_forget()

        # Nhấp nháy cần cập nhật mỗi 500ms.
        # Các đồng hồ khác cập nhật mỗi giây.
        if trang_thai == "da dat" and (
            self.thoi_diem_dat is not None
            and (bay_gio - self.thoi_diem_dat).total_seconds() > 900
        ):
            thoi_gian_cap_nhat = 500
        else:
            thoi_gian_cap_nhat = 1000

        self._timer_id = self.after(
            thoi_gian_cap_nhat,
            self._cap_nhat_thoi_gian
        )

    # =====================================================
    # CẬP NHẬT THỜI ĐIỂM TỪ CANVASBAN
    # =====================================================

    def cap_nhat_thong_tin_thoi_gian(
        self,
        thoi_diem_check_in=None,
        thoi_diem_dat=None,
        thoi_diem_cho_coc=None,
        thoi_diem_don=None
    ):
        """Cập nhật các mốc thời gian từ CanvasBan."""

        self.thoi_diem_check_in = self._chuyen_datetime(
            thoi_diem_check_in
        )

        self.thoi_diem_dat = self._chuyen_datetime(
            thoi_diem_dat
        )

        if thoi_diem_cho_coc is not None:
            self.thoi_diem_cho_coc = self._chuyen_datetime(
                thoi_diem_cho_coc
            )

        if thoi_diem_don is not None:
            self.thoi_diem_don = self._chuyen_datetime(
                thoi_diem_don
            )

        self._cap_nhat_thoi_gian()

    # =====================================================
    # HỦY BỘ HẸN GIỜ KHI XÓA WIDGET
    # =====================================================

    def _on_destroy(self, event):
        if event.widget is not self:
            return

        if self._timer_id is not None:
            try:
                self.after_cancel(self._timer_id)
            except tk.TclError:
                pass

            self._timer_id = None
