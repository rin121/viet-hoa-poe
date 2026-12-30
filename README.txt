PoE2 Việt Hóa (không chính thức) — Phase 1 overlay
1) Tắt game. Giải nén folder PoE2-VietHoa CẠNH PathOfExile_x64.exe (cùng thư mục cài game).
2) Chạy một lần Cai-Viet-Hoa.bat → shortcut Desktop "Path of Exile 2 (Việt Hóa)".
3) Mở shortcut "Path of Exile 2 (Viet Hoa)" (tu mo game + overlay).
   Shortcut "chi overlay": phai MO GAME TRUOC, roi moi bam shortcut do.
   Trong game vẫn để Language = English.
   Shortcut mac dinh mo PathOfExile.exe (choi hang ngay). Khi GGG ra patch moi (~GB): mo PathOfExile_x64.exe cho tai xong, roi shortcut Viet Hoa. Viet Hoa khong tai du lieu thay GGG.
4) Phụ đề tiếng Việt tự hiện khi có caption EN khớp data/subtitles.vi.json.
5) Giữ Ctrl + hover item → khung dịch bên cạnh tooltip (cần OCR; bổ sung data/tooltips.vi.json).
6) Gỡ: xóa folder PoE2-VietHoa và shortcut. Không sửa file game.

Rủi ro ToS GGG: dùng mod/overlay có thể vi phạm điều khoản — tự chịu trách nhiệm.
Dev build: chạy Build.bat trong folder này để tạo PoE2VietHoa.exe.

Lỗi launcher "Could not overwrite PathOfExile.exe":
- Thuong do file bi KHOA: Cursor/IDE mo exe, hoac tien trinh scan cu. Dong tab exe trong Cursor.
- Co PathOfExile.tmp: chay Hoan-Tat-Patch.bat (sau Dong-Tat-PoE2.bat neu can).
- Game hoặc Việt Hóa còn chạy ngầm. Chạy Dong-Tat-PoE2.bat, rồi mở lại shortcut (chỉ một lần).
- Hoặc Task Manager: tắt PathOfExile.exe, PathOfExile_x64, PoE2VietHoa.
- Vẫn lỗi: trong config.ini đặt launch_mode=client (mở thẳng PathOfExile.exe, bỏ qua patch).