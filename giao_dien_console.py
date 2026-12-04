import os
import sys
import json
import re
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), ".")))

from services.quan_ly import QuanLyDatBan

FILE_THUC_DON = os.path.join(os.path.dirname(__file__), "data", "thuc_don.json")


def in_tieu_de(text):
    print("\n" + "=" * 65)
    print(f" {text.upper()}")
    print("=" * 65)


def tai_thuc_don():
    os.makedirs(os.path.dirname(FILE_THUC_DON), exist_ok=True)
    if not os.path.exists(FILE_THUC_DON):
        mau = [
            {"ma_mon": "M01", "ten_mon": "Gỏi ngó sen tôm thịt", "danh_muc": "Khai vị", "don_gia": 85000},
            {"ma_mon": "M02", "ten_mon": "Bò lúc lắc khoai tây", "danh_muc": "Món chính", "don_gia": 165000},
            {"ma_mon": "M03", "ten_mon": "Lẩu hải sản chua cay", "danh_muc": "Món lẩu", "don_gia": 320000},
            {"ma_mon": "M04", "ten_mon": "Trà đào cam sả", "danh_muc": "Đồ uống", "don_gia": 35000},
        ]
        luu_thuc_don(mau)
        return mau
    try:
        with open(FILE_THUC_DON, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def luu_thuc_don(ds_mon):
    os.makedirs(os.path.dirname(FILE_THUC_DON), exist_ok=True)
    with open(FILE_THUC_DON, "w", encoding="utf-8") as f:
        json.dump(ds_mon, f, ensure_ascii=False, indent=4)


def in_chi_tiet_phieu(p):
    print(f"  + Mã phiếu   : {p.ma_phieu}")
    print(f"  + Khách hàng : {p.khach_hang.ten_kh} - SĐT: {p.khach_hang.sdt}")
    print(f"  + Bàn đặt    : {p.ban.ma_ban} ({p.ban.__class__.__name__}) | Thời gian: {p.ngay_dat} lúc {p.gio_dat}")
    if getattr(p, "ds_mon_dat", None):
        mon_str = ", ".join([f"{m.get('ten_mon')} (x{m.get('so_luong', 1)})" for m in p.ds_mon_dat])
        print(f"  + Món đặt    : {mon_str}")
    print(f"  + Tiền cọc   : {p.tien_coc:,.0f} VNĐ | Còn phải trả dự kiến: {p.tinh_thanh_toan_du_kien():,.0f} VNĐ")
    print("-" * 65)


def nhap_dat_ban_moi(ql):
    in_tieu_de("ĐẶT BÀN MỚI (KIỂM TRA LỖI TỪNG BƯỚC)")

    # 1. Nhập mã phiếu (không rỗng, không trùng)
    while True:
        ma_phieu = input("1. Nhập Mã phiếu đặt (vd: PD03, gõ '0' để hủy): ").strip()
        if ma_phieu == "0":
            print("-> Đã hủy thao tác đặt bàn.")
            return
        if not ma_phieu:
            print("   [Lỗi]: Mã phiếu không được để trống! Vui lòng nhập lại.")
            continue
        if any(p.ma_phieu.lower() == ma_phieu.lower() for p in ql.ds_phieu):
            print(f"   [Lỗi]: Mã phiếu '{ma_phieu}' đã tồn tại! Vui lòng nhập mã khác.")
            continue
        break

    # 2. Nhập tên khách hàng
    while True:
        ten_kh = input("2. Nhập Tên khách hàng: ").strip()
        if not ten_kh:
            print("   [Lỗi]: Tên khách hàng không được để trống! Vui lòng nhập lại.")
            continue
        break

    # 3. Nhập SĐT (đúng 10 chữ số, bắt đầu bằng 0)
    while True:
        sdt = input("3. Nhập Số điện thoại (10 số, bắt đầu bằng 0): ").strip()
        if not re.match(r"^0\d{9}$", sdt):
            print("   [Lỗi]: SĐT không hợp lệ (phải gồm đúng 10 chữ số và bắt đầu bằng số 0)! Nhập lại.")
            continue
        break

    # 4. Nhập Email (tùy chọn, nếu nhập phải đúng định dạng)
    while True:
        email = input("4. Nhập Email (nhấn Enter để bỏ qua): ").strip()
        if email and not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email):
            print("   [Lỗi]: Định dạng email không hợp lệ! Nhập lại hoặc nhấn Enter để bỏ qua.")
            continue
        break

    # Hiển thị danh sách bàn hiện có
    print("\nDanh sách bàn ăn hiện có trong hệ thống:")
    for b in ql.ds_ban:
        print(f"  - Mã bàn: {b.ma_ban:<6} | Loại: {b.__class__.__name__:<10} | Ghế: {b.so_ghe:<3} | Trạng thái: {b.trang_thai}")

    # 5. Chọn bàn & Ngày giờ (kiểm tra tồn tại + chống trùng lịch ngay tại chỗ)
    while True:
        while True:
            ma_ban = input("\n5. Nhập Mã bàn chọn đặt: ").strip()
            ban_chon = ql.tim_ban_theo_ma(ma_ban)
            if not ban_chon:
                print(f"   [Lỗi]: Không tìm thấy bàn có mã '{ma_ban}'! Vui lòng chọn lại.")
                continue
            if ban_chon.trang_thai in ["Bao tri", "Dang phuc vu"]:
                print(f"   [Lỗi]: Bàn '{ban_chon.ma_ban}' hiện đang '{ban_chon.trang_thai}', không thể đặt! Chọn bàn khác.")
                continue
            ma_ban = ban_chon.ma_ban
            break

        while True:
            ngay_dat = input("6. Nhập Ngày đặt (DD/MM/YYYY, vd: 25/11/2026): ").strip()
            try:
                datetime.strptime(ngay_dat, "%d/%m/%Y")
                break
            except ValueError:
                print("   [Lỗi]: Ngày đặt không đúng định dạng DD/MM/YYYY hoặc không tồn tại! Nhập lại.")

        while True:
            gio_dat = input("7. Nhập Giờ đặt (HH:MM, vd: 18:30): ").strip()
            try:
                datetime.strptime(gio_dat, "%H:%M")
                break
            except ValueError:
                print("   [Lỗi]: Giờ đặt không đúng định dạng HH:MM (00:00 - 23:59)! Nhập lại.")

        # Kiểm tra trùng lịch ngay lập tức
        if ql.kiem_tra_trung_lich(ma_ban, ngay_dat, gio_dat):
            print(f"   [Lỗi trùng lịch]: Bàn '{ma_ban}' đã có khách đặt vào {gio_dat} ngày {ngay_dat}!")
            print("   -> Vui lòng chọn lại mã bàn khác hoặc đổi khung giờ khác.")
            continue
        break

    # 6. Chọn món ăn đặt trước (tùy chọn)
    ds_mon_dat = []
    chon_mon = input("\n8. Khách có muốn đặt món trước không? (y/n): ").strip().lower()
    if chon_mon == "y":
        thuc_don = tai_thuc_don()
        if not thuc_don:
            print("   (Thực đơn hiện đang trống, bỏ qua bước chọn món)")
        else:
            print("\n   --- THỰC ĐƠN NHÀ HÀNG ---")
            for m in thuc_don:
                print(f"   [{m['ma_mon']}] {m['ten_mon']} ({m['danh_muc']}) - {m['don_gia']:,.0f} VNĐ")
            while True:
                ma_m = input("   Nhập Mã món muốn đặt (nhấn Enter để kết thúc chọn món): ").strip()
                if not ma_m:
                    break
                mon_tim = next((m for m in thuc_don if m["ma_mon"].lower() == ma_m.lower()), None)
                if not mon_tim:
                    print("   [Lỗi]: Mã món không tồn tại! Nhập lại.")
                    continue
                while True:
                    sl_str = input(f"   Nhập số lượng cho '{mon_tim['ten_mon']}': ").strip()
                    if sl_str.isdigit() and int(sl_str) > 0:
                        ds_mon_dat.append({
                            "ma_mon": mon_tim["ma_mon"],
                            "ten_mon": mon_tim["ten_mon"],
                            "don_gia": mon_tim["don_gia"],
                            "so_luong": int(sl_str),
                        })
                        print(f"   -> Đã thêm {sl_str} x {mon_tim['ten_mon']}")
                        break
                    print("   [Lỗi]: Số lượng phải là số nguyên lớn hơn 0! Nhập lại.")

    # 7. Nhập tiền cọc
    while True:
        tien_coc_input = input("9. Nhập Tiền cọc (nhấn Enter để tự tính theo quy định bàn): ").strip()
        if not tien_coc_input:
            tien_coc = 0.0
            break
        try:
            tien_coc = float(tien_coc_input)
            if tien_coc < 0:
                print("   [Lỗi]: Tiền cọc không được âm! Nhập lại.")
                continue
            break
        except ValueError:
            print("   [Lỗi]: Tiền cọc phải là một con số hợp lệ! Nhập lại.")

    try:
        phieu_moi = ql.dat_ban_moi(
            ma_phieu=ma_phieu,
            ten_kh=ten_kh,
            sdt=sdt,
            email=email,
            ma_ban=ma_ban,
            ngay_dat=ngay_dat,
            gio_dat=gio_dat,
            ds_mon_dat=ds_mon_dat,
            tien_coc=tien_coc,
        )
        print("\n-> ĐẶT BÀN THÀNH CÔNG!")
        in_chi_tiet_phieu(phieu_moi)
    except Exception as ex:
        print(f"\n[LỖI HỆ THỐNG KHI LƯU PHIẾU]: {ex}")


def xu_ly_chuyen_va_huy_ban(ql):
    in_tieu_de("CHUYỂN BÀN & HỦY PHIẾU ĐẶT BÀN")
    print("1. Chuyển bàn cho phiếu đặt")
    print("2. Hủy phiếu đặt bàn (Trả bàn về trạng thái Trống)")
    print("0. Quay lại menu chính")
    chon = input("Nhập lựa chọn (0-2): ").strip()

    if chon == "0":
        return

    if not ql.ds_phieu:
        print("Hiện chưa có phiếu đặt bàn nào trong hệ thống!")
        return

    print("\nDanh sách phiếu đặt hiện có:")
    for p in ql.ds_phieu:
        print(f" - Mã phiếu: {p.ma_phieu} | Khách: {p.khach_hang.ten_kh} ({p.khach_hang.sdt}) | Bàn: {p.ban.ma_ban} | {p.ngay_dat} {p.gio_dat}")

    if chon == "1":
        while True:
            ma_phieu = input("\nNhập Mã phiếu cần chuyển bàn (gõ '0' để thoát): ").strip()
            if ma_phieu == "0":
                return
            phieu = next((p for p in ql.ds_phieu if p.ma_phieu == ma_phieu), None)
            if not phieu:
                print(f"   [Lỗi]: Không tìm thấy phiếu '{ma_phieu}'! Nhập lại.")
                continue
            break

        print("\nCác bàn hiện có:")
        for b in ql.ds_ban:
            print(f" - Mã bàn: {b.ma_ban} | Loại: {b.__class__.__name__} | Ghế: {b.so_ghe} | Trạng thái: {b.trang_thai}")

        while True:
            ma_ban_moi = input("Nhập Mã bàn mới muốn chuyển sang (gõ '0' để thoát): ").strip()
            if ma_ban_moi == "0":
                return
            try:
                ql.chuyen_ban(ma_phieu, ma_ban_moi)
                print(f"-> Chuyển bàn thành công! Phiếu '{ma_phieu}' đã được chuyển sang bàn '{ma_ban_moi}'.")
                break
            except Exception as ex:
                print(f"   [Lỗi]: {ex} Vui lòng chọn bàn khác.")

    elif chon == "2":
        while True:
            ma_phieu = input("\nNhập Mã phiếu cần hủy (gõ '0' để thoát): ").strip()
            if ma_phieu == "0":
                return
            phieu = next((p for p in ql.ds_phieu if p.ma_phieu == ma_phieu), None)
            if not phieu:
                print(f"   [Lỗi]: Không tìm thấy phiếu '{ma_phieu}'! Nhập lại.")
                continue

            xac_nhan = input(f"Bạn chắc chắn muốn hủy phiếu '{ma_phieu}' của khách {phieu.khach_hang.ten_kh}? (y/n): ").strip().lower()
            if xac_nhan == "y":
                try:
                    ql.huy_phieu_dat(ma_phieu)
                    print(f"-> Đã hủy phiếu '{ma_phieu}' thành công! Bàn '{phieu.ban.ma_ban}' đã chuyển về trạng thái 'Trong'.")
                except Exception as ex:
                    print(f"   [Lỗi]: {ex}")
            else:
                print("-> Đã giữ nguyên phiếu đặt.")
            break
    else:
        print("Lựa chọn không hợp lệ!")


def tra_cuu_nhanh_phieu_dat(ql):
    in_tieu_de("TRA CỨU NHANH PHIẾU ĐẶT BÀN")
    print("1. Hiển thị toàn bộ phiếu đặt bàn")
    print("2. Tra cứu nhanh theo Mã phiếu")
    print("3. Lọc phiếu đặt theo Ngày (DD/MM/YYYY)")
    print("0. Quay lại menu chính")
    chon = input("Nhập lựa chọn (0-3): ").strip()

    if chon == "1":
        if not ql.ds_phieu:
            print("Chưa có phiếu đặt bàn nào!")
            return
        print(f"\nTổng cộng có {len(ql.ds_phieu)} phiếu đặt:")
        print("-" * 65)
        for p in ql.ds_phieu:
            in_chi_tiet_phieu(p)

    elif chon == "2":
        ma = input("Nhập Mã phiếu cần tra cứu: ").strip().lower()
        ket_qua = [p for p in ql.ds_phieu if ma in p.ma_phieu.lower()]
        if not ket_qua:
            print(f"Không tìm thấy phiếu nào khớp với mã '{ma}'!")
        else:
            print(f"\nTìm thấy {len(ket_qua)} phiếu phù hợp:")
            print("-" * 65)
            for p in ket_qua:
                in_chi_tiet_phieu(p)

    elif chon == "3":
        ngay = input("Nhập Ngày cần lọc (DD/MM/YYYY): ").strip()
        ket_qua = ql.tim_phieu_theo_ngay(ngay)
        if not ket_qua:
            print(f"Không có phiếu đặt nào trong ngày '{ngay}'!")
        else:
            print(f"\nCó {len(ket_qua)} phiếu đặt trong ngày {ngay}:")
            print("-" * 65)
            for p in ket_qua:
                in_chi_tiet_phieu(p)


def quan_ly_thuc_don():
    while True:
        in_tieu_de("QUẢN LÝ DANH SÁCH MÓN ĂN TRONG THỰC ĐƠN")
        ds_mon = tai_thuc_don()
        print("1. Xem danh sách thực đơn hiện tại")
        print("2. Thêm món ăn mới vào thực đơn")
        print("3. Cập nhật giá / thông tin món ăn")
        print("4. Xóa món ăn khỏi thực đơn")
        print("0. Quay lại menu chính")
        chon = input("Nhập lựa chọn (0-4): ").strip()

        if chon == "0":
            break

        elif chon == "1":
            if not ds_mon:
                print("Thực đơn hiện đang trống!")
            else:
                print(f"\n{'Mã Món':<10} | {'Tên Món Ăn':<28} | {'Danh Mục':<15} | {'Đơn Giá (VNĐ)':<15}")
                print("-" * 75)
                for m in ds_mon:
                    print(f"{m['ma_mon']:<10} | {m['ten_mon']:<28} | {m['danh_muc']:<15} | {m['don_gia']:<15,.0f}")

        elif chon == "2":
            while True:
                ma_mon = input("Nhập Mã món mới (vd: M05): ").strip()
                if not ma_mon:
                    print("   [Lỗi]: Mã món không được rỗng!")
                    continue
                if any(m["ma_mon"].lower() == ma_mon.lower() for m in ds_mon):
                    print("   [Lỗi]: Mã món đã tồn tại! Nhập mã khác.")
                    continue
                break

            while True:
                ten_mon = input("Nhập Tên món ăn: ").strip()
                if not ten_mon:
                    print("   [Lỗi]: Tên món không được rỗng!")
                    continue
                break

            danh_muc = input("Nhập Danh mục (Khai vị / Món chính / Món lẩu / Đồ uống): ").strip() or "Món chính"

            while True:
                gia_str = input("Nhập Đơn giá (VNĐ): ").strip()
                try:
                    don_gia = float(gia_str)
                    if don_gia <= 0:
                        print("   [Lỗi]: Đơn giá phải lớn hơn 0!")
                        continue
                    break
                except ValueError:
                    print("   [Lỗi]: Đơn giá phải là số hợp lệ!")

            ds_mon.append({
                "ma_mon": ma_mon,
                "ten_mon": ten_mon,
                "danh_muc": danh_muc,
                "don_gia": don_gia,
            })
            luu_thuc_don(ds_mon)
            print(f"-> Đã thêm món '{ten_mon}' vào thực đơn thành công!")

        elif chon == "3":
            ma_sua = input("Nhập Mã món cần cập nhật: ").strip()
            mon_tim = next((m for m in ds_mon if m["ma_mon"].lower() == ma_sua.lower()), None)
            if not mon_tim:
                print(f"Không tìm thấy món có mã '{ma_sua}'!")
                continue

            ten_moi = input(f"Tên mới (Enter để giữ '{mon_tim['ten_mon']}'): ").strip()
            dm_moi = input(f"Danh mục mới (Enter để giữ '{mon_tim['danh_muc']}'): ").strip()
            while True:
                gia_moi = input(f"Đơn giá mới (Enter để giữ {mon_tim['don_gia']:,.0f}): ").strip()
                if not gia_moi:
                    break
                try:
                    val = float(gia_moi)
                    if val <= 0:
                        print("   [Lỗi]: Đơn giá phải lớn hơn 0!")
                        continue
                    mon_tim["don_gia"] = val
                    break
                except ValueError:
                    print("   [Lỗi]: Đơn giá phải là số!")

            if ten_moi:
                mon_tim["ten_mon"] = ten_moi
            if dm_moi:
                mon_tim["danh_muc"] = dm_moi

            luu_thuc_don(ds_mon)
            print("-> Cập nhật món ăn thành công!")

        elif chon == "4":
            ma_xoa = input("Nhập Mã món cần xóa: ").strip()
            mon_tim = next((m for m in ds_mon if m["ma_mon"].lower() == ma_xoa.lower()), None)
            if not mon_tim:
                print(f"Không tìm thấy món có mã '{ma_xoa}'!")
                continue
            ds_mon.remove(mon_tim)
            luu_thuc_don(ds_mon)
            print(f"-> Đã xóa món '{mon_tim['ten_mon']}' khỏi thực đơn!")
        else:
            print("Lựa chọn không hợp lệ!")


def main():
    print("Đang khởi tạo hệ thống và nạp dữ liệu từ các file JSON...")
    try:
        ql = QuanLyDatBan()
        print("-> Nạp dữ liệu thành công!")
    except Exception as e:
        print(f"-> Lỗi khi nạp dữ liệu: {e}")
        return

    while True:
        in_tieu_de("HỆ THỐNG QUẢN LÝ ĐẶT BÀN NHÀ HÀNG - CONSOLE CLI")
        print("1. Xem danh sách tất cả Bàn ăn & Trạng thái")
        print("2. Xem danh sách Khách hàng")
        print("3. Đặt bàn mới (Kiểm tra trùng lịch & Bắt lỗi từng bước)")
        print("4. Xem lịch sử đặt bàn của khách hàng theo SĐT")
        print("5. Chuyển bàn & Hủy phiếu đặt bàn")
        print("6. Tra cứu nhanh tất cả phiếu đặt bàn")
        print("7. Quản lý danh sách món ăn trong thực đơn")
        print("8. Thống kê bàn trống & Doanh thu cọc")
        print("9. Lưu dữ liệu & Thoát chương trình")
        print("-" * 65)

        luot_chon = input("Nhập lựa chọn của bạn (1-9): ").strip()

        if luot_chon == "1":
            in_tieu_de("DANH SÁCH BÀN ĂN TRONG HỆ THỐNG")
            if not ql.ds_ban:
                print("Chưa có dữ liệu bàn ăn!")
            else:
                print(f"{'Mã Bàn':<10} | {'Loại Bàn':<12} | {'Số Ghế':<8} | {'Đơn Giá (VNĐ)':<15} | {'Trạng Thái':<12}")
                print("-" * 68)
                for b in ql.ds_ban:
                    loai = b.__class__.__name__
                    print(f"{b.ma_ban:<10} | {loai:<12} | {b.so_ghe:<8} | {b.don_gia_ban:<15,.0f} | {b.trang_thai:<12}")

        elif luot_chon == "2":
            in_tieu_de("DANH SÁCH KHÁCH HÀNG")
            if not ql.ds_khach:
                print("Chưa có dữ liệu khách hàng!")
            else:
                print(f"{'Mã KH':<8} | {'Họ và Tên':<20} | {'Số Điện Thoại':<15} | {'Email':<25}")
                print("-" * 73)
                for k in ql.ds_khach:
                    email_str = k.email if k.email else "(Chưa có)"
                    print(f"{k.ma_kh:<8} | {k.ten_kh:<20} | {k.sdt:<15} | {email_str:<25}")

        elif luot_chon == "3":
            nhap_dat_ban_moi(ql)

        elif luot_chon == "4":
            in_tieu_de("LỊCH SỬ ĐẶT BÀN THEO SỐ ĐIỆN THOẠI KHÁCH HÀNG")
            while True:
                sdt_tim = input("Nhập SĐT khách hàng cần tra cứu (10 số, hoặc '0' để thoát): ").strip()
                if sdt_tim == "0":
                    break
                if not re.match(r"^0\d{9}$", sdt_tim):
                    print("   [Lỗi]: SĐT không hợp lệ (phải gồm 10 chữ số, bắt đầu bằng 0)! Nhập lại.")
                    continue

                khach = ql.tim_khach_theo_sdt(sdt_tim)
                ds_tim = ql.tim_phieu_theo_sdt_khach(sdt_tim)

                if not khach and not ds_tim:
                    print(f"Không tìm thấy khách hàng hay lịch sử đặt bàn nào với SĐT '{sdt_tim}'!")
                else:
                    if khach:
                        print(f"\nThông tin khách hàng: {khach.ten_kh} (Mã KH: {khach.ma_kh} | Email: {khach.email or 'Chưa có'})")
                    print(f"Tìm thấy {len(ds_tim)} lịch sử đặt bàn:")
                    print("-" * 65)
                    for idx, p in enumerate(ds_tim, 1):
                        print(f"Lần đặt #{idx}:")
                        in_chi_tiet_phieu(p)
                break

        elif luot_chon == "5":
            xu_ly_chuyen_va_huy_ban(ql)

        elif luot_chon == "6":
            tra_cuu_nhanh_phieu_dat(ql)

        elif luot_chon == "7":
            quan_ly_thuc_don()

        elif luot_chon == "8":
            in_tieu_de("THỐNG KÊ HỆ THỐNG")
            tk_ban = ql.thong_ke_ty_le_ban()
            tk_dt = ql.thong_ke_doanh_thu()

            print(f"TỔNG SỐ BÀN: {tk_ban['tong_so_ban']}")
            print(f" + Bàn Trống: {tk_ban['so_luong'].get('Trong', 0)} ({tk_ban['ty_le_trong']:.1f}%)")
            print(f" + Bàn Đã đặt: {tk_ban['so_luong'].get('Da dat', 0)} ({tk_ban['ty_le_da_dat']:.1f}%)")
            print("-" * 40)
            print(f"TỔNG SỐ PHIẾU ĐẶT: {tk_dt['tong_so_phieu']}")
            print(f" + Tổng tiền cọc đã thu: {tk_dt['tong_tien_coc']:,.0f} VNĐ")
            print(f" + Tổng giá trị phiếu đặt: {tk_dt['tong_gia_tri_phieu']:,.0f} VNĐ")

        elif luot_chon == "9":
            print("\nĐang tiến hành lưu toàn bộ dữ liệu xuống file JSON...")
            ql.luu_tat_ca_du_lieu()
            print("-> Đã lưu dữ liệu thành công! Cảm ơn bạn đã sử dụng chương trình.")
            break

        else:
            print("Lựa chọn không hợp lệ! Vui lòng nhập từ 1 đến 9.")


if __name__ == "__main__":
    main()