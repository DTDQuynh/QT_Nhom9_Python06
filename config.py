
import os

# 1. Cau hinh duong dan tuong doi
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

# Tu dong tao thu muc data neu chua ton tai
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# Duong dan den cac file du lieu JSON
FILE_BAN = os.path.join(DATA_DIR, "ban.json")
FILE_KHACH_HANG = os.path.join(DATA_DIR, "khach_hang.json")
FILE_PHIEU_DAT = os.path.join(DATA_DIR, "phieu_dat.json")
FILE_THUC_DON = os.path.join(DATA_DIR, "thuc_don.json")
FILE_USERS = os.path.join(DATA_DIR, "users.json")


# 2. Cau hinh cua so ung dung
APP_TITLE = "HỆ THỐNG QUẢN LÝ ĐẶT BÀN NHÀ HÀNG - NHÓM 9"
WINDOW_SIZE = "1180x720"
WINDOW_MIN_SIZE = (1024, 600)


# 3. Bang mau 7 trang thai ban an
STATUS_COLORS = {
    "Trong": {
        "bg": "#D1FAE5",
        "fg": "#065F46",
        "border": "#059669",
        "label": "🟢 Trống"
    },

    "Cho coc": {
        "bg": "#FFEDD5",
        "fg": "#9A3412",
        "border": "#EA580C",
        "label": "🟠 Chờ cọc"
    },

    "Da dat": {
        "bg": "#FEF3C7",
        "fg": "#92400E",
        "border": "#D97706",
        "label": "🟡 Đã đặt"
    },

    "Dang phuc vu": {
        "bg": "#FEE2E2",
        "fg": "#991B1B",
        "border": "#DC2626",
        "label": "🔴 Đang phục vụ"
    },

    "Cho thanh toan": {
        "bg": "#DBEAFE",
        "fg": "#1E40AF",
        "border": "#2563EB",
        "label": "🔵 Chờ thanh toán"
    },

    "Dang don": {
        "bg": "#EDE9FE",
        "fg": "#5B21B6",
        "border": "#7C3AED",
        "label": "🟣 Đang dọn"
    },

    "Bao tri": {
        "bg": "#F1F5F9",
        "fg": "#475569",
        "border": "#64748B",
        "label": "⚪ Bảo trì"
    }
}


# Cac mau trang thai cu (giu tuong thich voi giao dien cu)
MAU_BAN_TRONG = "#10B981"
MAU_BAN_DA_DAT = "#F59E0B"
MAU_BAN_PHUC_VU = "#EF4444"
MAU_BAN_BAO_TRI = "#94A3B8"


# 4. Mau sac giao dien chinh
COLOR_PRIMARY = "#0F172A"
COLOR_SIDEBAR = "#1E293B"
COLOR_BACKGROUND = "#F8FAFC"
COLOR_CARD = "#FFFFFF"

# Mau nut bam
COLOR_ACCENT = "#2563EB"
COLOR_ACCENT_HOVER = "#1D4ED8"
COLOR_SUCCESS = "#10B981"
COLOR_DANGER = "#DC2626"
COLOR_WARNING = "#D97706"

# Mau chu va vien
COLOR_TEXT_MAIN = "#0F172A"
COLOR_TEXT_MUTED = "#64748B"
COLOR_BORDER = "#E2E8F0"


# 5. Cau hinh font chu
FONT_TITLE = ("Segoe UI", 16, "bold")
FONT_HEADER = ("Segoe UI", 12, "bold")
FONT_SUBHEADER = ("Segoe UI", 11, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_BODY_BOLD = ("Segoe UI", 10, "bold")
FONT_BUTTON = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)
