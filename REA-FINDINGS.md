# REA — Kết quả khảo sát client PoE2 (Phase 1)

Khảo sát **không chạy game**, chỉ đọc artifact trên máy cài đặt hiện tại. Công cụ: [REA](https://github.com/morluto/rea) (`rea-agents` 7.2.0), **chưa cài Ghidra** → không decompile / `search-bytes` trên PE.

**Tham chiếu nghiệp vụ:** [NGHIEP_VU.md](NGHIEP_VU.md) · **Lộ trình:** [ROADMAP.md](ROADMAP.md)

---

## Cấu trúc process / file thực thi

| File | Kích thước | SHA256 (đầu) | Vai trò (suy luận) |
|------|------------|--------------|---------------------|
| `PathOfExile_x64.exe` | 495 960 B | `45e1c5eb…` | **Launcher / patcher stub**: `CreateProcessW`, `CopyFileW`, chuỗi `PathOfExile.exe`, thông báo patch/overwrite exe. |
| `Client.exe` | ~496 KB | (cùng cỡ stub) | Bản sao/alias launcher (cần xác nhận khi chạy). |
| `PathOfExile.exe` | 85 924 696 B | `e2631a38…` | **Client chính** (engine, render, audio, IO). |
| `Content.ggpk` | ~154 GB | magic `GGPK` | Pack asset GGG; REA không parse format GGPK. |

**Luồng launch (từ string launcher):** stub `PathOfExile_x64` → spawn/patch → `PathOfExile.exe`. Overlay Phase 1 nên **attach vào `PathOfExile.exe`** (process game), không phải stub 496 KB.

---

## Import DLL quan trọng (`PathOfExile.exe`)

Tổng: **36 DLL**, 521 import + 179 delay-load (`rea inspect-pe-imports`, evidence: `rea-main-exe-imports-full.json`).

| Nhóm | DLL | Gợi ý cho Việt hóa Phase 1 |
|------|-----|---------------------------|
| Đồ họa | `dxgi.dll`, `d3d11.dll`, `d3d12.dll`, `vulkan-1.dll` | Overlay ngoài: DXGI swapchain / HWND game; Phase 1 **không** hook D3D bắt buộc. |
| Thoại / nhạc | `fmod.dll`, **`fmodstudio.dll`** (delay) | Event FMOD Studio (`EventDescription::getLength`, …) — nguồn **timing thoại** tiềm năng. |
| Video / phụ đề Bink | **`bink2w64.dll`** (delay), gồm **`BinkCurrentSubtitle`** | Phụ đề cutscene/cinematic có thể đi qua Bink — **ưu tiên spike** đọc subtitle EN + map `subtitles.vi.json`. |
| Video codec | Bink API (`BinkDoFrameAsyncMulti`, `BinkSetSoundSystem`, …) | Đồng bộ phụ đề overlay với frame video. |
| Nền tảng | `EOSSDK-Win64-Shipping.dll`, `steam_api64.dll`, `Microsoft.Xbox.Services.GDK.C.Thunks.dll` | Không liên quan trực tiếp overlay text. |
| Win32 UI | `USER32.dll` (91 hàm), `GDI32`, `gdiplus.dll` | Cửa sổ game + overlay topmost/layered. |

Stub launcher chỉ import `KERNEL32`, `USER32` (`MessageBoxW`), `SHELL32`, `CRYPT32` — đúng vai trò bootstrap.

---

## Chuỗi ASCII đáng chú ý (trong `PathOfExile.exe`)

Offset ~54 802 392 (vùng thông báo pack / ngôn ngữ):

- `Content.ggpk`, `Content.ggpk is not a pack file`, truncate khi đổi version, `Unable to open Content.ggpk` (instance thứ hai).
- `Failed to set language to "` — client có **tham số / cài đặt language** (game vẫn chạy English theo NV nghiệp vụ).
- `Path of Exile 2`, `Bundles2`, `fmodstudio.dll`, `tooltip`, `Subtitle`, `language` (có trong binary; không phải lúc nào cũng là identifier code).

Build fingerprint (launcher PDB string):  
`F:\buildslave\build\poe2_production\source\build_outputs\Release_Fastx64\Clientx64.pdb` — xác nhận branch **poe2_production**, build **Release_Fastx64**.

---

## `Content.ggpk`

- Kích thước ~**154 GB**; header: `GGPK` (little-endian).
- `rea inspect-artifact` → **unsupported**; remediation REA: `inspect_file_strings`, `inspect_byte_entropy`, hoặc tool GGPK bên ngoài (LibGGPK, PyPoE, …) — **Phase 2** (patch `Bundles2`), **không** cần cho Phase 1 overlay-only.

---

## Hardening (PE)

`rea inspect-binary-hardening`: ASLR (`dynamic_base`), NX, CFG instrumented (linker claim), Authenticode present. Đọc memory từ process ngoài vẫn là vectơ phổ biến cho overlay; injection vào process **rủi ro ToS / anti-cheat** — Phase 1 thiết kế **process ngoài** (đọc memory tùy chọn sau spike, hoặc OCR).

---

## Giới hạn REA trên máy hiện tại

| Thao tác | Kết quả |
|----------|---------|
| `rea inspect-pe-imports`, `inspect-artifact`, `inspect-file-strings`, `inspect-binary-hardening` | OK |
| `rea search-bytes` trên PE | Cần **Ghidra** (hoặc IDA) — `GHIDRA_INSTALL_DIR` chưa set |
| `rea inspect-artifact Content.ggpk` | Format không hỗ trợ |
| Decompile / `open_binary` | Cần Ghidra |

---

## Khuyến nghị kỹ thuật cho Phase 1 (overlay)

1. **Process target:** `PathOfExile.exe` (window class / title scan hoặc auto-detect cùng thư mục với `PoE2-VietHoa/`).
2. **Phụ đề (NV-PD):** spike theo thứ tự  
   - **A)** Hook/read **Bink** subtitle (`BinkCurrentSubtitle`) nếu đọc được từ process ngoài (DLL export).  
   - **B)** Theo dõi event **FMOD Studio** (thời lượng / tên event) + map `subtitles.vi.json`.  
   - **C)** OCR vùng subtitle EN trên màn hình (fallback, chậm hơn).
3. **Ctrl + tooltip (NV-CTRL):** không có symbol rõ từ REA; MVP **OCR vùng tooltip** hoặc **clipboard/export** nếu có; sau khi có Ghidra — pattern memory cho item text. Panel VI **cạnh** tooltip (đã chốt UX).
4. **Không patch** `Content.ggpk` / `Bundles2` trong Phase 1 (NV gỡ = xóa folder).

---

## File evidence trong repo (local)

| File | Nội dung |
|------|----------|
| `rea-pe-imports.json` | Import stub `PathOfExile_x64.exe` |
| `rea-main-exe-imports-full.json` | Import đầy đủ `PathOfExile.exe` |
| `rea-inspect-main-exe-summary.json` | `inspect-artifact` client chính |
| `rea-main-hardening.json` | PE hardening |
| `rea-content-ggpk.json` | Lỗi unsupported + leading bytes |
| `rea-launcher-strings-full.json` | Printable strings launcher |

---

## Việc tiếp theo (tùy chọn)

- Cài **Ghidra 12.x + JDK 25+**, set `GHIDRA_INSTALL_DIR`, `rea setup` → decompile vùng UI/tooltip.
- Tool GGPK chỉ đọc index (không 154 GB full read) để lên pipeline Phase 2.
- Spike overlay: HWND + hotkey Ctrl + POC phụ đề Bink/FMOD.

**Đã scaffold (2025-12-25):** `src/PoE2VietHoa/` — overlay WPF + OCR Windows (`Build.bat` → `PoE2VietHoa.exe`). Thay OCR bằng Bink/FMOD khi có spike thành công.