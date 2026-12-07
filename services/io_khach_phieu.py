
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

    except json.JSONDecodeError as loi:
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
    _kiem_tra_danh_sach(
        danh_sach_khach,
        "Danh sách khách hàng"
    )

    du_lieu = []

    for vi_tri, khach in enumerate(danh_sach_khach, start=1):
        if not isinstance(khach, KhachHang):
            raise TypeError(
                f"Phần tử thứ {vi_tri} phải là KhachHang."
            )

        du_lieu.append(khach.to_dict())

    _ghi_json(
        FILE_KHACH,
        _chuyen_sang_json(du_lieu)
    )


def _chuyen_dict_sang_ban(data):
    if not isinstance(data, dict):
        raise TypeError("Thông tin bàn phải là Dictionary.")

    loai_ban = data.get("loai_ban")

    if loai_ban == "BanThuong":
        return BanThuong(
            data["ma_ban"],
            data["so_ghe"],
            data["trang_thai"],
            data["don_gia_ban"],
            x=data.get("x"),
            y=data.get("y"),
            khu_vuc=data.get("khu_vuc", "Tầng 1")
        )

    elif loai_ban == "BanVIP":
        return BanVIP(
            data["ma_ban"],
            data["so_ghe"],
            data["trang_thai"],
            data["don_gia_ban"],
            data.get("phu_phi", 0),
            x=data.get("x"),
            y=data.get("y"),
            khu_vuc=data.get("khu_vuc", "Phòng VIP")
        )

    raise ValueError(f"Loại bàn không hợp lệ: {loai_ban}")
def load_phieu_json():
    du_lieu = _doc_danh_sach(FILE_PHIEU)
    danh_sach_phieu = []

    for vi_tri, item in enumerate(du_lieu, start=1):
        try:
            if not isinstance(item, dict):
                raise TypeError(
                    "Mỗi phiếu đặt phải là Dictionary."
                )

            du_lieu_khach = item["khach_hang"]

            if not isinstance(du_lieu_khach, dict):
                raise TypeError(
                    "Thông tin khách hàng trong phiếu "
                    "phải là Dictionary."
                )

            khach = KhachHang.from_dict(du_lieu_khach)
            ban = _chuyen_dict_sang_ban(item["ban"])

            # Chỉ truyền những tham số constructor hỗ trợ
            phieu = PhieuDatBan(
                ma_phieu=item["ma_phieu"],
                khach_hang=khach,
                ban=ban,
                ngay_dat=item["ngay_dat"],
                gio_dat=item["gio_dat"],
                ds_mon_dat=item.get("ds_mon_dat", []),
                tien_coc=item.get("tien_coc"),
                trang_thai_phieu=item.get(
                    "trang_thai_phieu",
                    item.get("trang_thai", "Da xac nhan")
                ),
                so_khach=item.get("so_khach", 2),
                ma_qr_coc=item.get("ma_qr_coc"),
                nguon_khach=item.get("nguon_khach", "Dat truoc"),
                phuong_thuc_tt=item.get("phuong_thuc_tt", "")
            )

            # Gán các thuộc tính bổ sung sau khi khởi tạo
            phieu.han_thanh_toan = item.get("han_thanh_toan")
            phieu.da_thanh_toan = item.get("da_thanh_toan", False)
            phieu.ds_ban_gop = item.get("ds_ban_gop", [])

            danh_sach_phieu.append(phieu)

        except (KeyError, TypeError, ValueError) as loi:
            raise ValueError(
                f"Dữ liệu phiếu đặt ở dòng {vi_tri} "
                f"không hợp lệ: {loi}"
            ) from loi

    return danh_sach_phieu
ợp lệ: {loai_ban}")




def save_phieu_json(danh_sach_phieu):
    _kiem_tra_danh_sach(
        danh_sach_phieu,
        "Danh sách phiếu đặt"
    )

    du_lieu = []

    for vi_tri, phieu in enumerate(danh_sach_phieu, start=1):
        if not isinstance(phieu, PhieuDatBan):
            raise TypeError(
                f"Phần tử thứ {vi_tri} phải là PhieuDatBan."
            )

        du_lieu.append(phieu.to_dict())

    _ghi_json(
        FILE_PHIEU,
        _chuyen_sang_json(du_lieu)
    )


def _tao_admin_mac_dinh():
    return NguoiDung(
        "admin",
        "123456",
        "Admin"
    )


def load_users_json():
    du_lieu = _doc_danh_sach(FILE_USERS)
    danh_sach_users = []

    for vi_tri, item in enumerate(du_lieu, start=1):
        try:
            if not isinstance(item, dict):
                raise TypeError(
                    "Mỗi tài khoản phải là Dictionary."
                )

            ten_dang_nhap = item.get("ten_dang_nhap")
            mat_khau = item.get("mat_khau")
            ho_ten = item.get("ho_ten", ten_dang_nhap)
            vai_tro = (
                item.get("vai_tro")
                or item.get("vai-tro")
                or "PhucVu"
            )

            if not ten_dang_nhap or not mat_khau:
                raise ValueError(
                    "Thiếu tên đăng nhập hoặc mật khẩu."
                )

            user = NguoiDung(
                ten_dang_nhap=ten_dang_nhap,
                mat_khau=mat_khau,
                ho_ten=ho_ten,
                vai_tro=vai_tro
            )

            danh_sach_users.append(user)

        except (KeyError, TypeError, ValueError) as loi:
            raise ValueError(
                f"Dữ liệu tài khoản ở dòng {vi_tri} "
                f"không hợp lệ: {loi}"
            ) from loi

    if not danh_sach_users:
        quan_ly_mac_dinh = NguoiDung(
            ten_dang_nhap="quanly01",
            mat_khau="quanly123",
            ho_ten="Quản Lý Mặc Định",
            vai_tro="QuanLy"
        )

        danh_sach_users.append(quan_ly_mac_dinh)
        save_users_json(danh_sach_users)

        print(
            "Đã tạo tài khoản Quản lý mặc định: "
            "ten_dang_nhap:quanly01, mat_khau:quanly123."
        )

    return danh_sach_users


def save_users_json(danh_sach_users):
    _kiem_tra_danh_sach(
        danh_sach_users,
        "Danh sách người dùng"
    )

    du_lieu = []

    for vi_tri, user in enumerate(danh_sach_users, start=1):
        if not isinstance(user, NguoiDung):
            raise TypeError(
                f"Phần tử thứ {vi_tri} phải là NguoiDung."
            )

        du_lieu.append(user.to_dict())

    _ghi_json(
        FILE_USERS,
        _chuyen_sang_json(du_lieu)
    )
