import json
import os
import shutil
import tempfile
from pathlib import Path

from models.khach_hang import KhachHang
from models.phieu_dat import PhieuDatBan
from models.nguoi_dung import NguoiDung
from models.ban import BanThuong, BanVIP


THU_MUC_GOC = Path(__file__).resolve().parent.parent
THU_MUC_DATA = THU_MUC_GOC / "data"

FILE_KHACH = THU_MUC_DATA / "khach_hang.json"
FILE_PHIEU = THU_MUC_DATA / "phieu_dat.json"
FILE_USERS = THU_MUC_DATA / "users.json"


def _tao_thu_muc_data():
    THU_MUC_DATA.mkdir(parents=True, exist_ok=True)


def _tao_ban_sao(path, hau_to):
    ban_sao = path.with_suffix(path.suffix + hau_to)
    so_thu_tu = 1

    while ban_sao.exists():
        ban_sao = path.with_suffix(
            path.suffix + f"{hau_to}.{so_thu_tu}"
        )
        so_thu_tu += 1

    shutil.copy2(path, ban_sao)
    return ban_sao


def _doc_json(path, mac_dinh):
    _tao_thu_muc_data()

    try:
        with open(path, "r", encoding="utf-8") as file:
            noi_dung = file.read()

        if not noi_dung.strip():
            return mac_dinh

        return json.loads(noi_dung)

    except FileNotFoundError:
        return mac_dinh

    except json.JSONDecodeError:
        try:
            _tao_ban_sao(path, ".corrupt")
        except OSError as loi_sao_luu:
            raise RuntimeError(
                f"JSON tại {path.name} bị lỗi và không thể sao lưu."
            ) from loi_sao_luu

        print(
            f"Cảnh báo: {path.name} sai định dạng JSON. "
            "Đã tạo bản sao .corrupt."
        )

        _ghi_json(path, mac_dinh)
        return mac_dinh

    except PermissionError as loi:
        raise PermissionError(
            f"Không có quyền đọc file {path.name}."
        ) from loi

    except OSError as loi:
        raise OSError(
            f"Không thể đọc file {path.name}: {loi}"
        ) from loi


def _ghi_json(path, du_lieu):
    _tao_thu_muc_data()
    file_tam = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            suffix=".tmp",
            delete=False
        ) as file:
            file_tam = Path(file.name)

            json.dump(
                du_lieu,
                file,
                ensure_ascii=False,
                indent=4,
                allow_nan=False
            )

            file.flush()
            os.fsync(file.fileno())

        if path.exists():
            _tao_ban_sao(path, ".bak")

        os.replace(file_tam, path)
        print(f"Đã lưu dữ liệu vào {path.name}.")

    except PermissionError as loi:
        raise PermissionError(
            f"Không có quyền ghi file {path.name}."
        ) from loi

    except (OSError, TypeError, ValueError) as loi:
        raise RuntimeError(
            f"Không thể ghi file {path.name}: {loi}"
        ) from loi

    finally:
        if file_tam is not None and file_tam.exists():
            try:
                file_tam.unlink()
            except OSError:
                pass


def _kiem_tra_danh_sach(danh_sach, ten_danh_sach):
    if not isinstance(danh_sach, list):
        raise TypeError(
            f"{ten_danh_sach} phải là một danh sách (list)."
        )


def _chuyen_sang_json(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, list):
        return [_chuyen_sang_json(item) for item in value]

    if isinstance(value, tuple):
        return [_chuyen_sang_json(item) for item in value]

    if isinstance(value, dict):
        return {
            str(key): _chuyen_sang_json(item)
            for key, item in value.items()
        }

    if hasattr(value, "to_dict") and callable(value.to_dict):
        return _chuyen_sang_json(value.to_dict())

    raise TypeError(
        f"Dữ liệu {type(value).__name__} không thể chuyển thành JSON."
    )


def _doc_danh_sach(path):
    du_lieu = _doc_json(path, [])

    if not isinstance(du_lieu, list):
        raise ValueError(
            f"Dữ liệu trong {path.name} phải là một danh sách."
        )

    if not path.exists() or path.stat().st_size == 0:
        _ghi_json(path, [])

    return du_lieu


def load_khach_json():
    du_lieu = _doc_danh_sach(FILE_KHACH)
    danh_sach_khach = []

    for vi_tri, item in enumerate(du_lieu, start=1):
        try:
            if not isinstance(item, dict):
                raise TypeError(
                    "Mỗi khách hàng phải là Dictionary."
                )

            khach = KhachHang.from_dict(item)
            danh_sach_khach.append(khach)

        except (KeyError, TypeError, ValueError) as loi:
            raise ValueError(
                f"Dữ liệu khách hàng ở dòng {vi_tri} "
                f"không hợp lệ: {loi}"
            ) from loi

    return danh_sach_khach


def save_khach_json(danh_sach_khach):
    _kiem_tra_danh_sach(danh_sach_khach, "danh_sach_khach")
    du_lieu_ghi = [_chuyen_sang_json(kh) for kh in danh_sach_khach]
    _ghi_json(FILE_KHACH, du_lieu_ghi)


def _dung_doi_tuong_ban(du_lieu_ban):
    if not isinstance(du_lieu_ban, dict):
        raise TypeError("Dữ liệu bàn phải là Dictionary.")

    loai = str(du_lieu_ban.get("loai_ban", "")).strip()
    ma_ban = du_lieu_ban["ma_ban"]
    so_ghe = int(du_lieu_ban.get("so_ghe", 2))
    trang_thai = du_lieu_ban.get("trang_thai", "Trong")
    don_gia_ban = float(du_lieu_ban.get("don_gia_ban", 0.0))
    x = du_lieu_ban.get("x")
    y = du_lieu_ban.get("y")
    khu_vuc = du_lieu_ban.get("khu_vuc", "Phòng VIP" if loai == "BanVIP" else "Tầng 1")

    if loai == "BanVIP" or "phu_phi" in du_lieu_ban:
        phu_phi = float(du_lieu_ban.get("phu_phi", 0.0))
        return BanVIP(
            ma_ban=ma_ban,
            so_ghe=so_ghe,
            trang_thai=trang_thai,
            don_gia_ban=don_gia_ban,
            phu_phi=phu_phi,
            x=x,
            y=y,
            khu_vuc=khu_vuc
        )

    return BanThuong(
        ma_ban=ma_ban,
        so_ghe=so_ghe,
        trang_thai=trang_thai,
        don_gia_ban=don_gia_ban,
        x=x,
        y=y,
        khu_vuc=khu_vuc
    )


def load_phieu_json():
    du_lieu = _doc_danh_sach(FILE_PHIEU)
    danh_sach_phieu = []

    for vi_tri, item in enumerate(du_lieu, start=1):
        try:
            if not isinstance(item, dict):
                raise TypeError("Mỗi phiếu đặt phải là Dictionary.")

            khach = KhachHang.from_dict(item["khach_hang"])
            ban = _dung_doi_tuong_ban(item["ban"])
            trang_thai = item.get("trang_thai_phieu") or item.get("trang_thai") or "Da dat"
            so_khach_raw = item.get("so_khach", ban.so_ghe)
            so_khach = int(so_khach_raw) if int(so_khach_raw) <= ban.so_ghe else ban.so_ghe

            phieu = PhieuDatBan(
                ma_phieu=item["ma_phieu"],
                khach_hang=khach,
                ban=ban,
                ngay_dat=item["ngay_dat"],
                gio_dat=item["gio_dat"],
                ds_mon_dat=list(item.get("ds_mon_dat") or []),
                tien_coc=item.get("tien_coc", 0.0),
                trang_thai_phieu=trang_thai,
                so_khach=max(1, so_khach),
                ma_qr_coc=item.get("ma_qr_coc"),
                nguon_khach=item.get("nguon_khach", "Dat truoc"),
                phuong_thuc_tt=item.get("phuong_thuc_tt", ""),
                han_thanh_toan=item.get("han_thanh_toan"),
                da_thanh_toan=bool(item.get("da_thanh_toan", False)),
                ds_ban_gop=list(item.get("ds_ban_gop") or [])
            )
            danh_sach_phieu.append(phieu)

        except (KeyError, TypeError, ValueError) as loi:
            raise ValueError(
                f"Dữ liệu phiếu đặt ở dòng {vi_tri} không hợp lệ: {loi}"
            ) from loi

    return danh_sach_phieu


def save_phieu_json(danh_sach_phieu):
    _kiem_tra_danh_sach(danh_sach_phieu, "danh_sach_phieu")
    du_lieu_ghi = [_chuyen_sang_json(p) for p in danh_sach_phieu]
    _ghi_json(FILE_PHIEU, du_lieu_ghi)


def load_users_json():
    du_lieu = _doc_danh_sach(FILE_USERS)
    danh_sach_users = []

    for vi_tri, item in enumerate(du_lieu, start=1):
        try:
            if not isinstance(item, dict):
                raise TypeError("Mỗi người dùng phải là Dictionary.")
            if hasattr(NguoiDung, "from_dict") and callable(NguoiDung.from_dict):
                u = NguoiDung.from_dict(item)
            else:
                u = NguoiDung(
                    ten_dang_nhap=item["ten_dang_nhap"],
                    mat_khau=item["mat_khau"],
                    vai_tro=item.get("vai_tro", "LeTan")
                )
            danh_sach_users.append(u)
        except (KeyError, TypeError, ValueError) as loi:
            raise ValueError(
                f"Dữ liệu người dùng ở dòng {vi_tri} không hợp lệ: {loi}"
            ) from loi

    return danh_sach_users


def save_users_json(danh_sach_users):
    _kiem_tra_danh_sach(danh_sach_users, "danh_sach_users")
    du_lieu_ghi = [_chuyen_sang_json(u) for u in danh_sach_users]
    _ghi_json(FILE_USERS, du_lieu_ghi)
