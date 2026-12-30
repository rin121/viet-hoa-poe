# PoE2 Việt Hóa — Tài liệu nghiệp vụ (tiền đề)

**Vai trò file:** nguồn sự thật cho *làm gì / cho ai / quy tắc hành vi*.  
Mọi thiết kế kỹ thuật, code, test, README cộng đồng **phải khớp** file này. Lộ trình triển khai nằm ở [ROADMAP.md](ROADMAP.md).

**Nguồn đã đọc trước khi viết:** quyết định chat (2025-12-25), `ROADMAP.md`, thư mục client PoE2 trên máy (exe đóng, `Content.ggpk`, không có source; log `--language en`; thoại FMOD / `Bundles2` audio).

**Không tìm thấy** slash command `/rea` trong Cursor của workspace này — phần “đọc trước” = đọc roadmap + quyết định đã chốt + hiện trạng client.

---

## 1. Tầm nhìn

Cung cấp **gói việt hóa không chính thức** cho cộng đồng game thủ Việt Nam: hiểu thoại và tooltip **tiếng Việt**, trong khi vẫn chơi, trade, dùng loot filter theo **tiếng Anh** của client GGG.

Dự án **không** thay GGG, **không** yêu cầu người chơi cấu hình phức tạp.

---

## 2. Nguyên tắc bất biến (đã chốt)

| ID | Nguyên tắc |
|----|------------|
| P1 | **Package drop-in:** tải zip → giải nén đúng folder → chạy **một lần** `Cai-Viet-Hoa.bat`. Không wizard, không form, không menu “chọn ngôn ngữ” bắt buộc. |
| P2 | **Có package = Tiếng Việt đã bật.** Phụ đề VI + giữ Ctrl dịch tooltip mặc định **on**. |
| P3 | **Trong game Language = English.** Không bắt người chơi đổi language GGG. |
| P4 | **Audio gốc giữ tiếng Anh.** Phase 1–3 không thay voice; Phase 4 (thuyết minh) là tùy chọn sau, mặc định tắt. |
| P5 | **Load dễ nhất:** folder `PoE2-VietHoa` **cạnh** `PathOfExile_x64.exe`. Loader tự tìm exe thư mục cha. Không dùng `Documents\My Games` làm chỗ cài (game không tự load overlay từ đó). |
| P6 | **Phase 1 không sửa file game** (`Bundles2`, GGPK). Gỡ = xóa folder (+ shortcut). |
| P7 | Tùy chọn nâng cao chỉ qua `config.ini` (có default sẵn) — **không bắt buộc** mở. |
| P8 | Tên item / unique **ưu tiên giữ tiếng Anh** trên lớp game khi trade/filter (khung dịch VI **bên cạnh**, không thay thế tooltip gốc). |
| P9 | Không thu thập dữ liệu người chơi ở Phase 1. Telemetry sau này phải **opt-in**. |
| P10 | Cảnh báo ToS / always-online / rủi ro ban: ghi README; người chơi tự chịu. |

---

## 3. Đối tượng (actor)

| Actor | Vai trò |
|-------|---------|
| **Người chơi VN** | Cài package, chơi PoE2, xem phụ đề, giữ Ctrl xem dịch. Không cần biết kỹ thuật. |
| **Người bảo trì dự án** | Cập nhật bản dịch, zip theo patch GGG, phát hành. |
| **Người dịch / cộng đồng** | Bổ sung glossary, báo chuỗi *Chưa dịch*. |
| **GGG / client PoE2** | Hệ thống ngoài phạm vi sửa trực tiếp ở Phase 1. |

---

## 4. Phạm vi theo phase (nghiệp vụ)

| Phase | Người chơi nhận được | Ngoài phạm vi phase đó |
|-------|----------------------|-------------------------|
| **1 (hiện tại)** | Overlay: phụ đề VI khi có thoại; giữ Ctrl → dịch tooltip item (ưu tiên). Cài/gỡ drop-in. | Patch chữ trong UI game; lồng tiếng; menu setting; dịch máy mặc định. |
| **2** | Text UI / quest / dialogue **trong client** (cùng một zip, bước patch trong bat). Có khôi phục English. | Dub. |
| **3** | Dịch ổn định theo season, glossary, kênh báo thiếu. | — |
| **4 (tùy chọn)** | Thuyết minh / TTS; **tắt mặc định**. | Thay audio bắt buộc. |

---

## 5. Nghiệp vụ cài đặt & phân phối

### NV-CAI-01 — Cài đặt lần đầu

**Trigger:** Người chơi tải `PoE2-VietHoa-x.y.z.zip`.

**Luồng:**

1. Tắt game.
2. Giải nén sao cho tồn tại: `<thư mục cài PoE2>/PoE2-VietHoa/` **cùng cấp** với `PathOfExile_x64.exe`.
3. Chạy `PoE2-VietHoa/Cai-Viet-Hoa.bat` **một lần**.
4. Bat:
   - Kiểm tra `..\PathOfExile_x64.exe`.
   - Nếu **không có** → thông báo lỗi rõ (sai folder), **không** hỏi form.
   - Nếu chưa có `config.ini` → copy từ `config.defaults.ini`.
   - Tạo shortcut Desktop: **Path of Exile 2 (Việt Hóa)**.
   - (Tùy kỹ thuật) Start Menu tương tự.
5. Kết thúc: người chơi chỉ cần dùng shortcut đó.

**Kết quả:** Overlay sẵn sàng; không bước cấu hình khác.

### NV-CAI-02 — Chơi hàng ngày

**Trigger:** Double-click shortcut **Path of Exile 2 (Việt Hóa)**.

**Luồng:**

1. Loader khởi động.
2. Game `PathOfExile_x64.exe` được mở (nếu chưa chạy).
3. Overlay attach khi cửa sổ game sẵn sàng.
4. Phụ đề + Ctrl hoạt động theo default.

**Quy tắc:** Người chơi **không** phải mở thêm app hay tick “bật Việt hóa”.

### NV-CAI-03 — Gỡ

**Trigger:** Người chơi muốn trở lại bản gốc (Phase 1).

**Luồng:** Xóa folder `PoE2-VietHoa`, xóa shortcut. Game không bị sửa file.

**Phase 2 (sau):** thêm `Khoi-Phuc-English.bat` để hoàn tác patch `Bundles2`.

### NV-CAI-04 — Cập nhật package

**Trigger:** Bản zip mới (sau patch GGG hoặc bản dịch mới).

**Luồng (đề xuất):** Giải nén đè folder `PoE2-VietHoa`; **giữ** `config.ini` nếu người chơi đã sửa; `data/` và exe lấy bản mới.

### NV-CAI-05 — Sai vị trí cài

Nếu zip nằm Desktop / Documents / thư mục không có `PathOfExile_x64.exe` cạnh đó: bat **báo sai**, không tự scan ổ đĩa (tránh phức tạp Phase 1). README chỉ **một** đường dẫn đúng.

---

## 6. Nghiệp vụ phụ đề tiếng Việt

### NV-PD-01 — Bật mặc định

Khi overlay đã attach: `locale=vi`, `subtitles=on`. Không hỏi người chơi.

### NV-PD-02 — Khi có thoại / caption

**Trigger:** NPC hoặc nhân vật nói, hoặc game hiện caption / hộp thoại (text đọc được).

**Hành vi:**

- Audio **vẫn tiếng Anh**.
- Overlay vẽ **một khối phụ đề tiếng Việt** (vị trí mặc định: dưới giữa màn hình, nền mờ, font đủ dấu trong `data/fonts/`).
- Nhiều câu liên tiếp: thay dòng theo thời gian; hết thoại → **ẩn**.
- Không che HUD quan trọng (health, skill bar) — default phải kiểm tra trên 1080p.

### NV-PD-03 — Không có bản dịch

Nếu nhận diện được text EN nhưng chưa có bản VI: **không** hiện tiếng Anh chồng (tránh rối); có thể ẩn hoặc hiện *「Chưa dịch」* ngắn (cùng policy tooltip — thống nhất: phụ đề **không** hiện EN; thiếu thì ẩn hoặc nhãn ngắn).

**Quyết định tiền đề Phase 1:** phụ đề thiếu bản dịch → **ẩn** (không spam *Chưa dịch* giữa cutscene). Chuỗi thiếu ghi log local (không gửi mạng).

### NV-PD-04 — Không nhận diện được thoại

Chỉ audio, không text: **không** phụ đề (chấp nhận gap cho đến khi bổ sung data). Không bịa dịch.

### NV-PD-05 — Tắt phụ đề (nâng cao)

Chỉ qua `config.ini` (`subtitles=off`). Không UI in-game Phase 1.

### NV-PD-06 — Cutscene video

Cùng quy tắc NV-PD-02 nếu có caption; nếu chỉ video không text → NV-PD-04.

---

## 7. Nghiệp vụ giữ Ctrl — dịch nội dung đang xem

### NV-CTRL-01 — Điều kiện kích hoạt

- Cửa sổ **Path of Exile 2** đang foreground.
- Người chơi **giữ** phím **Ctrl** (Left/Right Ctrl đều được; mặc định không đổi).
- Overlay đã attach.

**Không** kích hoạt khi Alt-Tab ra ngoài game.

### NV-CTRL-02 — Không giữ Ctrl

UI game **không đổi**. Overlay dịch **ẩn hết**.

### NV-CTRL-03 — Giữ Ctrl + hover item (ưu tiên Phase 1)

**Trigger:** Tooltip item đang hiện trên màn hình (inventory, ground, vendor, stash — miễn tooltip EN đọc được).

**Hành vi:**

- Hiện **khung tiếng Việt bên cạnh** tooltip (không đè/che hết tooltip EN).
- Dịch: tên (nếu có trong DB; unique có thể giữ EN + mô tả VI), dòng mod, implicit, yêu cầu (level, attribute) theo glossary.
- Số liệu (damage, %, tier) **giữ số gốc**, chỉ dịch mẫu câu.
- Thả Ctrl → khung **biến mất ngay**.
- Đổi item hover khi đang giữ Ctrl → khung **cập nhật** (debounce, không nhấp nháy khó đọc).

### NV-CTRL-04 — Chuỗi chưa dịch

Dòng không map được: hiện *「Chưa dịch」* trên **dòng đó**, không ẩn cả khung nếu các dòng khác đã dịch.

**Không** gọi dịch máy mặc định (tránh sai thuật ngữ, phụ thuộc mạng).

### NV-CTRL-05 — Mở rộng (cùng phase nếu kịp, không chặn DoD)

Cùng phím Ctrl: tooltip skill, passive, mô tả quest ngắn — **cùng UX** (khung bên cạnh). Không bắt buộc để đóng Phase 1.

### NV-CTRL-06 — Đổi phím tắt

Chỉ `config.ini`. Default luôn **Ctrl**. README có thể ghi 1 dòng.

### NV-CTRL-07 — Hiệu năng / an toàn cảm nhận

Giữ Ctrl 30 giây không lag rõ. Vào/ra game nhiều lần không làm game crash vì overlay.

---

## 8. Nghiệp vụ cấu hình (zero-touch)

### NV-CFG-01 — Default ship trong zip

`config.defaults.ini` (ví dụ nghiệp vụ, không khóa format kỹ thuật):

- `locale=vi`
- `subtitles=on`
- `ctrl_translate=on`
- `hotkey=ctrl`
- cỡ chữ / vị trí phụ đề: giá trị mặc định đủ dùng

### NV-CFG-02 — File người chơi

`config.ini` tạo lần đầu từ default. Cập nhật zip **không** ghi đè `config.ini` nếu đã tồn tại.

### NV-CFG-03 — Không có màn hình Settings trong Phase 1

Mọi thay đổi nâng cao = sửa file. Cộng đồng bình thường **không** đụng.

---

## 9. Nghiệp vụ dữ liệu dịch

### NV-DATA-01 — Kho trong package

| File (tên nghiệp vụ) | Dùng cho |
|----------------------|----------|
| `data/subtitles.vi.json` | Phụ đề thoại / caption |
| `data/tooltips.vi.json` | Tooltip item (và skill nếu có) |
| `data/glossary.vi.json` | Thuật ngữ cố định (Life, Mana, Spirit, Armour, Evasion, Resistance, …) |
| `data/fonts/` | Font đủ dấu tiếng Việt |

### NV-DATA-02 — Glossary thắng

Khi mẫu câu và glossary lệch: **glossary** là chuẩn thuật ngữ (một từ một nghĩa trong cả phụ đề và Ctrl).

### NV-DATA-03 — Chính sách tên item

- Base / unique **tên EN** trên tooltip gốc; khung VI có thể ghi tên EN + mô tả VI.
- Mục tiêu: loot filter và trade site vẫn khớp tiếng Anh.

### NV-DATA-04 — Thiếu dịch

Không crash. Phụ đề: ẩn (NV-PD-03). Tooltip: từng dòng *Chưa dịch* (NV-CTRL-04).

---

## 10. Nghiệp vụ phiên bản game

### NV-VER-01

Loader ghi log + có thể toast/log file nếu build PoE2 **khác** bản đã test.

**Không chặn** vào game (người chơi vẫn chơi; overlay có thể lệch).

README ghi bản PoE2 đã test.

---

## 11. Nghiệp vụ Phase 2+ (ghi nhận, chưa triển khai)

| ID | Nghiệp vụ |
|----|-----------|
| NV-P2-01 | Cùng zip: bat (hoặc `Patch-Viet-Hoa.bat`) patch text client; người chơi vẫn Language English. |
| NV-P2-02 | Backup + `Khoi-Phuc-English.bat`. |
| NV-P2-03 | Không dịch cột Id / script (tránh crash) — quy tắc kỹ thuật mang tính nghiệp vụ an toàn. |
| NV-P3-01 | Phát hành zip theo patch GGG; changelog tiếng Việt. |
| NV-P3-02 | Kênh báo thiếu chuỗi (GitHub/Discord) — không bắt buộc Phase 1. |
| NV-P4-01 | Thuyết minh / TTS: **opt-in** `config.ini`; mặc định tắt; không thay audio trừ khi bật. |

---

## 12. Ràng buộc pháp lý & cộng đồng (nghiệp vụ truyền thông)

- README **phải** nêu: không liên kết GGG; trái ToS có thể rủi ro; hoàn tác cách nào.
- Không quảng cáo “hack / cheat / advantage PvP”.
- Không thu phí bắt buộc để chơi bản dịch (dự án cộng đồng).

---

## 13. Tiêu chí nghiệm thu nghiệp vụ Phase 1

Người chơi **chưa từng** dùng tool:

1. Làm đúng README (≤ 10 dòng) → vào game được.
2. **Không** mở config.
3. Hội thoại NPC (ít nhất 1 đoạn test): phụ đề VI, audio EN.
4. Hover item thường, **giữ Ctrl**: khung VI bên cạnh; thả Ctrl mất khung.
5. Xóa folder → hết overlay, game như cũ.

Chi tiết số liệu kỹ thuật (80% dòng, 50 mẫu) xem ROADMAP — **không mâu thuẫn** mục này.

---

## 14. Thứ tự ưu tiên nghiệp vụ khi làm sản phẩm

1. Cài / shortcut / attach overlay (NV-CAI).
2. Ctrl + tooltip item (NV-CTRL) — giá trị thấy ngay khi loot.
3. Phụ đề (NV-PD).
4. README + gỡ.

---

## 15. Nhật ký tiền đề

| Ngày | Nội dung |
|------|----------|
| 2025-12-25 | Lập file nghiệp vụ từ quyết định: drop-in, load cạnh exe, default VI, phụ đề + Ctrl, Phase 1 không patch client. |
