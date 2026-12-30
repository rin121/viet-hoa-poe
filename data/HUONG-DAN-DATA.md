# Dữ liệu dịch (offline, không API)

Overlay **không gọi dịch máy / API mạng**. Luồng tooltip khi giữ Ctrl:

1. OCR Windows đọc chữ EN trên màn hình (theo **từng dòng**).
2. Ưu tiên thẻ item trong `tooltips.vi.json` → `items` (dịch đủ, chất lượng cao).
3. Không khớp thẻ → **dịch offline từng dòng**: từ điển `lines` + **mẫu câu** (`% increased…`, damage, item level…) + `glossary.vi.json`.
4. Dòng vẫn không map được → `「Chưa dịch」` + giữ EN gốc trên dòng đó.

## Bổ sung bản dịch chất lượng

- `tooltips.vi.json` → `lines`: key EN chữ thường → VI.
- `tooltips.vi.json` → `items`: thẻ đủ text + `match` fingerprints.
- `glossary.vi.json` → thuật ngữ dùng chung (Life, Armour, Shortsword…).
- Chuỗi lệch ghi `logs/tooltip-misses.log`.

## Phase sau

Extract text từ `Bundles2` / dat → merge hàng loạt vào JSON (bản dịch “offline trước” đầy đủ hơn).
