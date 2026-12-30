# Patch GGPK và vì sao game có thể vẫn tiếng Anh

## Đã xác minh trên máy (2025-12-25)

1. Ghi `patch-vi-proof.zip` vào `Content.ggpk` **thành công** (LibGGPK3 báo `Replaced: Data/Balance/...`).
2. Ngay sau khi patch, extract lại `BaseItemTypes.datc64` thấy chuỗi tiếng Việt (ví dụ `Đá khắc Sắt nhỏ.`).
3. **Mở `PathOfExile.exe` một lần** → extract lại **chỉ còn tiếng Anh** (`Lesser Iron Rune`).
4. Khóa `Content.ggpk` read-only **không** giữ được bản dịch sau khi chạy client.

## Nguyên nhân

`PathOfExile.exe` **luôn chạy bước patch GGG** lúc mở game (log: `Started patching`, tải `Bundles2/_.index.bin` từ `patch-poe2.poecdn.com`), rồi đồng bộ bundle trong `Content.ggpk` theo manifest CDN. File dat đã sửa **lệch hash** nên bị **khôi phục bản gốc** trước khi game load tooltip.

Đây khác bản Trung/Hàn dùng `PoeChinese3` (hoán đổi locale có sẵn trong `Languages.dat`, hạn chế đổi kích thước bundle) — PoE2 **không có** locale Vietnamese sẵn trong client.

## Thử giữ patch (2025-12-25 chiều)

- `Content.ggpk` **bị khóa** ngay khi `PathOfExile.exe` chạy → không ghi lại bản dịch sau bước `Finished checking files`.
- Tại đúng lúc `Finished checking files`, extract vẫn còn tiếng Việt. **~4 giây sau** đã về English.
- Chặn CDN `patch-poe2.poecdn.com` (proxy local, client có dùng `HTTPS_PROXY`): log `CONNECT tunnel failed 403`, game **kẹt không vào được**, và dat vẫn bị trả English (sửa local, không cần tải xong index).
- Khóa GGPK read-only cũng không giữ được bản dịch.

## Cách ghi sống sót (đã thử lại)

`PatchBundledGGPK3` (zip) tạo **custom bundle + index mới** → client tải lại `_.index.bin` gốc → chữ English trở lại.

**In-place** (tool `tools/InPlacePatch`): sửa UTF-16 **đúng offset cũ** trong bundle gốc, **không đổi** `_.index.bin`. Sau khi mở game, log **không** queue tải lại index; extract vẫn còn `Đá khắc Sắt nhỏ.`

Chạy: `Patch-Viet-Hoa.bat` (game tắt). Proof: Lesser Iron Rune, Wrapped Quarterstaff, Shortsword + vài nhãn ClientStrings.

Kết luận cũ (zip patch bị rollback) vẫn đúng với `PatchBundledGGPK3`. Dùng InPlacePatch cho bản thử.

## Việc cần làm tiếp (hướng kỹ thuật)

- Patch **ổn định**: bundle + index + quy trình sau khi GGG patch (hoặc chế độ chơi không bị client sửa GGPK) — cần nghiên cứu thêm, rủi ro ToS và patch mùa.
- **Khôi phục English**: `Khoi-Phuc-English.bat` (game đã tắt).
- **Backup cục bộ**: `PoE2-VietHoa\backup-ggpk\` (2 file dat gốc), không backup cả file 155 GB.

Quy trình đầy đủ (ưu tiên item + thoại, tooltip lồng để sau): **[CACH-LAM-VIET-HOA-GGPK.md](CACH-LAM-VIET-HOA-GGPK.md)**.

## File liên quan

| File | Mục đích |
|------|-----------|
| `data/patch-vi-proof.zip` | Bản dịch thử (vài chuỗi, giữ độ dài UTF-16) |
| `data/patch-en-restore.zip` | Khôi phục 2 bảng English |
| `Patch-Viet-Hoa.bat` | Ghi patch + copy thử `..\Data\Balance\` |
| `Khoi-Phuc-English.bat` | Gỡ patch trong GGPK |