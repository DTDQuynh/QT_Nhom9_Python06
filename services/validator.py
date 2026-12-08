
import re
from datetime import datetime


def kiem_tra_sdt(sdt):
    """Kiểm tra số điện thoại Việt Nam gồm 10 chữ số."""
    if not isinstance(sdt, str):
        return False

    sdt = sdt.strip()
    return bool(re.fullmatch(r"0[35789]\d{8}", sdt))


def kiem_tra_email(email):
    """Kiểm tra email; cho phép bỏ trống."""
    if email is None or not str(email).strip():
        return True

    email = str(email).strip()
    mau = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return bool(re.fullmatch(mau, email))


def kiem_tra_ngay(ngay):
    """Kiểm tra ngày theo định dạng DD/MM/YYYY."""
    try:
        datetime.strptime(str(ngay).strip(), "%d/%m/%Y")
        return True
    except (ValueError, TypeError):
        return False


def kiem_tra_gio(gio):
    """Kiểm tra giờ theo định dạng HH:MM."""
    try:
        datetime.strptime(str(gio).strip(), "%H:%M")
        return True
    except (ValueError, TypeError):
        return False


def kiem_tra_so_nguyen(value, toi_thieu=0):
    try:
        so = int(value)
        return so >= toi_thieu
    except (ValueError, TypeError):
        return False


def kiem_tra_gia_tien(value):
    try:
        so = float(value)
        return so >= 0
    except (ValueError, TypeError):
        return False


def lam_sach_chuoi(value):
    if value is None:
        return ""
    return " ".join(str(value).strip().split())
