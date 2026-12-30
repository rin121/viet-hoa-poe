# Cách làm Việt hóa trong game (GGPK in-place)

Tài liệu thao tác cho người bảo trì. Nghiệp vụ tổng quan: [NGHIEP_VU.md](NGHIEP_VU.md). Vì sao không dùng zip patch: [GHI-CHU-PATCH-GGPK.md](GHI-CHU-PATCH-GGPK.md).

## Mục tiêu hiện tại (ưu tiên)

| Ưu tiên | Nội dung | Nguồn dữ liệu |
|--------|----------|----------------|
| **1** | Tên + mô tả base item | `Data/Balance/BaseItemTypes.datc64` |
| **2** | Thoại / quest / hộp thoại NPC | **`NPCTextAudio.datc64`** (chính), `ClientStrings.datc64`, `FlavourText.datc64` |
| **3** | Nhãn UI, class, stat tooltip chính | `ClientStrings`, `ItemClasses`, `Words`, `stat_descriptions.csd` |
| **Sau** | Tooltip lồng (Alt-hover keyword, *Grants Skill*) | `inspect_tooltip_exact.json`, gem CSD — **chưa bật** (`INCLUDE_INSPECT_TOOLTIPS = False`) |

Audio NPC giữ tiếng Anh (P4). Overlay phụ đề OCR là lớp riêng (`data/subtitles.vi.json`), không thay pipeline GGPK.

## Ràng buộc kỹ thuật (bắt buộc)

1. **Cùng độ dài ký tự UTF-16** mỗi chuỗi thay thế (hàm `pad(en, vi)`).
2. Chỉ **InPlacePatch** — sửa byte trong bundle gốc, không tạo index/bundle mới (tránh rollback khi client GGG patch).
3. **Game phải tắt** khi ghi `Content.ggpk`.
4. Nguồn English gốc: `backup-ggpk/` (ưu tiên khi build).

## Luồng một lần patch

```text
backup-ggpk/          # ClientStrings, BaseItemTypes English
data/ggpk-known/      # Bản sao các bảng đã extract
        │
        ▼
tools/generate_bulk_translations.py
        → data/bulk_item_names.json
        → data/bulk_client_narrative.json
        → data/bulk_npc_textaudio.json
        → data/npc_story_exact.json (câu thoại ưu tiên, chỉnh tay)
        │
        ▼
tools/build_vi_patch.py
        → data/ggpk-vi/Data_Balance_*.datc64
        → data/ggpk-vi/Data_StatDescriptions_*.csd
        │
        ▼
tools/InPlacePatch/.../InPlacePatch.exe Content.ggpk data/ggpk-vi
        │
        ▼
(tùy chọn) copy ClientStrings.datc64 → ../Data/Balance/ nếu client đọc file lỏng
```

**Lệnh người chơi / maintainer:** `Patch-Viet-Hoa.bat` (đã gọi generate + build + InPlacePatch).

**Khôi phục English:** `Khoi-Phuc-English.bat`.

## File tool chính

| File | Việc |
|------|------|
| `tools/generate_bulk_translations.py` | Sinh map item + narrative (cụm từ cùng độ dài). |
| `tools/build_vi_patch.py` | Gộp `EXACT`, bulk JSON, `PHRASES`, auto-scan; xuất blob cùng size. |
| `tools/inspect_tooltip_exact.json` | Alt-inspect (tắt mặc định). |
| `tools/InPlacePatch` | Ghi blob vào đúng offset bundle trong GGPK. |
| `tools/LibGGPK3/win-x64/ExtractBundledGGPK3.exe` | Extract bảng mới từ GGPK (dev). |

## Cách bổ sung bản dịch

### Item (`bulk_item_names.json`)

1. Thêm token vào `ITEM_TOKENS` trong `generate_bulk_translations.py` (hoặc `NAME_WORDS` trong `build_vi_patch.py`).
2. Chạy lại `generate_bulk_translations.py` — entry được sinh nếu ít nhất một token đổi.
3. Với tên unique cần đẹp: thêm cặp **nguyên chuỗi** vào `bulk_item_names.json` (độ dài VI ≤ EN, `pad` phần đuôi).

### Thoại NPC (`bulk_npc_textaudio.json`)

1. Cụm từ cùng độ dài + `npc_story_exact.json` (câu ưu tiên).
2. **`python generate_bulk_translations.py --mt`** — MyMemory dịch phần còn lại trong `NPCTextAudio.datc64`, cache tại `data/npc_mt_cache.json` (lần sau chỉ dịch dòng mới).
3. Placeholder `{not}` / `{can}` → `{ko }` / `{có }` (giữ đúng 5 ký tự trong ngoặc).

`Patch-Viet-Hoa.bat` gọi `--mt` mặc định; lần đầu có thể ~30–60 phút (~8k dòng).

### Thoại / quest (`bulk_client_narrative.json`)

1. Thêm cụm `(en, vi)` **cùng độ dài** vào `DIALOGUE_PHRASES` trong `generate_bulk_translations.py`.
2. Hoặc thêm câu nguyên văn vào JSON (sau khi đã `pad` tay).
3. Build lại; narrative nằm trong `ClientStrings` + `FlavourText`.

### Stat / nhãn UI

- `EXACT` / `PHRASES` trong `build_vi_patch.py`, hoặc quote trong `stat_descriptions.csd` (chỉ phần trước `lang "`).

## Kiểm tra nhanh

1. Extract `BaseItemTypes.datc64` sau patch → tìm UTF-16 tên đã đổi (ví dụ không còn `Lesser Iron Rune` hoặc có chuỗi Việt cùng offset).
2. In-game: tên item trên thẻ, NPC quest text, không crash khi mở GGG patcher.

## Giới hạn (trung thực)

- **Có thể phủ hầu hết chữ** trong các bảng `Data/Balance/*.datc64` đã đưa vào pipeline (schema PoE2 ~1 400 bảng; đang patch lô cốt lõi ~8).
- **Ràng buộc cùng độ dài UTF-16** không cho phép dịch máy “đẹp” từng câu như POE locale chính thức; thoại NPC đầy đủ cần `npc_story_exact.json` + mở rộng `DIALOGUE_PHRASES` / export từ poe2db sau này.
- Việt dài hơn Anh → **cắt chữ** hoặc viết tắt; câu chưa map vẫn còn English lẫn Việt cho đến khi bổ sung map.
- Tên riêng boss/NPC (Renly, Clearfell…) thường **giữ English** trong map tự động.
- Không grep raw 145 GB GGPK tìm UTF-16 — chữ nằm trong **bundle nén**; dùng extract hoặc InPlacePatch.