
import json
import re
import unicodedata
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from config import FILE_THUC_DON

MENU_MAC_DINH = [
    {
        "ma_mon": "TD01",
        "ten_mon": "Gỏi ngó sen tôm thịt",
        "don_gia": 95000,
        "danh_muc": "Khai vị"
    },
    {
        "ma_mon": "TD02",
        "ten_mon": "Súp cua",
        "don_gia": 65000,
        "danh_muc": "Khai vị"
    },
    {
        "ma_mon": "TD03",
        "ten_mon": "Lẩu hải sản",
        "don_gia": 250000,
        "danh_muc": "Món chính"
    },
    {
        "ma_mon": "TD04",
        "ten_mon": "Bò lúc lắc khoai tây",
        "don_gia": 160000,
        "danh_muc": "Món chính"
    },
    {
        "ma_mon": "TD05",
        "ten_mon": "Cơm chiên hải sản",
        "don_gia": 120000,
        "danh_muc": "Món chính"
    },
    {
        "ma_mon": "TD06",
        "ten_mon": "Rau câu dừa",
        "don_gia": 35000,
        "danh_muc": "Tráng miệng"
    },
    {
        "ma_mon": "TD07",
        "ten_mon": "Trái cây theo mùa",
        "don_gia": 50000,
        "danh_muc": "Tráng miệng"
    },
    {
        "ma_mon": "TD08",
        "ten_mon": "Nước suối",
        "don_gia": 15000,
        "danh_muc": "Đồ uống"
    },
    {
        "ma_mon": "TD09",
        "ten_mon": "Nước cam",
        "don_gia": 40000,
        "danh_muc": "Đồ uống"
    },
    {
        "ma_mon": "TD10",
        "ten_mon": "Trà đá",
        "don_gia": 10000,
        "danh_muc": "Đồ uống"
    }
]

def _lam_sach_chuoi(value):
    if value is None:
        return ""

    text = unicodedata.normalize("NFC", str(value))
    text = re.sub(r"\s+", " ", text)

    return text.strip(" \t\r\n-:|")

def _chuan_hoa_mon(item, index=1):
    if not isinstance(item, dict):
        return None

    ma = _lam_sach_chuoi(
        item.get("ma_mon")
        or item.get("code")
        or f"TD{index:02d}"
    )

    ten = _lam_sach_chuoi(
        item.get("ten_mon")
        or item.get("name")
        or item.get("title")
    )

    raw_price = item.get(
        "don_gia",
        item.get("price", item.get("gia", 0))
    )

    if isinstance(raw_price, str):
        raw_price = re.sub(r"[^\d]", "", raw_price)

    try:
        gia = int(float(raw_price))
    except (TypeError, ValueError):
        return None

    danh_muc = _lam_sach_chuoi(
        item.get("danh_muc")
        or item.get("category")
        or "Món chính"
    )

    if not ma or not ten or gia <= 0:
        return None

    return {
        "ma_mon": ma,
        "ten_mon": ten,
        "don_gia": gia,
        "danh_muc": danh_muc or "Món chính"
    }


def lam_sach_danh_sach_thuc_don(danh_sach):
    """
    Chuẩn hóa dữ liệu thực đơn:
    - Chuẩn hóa Unicode tiếng Việt.
    - Loại bỏ khoảng trắng thừa.
    - Loại món không có mã, tên hoặc giá hợp lệ.
    - Loại món trùng mã hoặc trùng tên.
    """

    ket_qua = []
    ma_da_co = set()
    ten_da_co = set()

    for i, item in enumerate(danh_sach or [], start=1):
        mon = _chuan_hoa_mon(item, i)

        if mon is None:
            continue

        key_ma = mon["ma_mon"].casefold()
        key_ten = mon["ten_mon"].casefold()

        if key_ma in ma_da_co or key_ten in ten_da_co:
            continue

        ma_da_co.add(key_ma)
        ten_da_co.add(key_ten)

        ket_qua.append(mon)

    return ket_qua


def _ghi_json(danh_sach):
    path = Path(FILE_THUC_DON)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    tam = path.with_suffix(
        path.suffix + ".tmp"
    )

    with open(tam, "w", encoding="utf-8") as f:
        json.dump(
            danh_sach,
            f,
            ensure_ascii=False,
            indent=4
        )

    tam.replace(path)



def lay_danh_sach_thuc_don():
    """
    Đọc thực đơn từ data/thuc_don.json.
    Nếu file không tồn tại, rỗng hoặc lỗi JSON
    thì tự động nạp thực đơn mặc định.
    """

    path = Path(FILE_THUC_DON)

    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        ds = lam_sach_danh_sach_thuc_don(raw)

        if ds:
            return ds

    except (
        FileNotFoundError,
        json.JSONDecodeError,
        OSError,
        TypeError
    ):
        pass

    ds = lam_sach_danh_sach_thuc_don(
        MENU_MAC_DINH
    )

    _ghi_json(ds)

    return ds


def luu_danh_sach_thuc_don(danh_sach):
    ds = lam_sach_danh_sach_thuc_don(
        danh_sach
    )

    _ghi_json(ds)

    return ds

def loc_mon_theo_danh_muc(danh_muc):
    ds = lay_danh_sach_thuc_don()

    if (
        not danh_muc
        or danh_muc.strip().lower()
        in ("tất cả", "tat ca", "all")
    ):
        return ds

    khoa = _lam_sach_chuoi(
        danh_muc
    ).casefold()

    return [
        mon for mon in ds
        if mon["danh_muc"].casefold() == khoa
    ]



def tim_mon_theo_ma(ma_mon):
    khoa = _lam_sach_chuoi(
        ma_mon
    ).casefold()

    return next(
        (
            mon for mon in lay_danh_sach_thuc_don()
            if mon["ma_mon"].casefold() == khoa
        ),
        None
    )


def _tach_gia(text):
    digits = re.sub(r"[^\d]", "", text or "")

    return int(digits) if digits else 0


def phan_tich_html_thuc_don(html):
    """
    Phân tích HTML có cấu trúc:
    .menu-item
    .menu-name
    .price
    .category

    Có thể dùng các thuộc tính data-name,
    data-price, data-code, data-category.
    """

    soup = BeautifulSoup(
        html,
        "html.parser"
    )

    items = []

    for node in soup.select(
        ".menu-item, [data-menu-item]"
    ):
        ten_node = node.select_one(
            ".menu-name, h3, h2, .name"
        )

        gia_node = node.select_one(
            ".price, .menu-price"
        )

        danh_muc_node = node.select_one(
            ".category"
        )

        ten = (
            node.get("data-name")
            or (
                ten_node.get_text(" ", strip=True)
                if ten_node else ""
            )
        )

        gia_text = (
            node.get("data-price")
            or (
                gia_node.get_text(" ", strip=True)
                if gia_node else ""
            )
        )

        ma = (
            node.get("data-code")
            or node.get("data-id")
            or ""
        )

        danh_muc = (
            node.get("data-category")
            or (
                danh_muc_node.get_text(" ", strip=True)
                if danh_muc_node
                else "Món chính"
            )
        )

        items.append({
            "ma_mon": ma,
            "ten_mon": ten,
            "don_gia": _tach_gia(gia_text),
            "danh_muc": danh_muc
        })

    return lam_sach_danh_sach_thuc_don(
        items
    )



def tai_thuc_don_tu_web(url, timeout=8):
    """
    Tải thực đơn từ website hoặc API JSON.

    Nếu mất mạng, timeout, website lỗi
    hoặc dữ liệu không hợp lệ thì dùng menu mặc định.
    """

    try:
        response = requests.get(
            url,
            timeout=timeout,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        response.raise_for_status()

        response.encoding = (
            response.apparent_encoding or "utf-8"
        )

        content_type = response.headers.get(
            "Content-Type", ""
        ).lower()

        # Trường hợp nguồn là API JSON
        if "json" in content_type:
            payload = response.json()

            if isinstance(payload, dict):
                payload = payload.get(
                    "data",
                    payload.get(
                        "menu",
                        payload.get("items", [])
                    )
                )

            ds = lam_sach_danh_sach_thuc_don(
                payload
            )

        # Trường hợp nguồn là HTML
        else:
            ds = phan_tich_html_thuc_don(
                response.text
            )

        if not ds:
            raise ValueError(
                "Trang nguồn không có dữ liệu thực đơn hợp lệ."
            )

        _ghi_json(ds)

        return ds

    except (
        requests.exceptions.RequestException,
        ConnectionError,
        requests.exceptions.Timeout,
        ValueError,
        json.JSONDecodeError
    ):
        # Giữ menu hiện có để không làm lệch mã món của các phiếu cũ
        return lay_danh_sach_thuc_don()



def crawl_va_luu_thuc_don(url, timeout=8):
    return tai_thuc_don_tu_web(
        url,
        timeout=timeout
    )
