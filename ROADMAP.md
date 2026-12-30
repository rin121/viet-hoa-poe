# PoE2 Việt Hóa — Lộ trình phát triển

Dự án việt hóa không chính thức phục vụ cộng đồng game thủ Việt Nam.  
**Tiền đề nghiệp vụ** (làm gì / quy tắc hành vi): [NGHIEP_VU.md](NGHIEP_VU.md) — code và README phải khớp file đó. File này chỉ là **lịch triển khai kỹ thuật**.

**Khảo sát client (REA):** [REA-FINDINGS.md](REA-FINDINGS.md) — binary, DLL audio/video, GGPK, gợi ý overlay Phase 1.

**Lưu ý:** Sửa client / overlay có thể trái Điều khoản GGG; người chơi tự chịu rủi ro; có cơ chế hoàn tác bản game gốc.

---

## Mô hình phân phối (đã chốt)

**Package drop-in — cộng đồng gần như không cần cấu hình.**

| Nguyên tắc | Chi tiết |
|------------|----------|
| Cài đặt | Tải zip → giải nén vào **đúng một folder** (xem bên dưới) → chạy **một lần** `Cai-Viet-Hoa.bat` (không wizard, không form). |
| “Chọn Tiếng Việt” | **Có folder package = chế độ Tiếng Việt bật sẵn** (phụ đề VI + Ctrl). Không menu setting bắt buộc. |
| Trong game | Language vẫn để **English** (chuẩn GGG + trade/filter). |
| Gỡ mod | Xóa folder `PoE2-VietHoa` (+ shortcut nếu có). Phase 1 **không** sửa `Bundles2`. |
| Tùy chọn nâng cao | `config.ini` trong package (đã có default); chỉ sửa khi muốn đổi phím/cỡ chữ — **không bắt buộc**. |

### Cách load **dễ nhất** (đã chọn)

Đặt package **cạnh `PathOfExile_x64.exe`** để loader tự tìm game, không cần nhập đường dẫn.

```text
<Path of Exile 2>/                    ← thư mục cài game (Steam/Epic/GGG)
  PathOfExile_x64.exe
  ...
  PoE2-VietHoa/                       ← giải nén zip vào đây
    Cai-Viet-Hoa.bat                  ← chạy 1 lần: tạo shortcut + đăng ký auto-load
    PoE2VietHoa.exe                   ← overlay/loader (chạy nền hoặc qua shortcut)
    data/
      subtitles.vi.json
      tooltips.vi.json
      glossary.vi.json
      fonts/
    config.defaults.ini               → copy thành config.ini nếu chưa có
    README.txt                        ← 3–5 dòng hướng dẫn
```

**Luồng người chơi (sau `Cai-Viet-Hoa.bat`):**

1. Double-click shortcut **Path of Exile 2 (Việt Hóa)** trên Desktop (hoặc mở game như thường — nếu đã bật auto-load).
2. Loader thấy `PathOfExile_x64.exe` **cùng thư mục cha** → attach overlay.
3. Phụ đề tiếng Việt tự bật khi có thoại; **giữ Ctrl** khi hover item → hiện dịch.

**Vì sao không dùng `Documents\My Games\...`:** game không tự load mod từ đó (khác item filter); overlay cần biết đường dẫn exe — đặt cạnh exe là ít bước nhất.

**Phase 1:** chỉ overlay trong `PoE2-VietHoa/` — **không patch** file game → gỡ = xóa folder.

---

## Tổng quan các phase

| Phase | Mục tiêu chính | Trạng thái |
|-------|----------------|------------|
| **Phase 1** | Package drop-in: phụ đề VI mặc định + giữ Ctrl hiện tiếng Việt (overlay) | **Đang làm** |
| Phase 2 | Việt hóa text trong client (patch `Bundles2`) — vẫn gói chung 1 zip + `Cai-Viet-Hoa.bat` | Kế hoạch |
| Phase 3 | Glossary, chất lượng dịch, cập nhật theo patch game | Kế hoạch |
| Phase 4 (tùy chọn) | Thuyết minh / TTS tiếng Việt cho thoại | Kế hoạch |

---

## Phase 1 — Package overlay (phụ đề + Ctrl)

**Mục tiêu:** Sau khi drop package và chạy `Cai-Viet-Hoa.bat`, người chơi có **phụ đề tiếng Việt** (audio giữ tiếng Anh) và **giữ Ctrl** để xem bản dịch tiếng Việt (ưu tiên tooltip item) — không cần mở app cấu hình.

### 1.1 Tiếng Việt mặc định + phụ đề

#### Phạm vi

- **Không** thêm màn hình “chọn ngôn ngữ” trong tool; `config.defaults.ini` có `locale=vi`, `subtitles=on`.
- **Giữ nguyên** tiếng thoại gốc trong game.
- Hiển thị **phụ đề tiếng Việt** khi NPC/nhân vật nói / caption / hộp thoại (theo khả năng đọc text từ client hoặc OCR fallback).
- Style phụ đề: cỡ chữ, vị trí dưới giữa, nền mờ — **hardcode default** trong package (chỉ đổi qua `config.ini` nếu muốn).

#### Công việc kỹ thuật

| # | Hạng mục | Mô tả |
|---|----------|--------|
| 1.1.1 | Khảo sát nguồn phụ đề | Map dialogue EN → VI (`id` / hash / nội dung); export từ dat khi có pipeline. Xem spike Bink/FMOD trong [REA-FINDINGS.md](REA-FINDINGS.md). |
| 1.1.2 | Kho phụ đề | `data/subtitles.vi.json` (hoặc SQLite) ship trong zip. |
| 1.1.3 | Engine phụ đề | Overlay trong suốt; sync với subtitle EN trên màn hình hoặc event thoại. |
| 1.1.4 | Đồng bộ thời gian | Nhiều dòng liên tiếp; ẩn khi hết thoại. |
| 1.1.5 | Config zero-touch | `Cai-Viet-Hoa.bat` copy `config.defaults.ini` → `config.ini` nếu thiếu; không hỏi người dùng. |
| 1.1.6 | Font | Font đủ dấu trong `data/fonts/`, nhúng sẵn trong package. |

#### Tiêu chí hoàn thành (acceptance)

- [ ] Sau install: **không** bước cấu hình nào ngoài `Cai-Viet-Hoa.bat` (một lần).
- [ ] Ít nhất **một đoạn hội thoại NPC** có phụ đề VI, audio vẫn tiếng Anh.
- [ ] Gỡ package (xóa folder) → hết phụ đề, game bình thường.

---

### 1.2 Giữ **Ctrl** → hiển thị tiếng Việt

#### Phạm vi

- **Giữ Ctrl** (mặc định cố định trong `config.defaults.ini`; đổi chỉ qua `config.ini` tùy chọn).
- **Ưu tiên Phase 1:** tooltip item khi hover.
- Mở rộng nếu còn thời gian: skill/passive, quest ngắn.

#### Hành vi UX

- Không giữ Ctrl: UI game như bình thường (tiếng Anh).
- Giữ Ctrl: khung dịch VI **bên cạnh** tooltip (giữ EN để trade).
- Thả Ctrl: ẩn ngay.

#### Công việc kỹ thuật

| # | Hạng mục | Mô tả |
|---|----------|--------|
| 1.2.1 | Hotkey | Ctrl khi cửa sổ PoE2 foreground. |
| 1.2.2 | Đọc tooltip | MVP: chọn một phương án (memory hoặc OCR); ưu tiên **ít cấu hình** — auto khi loader attach. |
| 1.2.3 | Normalization | Chuẩn hóa chuỗi EN để tra `data/tooltips.vi.json`. |
| 1.2.4 | Kho tooltip + glossary | `tooltips.vi.json`, `glossary.vi.json` trong `data/`. |
| 1.2.5 | Overlay | Vị trí theo tooltip/chuột; debounce. |
| 1.2.6 | Fallback | Chuỗi chưa dịch → hiển thị ngắn *「Chưa dịch」* (không bật dịch máy mặc định). |

#### Tiêu chí hoàn thành (acceptance)

- [ ] Giữ Ctrl + hover item → ≥ 80% dòng tooltip thường có bản VI (≥ 50 mẫu test).
- [ ] Người chơi **không** cần bật tắt tính năng trong UI — hoạt động ngay sau install.
- [ ] Không crash khi vào/ra game ≥ 5 lần.

---

### 1.3 Hạ tầng package Phase 1

| # | Hạng mục | Mô tả |
|---|----------|--------|
| 1.3.1 | Cấu trúc release | Zip `PoE2-VietHoa-x.y.z.zip` chứa đủ `PoE2VietHoa.exe`, `data/`, bat, README. Repo dev: `src/` build ra release. |
| 1.3.2 | `Cai-Viet-Hoa.bat` | Kiểm tra `..\PathOfExile_x64.exe` tồn tại; tạo shortcut Desktop; (tuỳ chọn) copy vào Start Menu; khởi động thử loader 1 lần. |
| 1.3.3 | Auto-load (dễ nhất) | **Ưu tiên:** shortcut “mở game + loader”. **Tùy chọn sau:** launcher tự poll process `PathOfExile_x64.exe` cùng ổ — người chơi vẫn chỉ cần mở shortcut một lầh. |
| 1.3.4 | Phiên bản game | `README.txt` + log loader: cảnh báo nếu build PoE2 lệch bản đã test (không chặn, chỉ warn). |
| 1.3.5 | README | ≤ 10 dòng: giải nén đâu, chạy bat, shortcut, Ctrl, gỡ. |
| 1.3.6 | Telemetry | Không bắt buộc Phase 1; nếu có sau này phải opt-in rõ ràng. |

#### Definition of Done — Phase 1

- Zip release + `Cai-Viet-Hoa.bat`; tester mới làm đúng README là chơi được phụ đề + Ctrl.
- **Không** yêu cầu chỉnh registry thủ công hay cài .NET riêng (ship runtime hoặc self-contained nếu cần).

---

## Phase 2 — Việt hóa client (cùng package, bước thêm trong bat)

**Mục tiêu:** Text UI/quest/dialogue trong game — vẫn **một zip**, người chơi vẫn chỉ drop + `Cai-Viet-Hoa.bat` (bat gọi thêm bước patch an toàn hoặc `Patch-Viet-Hoa.bat` tách file trong cùng folder).

- Patch `Bundles2` / `.datc64` (tham khảo cộng đồng Ba Lan/Trung).
- Backup / `Khoi-Phuc-English.bat` trong package.
- Font UI tiếng Việt nếu cần.
- Chính sách: có thể giữ tên item tiếng Anh để filter & trade.

---

## Phase 3 — Chất lượng & vận hành

- Review dịch; glossary; CI build zip mới theo patch GGG.
- `data/` chung cho overlay (Phase 1) và patch (Phase 2).
- Cộng đồng báo thiếu dịch qua GitHub/Discord.

---

## Phase 4 (tùy chọn) — Thuyết minh tiếng Việt

- Pilot TTS/lồng tiếng; tắt mặc định; bật qua `config.ini` nếu triển khai.

---

## Thứ tự ưu tiên triển khai Phase 1

1. **1.3** — Cấu trúc zip, `Cai-Viet-Hoa.bat`, loader tìm exe cạnh folder.  
2. **1.2** — Ctrl + tooltip (giá trị thấy ngay).  
3. **1.1** — Phụ đề VI.  
4. **1.3.5** — README + alpha nội bộ.

---

## Ghi chú phiên bản

| Ngày | Nội dung |
|------|----------|
| 2025-12-25 | Tạo roadmap; Phase 1: phụ đề + Ctrl. |
| 2025-12-25 | Chốt **package drop-in**; load **dễ nhất**: folder `PoE2-VietHoa` cạnh `PathOfExile_x64.exe`, `Cai-Viet-Hoa.bat`, default Tiếng Việt không menu setting. |
| 2025-12-25 | Thêm [NGHIEP_VU.md](NGHIEP_VU.md) làm tiền đề nghiệp vụ. |