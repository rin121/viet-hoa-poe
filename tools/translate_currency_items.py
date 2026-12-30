# -*- coding: utf-8 -*-
"""Dịch mô tả / hướng dẫn currency (CurrencyItems.datc64) và tên ngọc thường."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BACKUP = ROOT / "backup-ggpk"
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_vi_patch import collect_utf16_strings
from ensure_english_currency_dat import resolve_currency_dat_for_rebuild
from translate_game_text import argos_translate_raw, load_cache, save_cache

CURRENCY_NAMES: dict[str, str] = {
    "Exalted Orb": "Ngọc Thăng thiên",
    "Greater Exalted Orb": "Ngọc Thăng thiên lớn",
    "Perfect Exalted Orb": "Ngọc Thăng thiên hoàn hảo",
    "Regal Orb": "Ngọc Vương giả",
    "Greater Regal Orb": "Ngọc Vương giả lớn",
    "Perfect Regal Orb": "Ngọc Vương giả hoàn hảo",
    "Chromatic Orb": "Ngọc Sắc màu",
    "Orb of Fusing": "Ngọc Kết nối",
    "Orb of Alteration": "Ngọc Biến đổi",
    "Orb of Scouring": "Ngọc Tẩy rửa",
    "Orb of Unmaking": "Ngọc Giải tạo",
    "Orb of Alchemy": "Ngọc Giả kim",
    "Orb of Transmutation": "Ngọc Biến hình",
    "Greater Orb of Transmutation": "Ngọc Biến hình lớn",
    "Perfect Orb of Transmutation": "Ngọc Biến hình hoàn hảo",
    "Orb of Augmentation": "Ngọc Cường hóa",
    "Greater Orb of Augmentation": "Ngọc Cường hóa lớn",
    "Perfect Orb of Augmentation": "Ngọc Cường hóa hoàn hảo",
    "Orb of Chance": "Ngọc May rủi",
    "Chaos Orb": "Ngọc Hỗn độn",
    "Greater Chaos Orb": "Ngọc Hỗn độn lớn",
    "Perfect Chaos Orb": "Ngọc Hỗn độn hoàn hảo",
    "Vaal Orb": "Ngọc Vaal",
    "Divine Orb": "Ngọc Thần thánh",
}

# Mô tả/hướng dẫn chuẩn PoE (tooltip tím + dòng italic)
CURRENCY_TEXT: dict[str, str] = {
    "Augments a Magic Item with a new random modifier": "Cường hóa vật phép bằng một thuộc tính ngẫu nhiên mới",
    "Augments a Rare Item with a new random modifier": "Cường hóa vật hiếm bằng một thuộc tính ngẫu nhiên mới",
    "Augments a [ItemRarity|Magic] item with a new random modifier": "Cường hóa [ItemRarity|Vật phép] bằng một thuộc tính ngẫu nhiên mới",
    "Augments a [ItemRarity|Rare] item with a new random modifier": "Cường hóa [ItemRarity|Vật hiếm] bằng một thuộc tính ngẫu nhiên mới",
    "Right click this item then left click a Magic Item to apply it.": "Bấm phải vật phẩm này, rồi bấm trái một vật phép để dùng.",
    "Right click this item then left click a Rare Item to apply it.": "Bấm phải vật phẩm này, rồi bấm trái một vật hiếm để dùng.",
    "Right click this item then left click a magic item to apply it. Magic items can have up to two random modifiers.": "Bấm phải vật phẩm này, rồi bấm trái một vật phép để dùng. Vật phép có tối đa hai thuộc tính ngẫu nhiên.",
    "Right click this item then left click a rare item to apply it. Rare items can have up to six random modifiers.": "Bấm phải vật phẩm này, rồi bấm trái một vật hiếm để dùng. Vật hiếm có tối đa sáu thuộc tính ngẫu nhiên.",
    "Magic Items can have up to two random modifiers.": "Vật phép có tối đa hai thuộc tính ngẫu nhiên.",
    "Rare Items can have up to six random modifiers.": "Vật hiếm có tối đa sáu thuộc tính ngẫu nhiên.",
    "magic items can have up to two random modifiers.": "Vật phép có tối đa hai thuộc tính ngẫu nhiên.",
    "rare items can have up to six random modifiers.": "Vật hiếm có tối đa sáu thuộc tính ngẫu nhiên.",
    "Upgrades a normal item to a magic item": "Nâng vật thường thành vật phép",
    "Upgrades a Normal Item to a Magic Item": "Nâng vật thường thành vật phép",
    "Upgrades a magic item to a rare item": "Nâng vật phép thành vật hiếm",
    "Upgrades a Magic Item to a Rare Item": "Nâng vật phép thành vật hiếm",
    "Upgrades a normal item to a random rarity": "Nâng vật thường lên độ hiếm ngẫu nhiên",
    "Upgrades a Normal Item to a random rarity": "Nâng vật thường lên độ hiếm ngẫu nhiên",
    "Upgrades a magic item to a rare item with a new random modifier": "Nâng vật phép thành vật hiếm với một thuộc tính ngẫu nhiên mới",
    "Removes all modifiers from an item": "Gỡ mọi thuộc tính khỏi vật phẩm",
    "Destroys all modifiers on an item": "Hủy mọi thuộc tính trên vật phẩm",
    "Reforges the links between sockets on an item": "Tạo lại liên kết giữa các ô khảm trên vật phẩm",
    "Reforges the colour of sockets on an item": "Tạo lại màu các ô khảm trên vật phẩm",
    "Reforges a magic item with new random modifiers": "Tạo lại thuộc tính ngẫu nhiên mới cho vật phép",
    "Improves the quality of a weapon or armour": "Tăng chất lượng vũ khí hoặc giáp",
    "Shift click to unstack.": "Giữ Shift và bấm để tách chồng.",
    "Press and hold <<xbox_button_a>> to unstack.": "Nhấn giữ <<xbox_button_a>> để tách chồng.",
    "Unstack Half": "Tách một nửa",
    "Right click to drink. Can only hold charges while in belt. Refill at [Wells|Wells] or by killing monsters.": "Bấm phải để uống. Chỉ nạp khi đeo lưng. Nạp tại [Wells|Giếng] hoặc giết quái.",
    "An Orb of Fusing will reforge an item with new random links between sockets.": "Ngọc Kết nối tạo lại liên kết ngẫu nhiên giữa các ô khảm.",
    "A Jeweller's Orb will reforge an item with new random sockets and colours.": "Ngọc Thợ kim hoàn tạo lại số ô khảm và màu ngẫu nhiên.",
}

CLIENT_FIXES = {
    "Dịch sang unstack.": "Giữ Shift và bấm để tách chồng.",
    "Dịch sang UNSTACK.": "Giữ Shift và bấm để tách chồng.",
    "Nhấn và giữ <<xbox_button_a>> để unstack.": "Nhấn giữ <<xbox_button_a>> để tách chồng.",
}

LATIN = re.compile(r"[A-Za-z]{4,}")
CURRENCY_HINT = re.compile(
    r"(orb |currency|right click|left click|unstack|reforg|upgrade|augment|modifier|socket|stack)",
    re.I,
)


def load_json(path: Path) -> dict[str, str]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def save_json(path: Path, data: dict[str, str]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _is_translatable_line(s: str) -> bool:
    if len(s) < 10 or len(s) > 1200:
        return False
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]+", s):
        return False
    if not LATIN.search(s):
        return False
    if "Metadata" in s or s.startswith("Audio/"):
        return False
    if " " not in s and "[" not in s:
        return False
    return bool(CURRENCY_HINT.search(s) or "item" in s.lower() or "[" in s)


def collect_currency_strings_from_bulk() -> set[str]:
    path = DATA / "bulk_game_text.json"
    if not path.exists():
        return set()
    data = load_json(path)
    return {k for k in data if _is_translatable_line(k)}


def collect_currency_strings() -> set[str]:
    out: set[str] = set()
    p = resolve_currency_dat_for_rebuild()
    if p.exists():
        for s in collect_utf16_strings(p.read_bytes()):
            if _is_translatable_line(s):
                out.add(s)
    # GGPK đã patch Việt: vẫn cập nhật bulk theo key EN đã lưu
    from ensure_english_currency_dat import english_score

    if english_score(p) < 2 if p.exists() else True:
        out |= collect_currency_strings_from_bulk()
    return out


def translate_missing(en: str, cache: dict[str, str]) -> str:
    for key in (en, en.strip()):
        if key in CURRENCY_TEXT:
            return CURRENCY_TEXT[key]
        if key in cache:
            return cache[key]
    vi = argos_translate_raw(en, cache).strip()
    if vi and vi != en.strip():
        return vi
    return en


def needs_translation(en: str, vi: str | None) -> bool:
    if not vi or vi.strip() == en.strip() or vi.strip() == "Name":
        return True
    if vi.startswith("Dịch sang") or "unstack." in vi.lower() and "tách" not in vi.lower():
        return True
    if LATIN.search(vi) and sum(c.isalpha() for c in vi if c.isascii()) > max(12, len(vi) * 0.55):
        return True
    return False


def merge_bulk() -> None:
    cache = load_cache()
    from_strings = collect_currency_strings()
    targets = dict(CURRENCY_TEXT)
    targets.update(CLIENT_FIXES)
    for i, en in enumerate(sorted(from_strings)):
        if en in targets:
            continue
        vi = translate_missing(en, cache)
        if vi != en:
            targets[en] = vi
        if i and i % 40 == 0:
            save_cache(cache)
            print(f"  currency MT {i}/{len(from_strings)}", flush=True)
    save_cache(cache)

    paths = {
        "bulk_client_narrative.json": DATA / "bulk_client_narrative.json",
        "bulk_game_text.json": DATA / "bulk_game_text.json",
        "bulk_item_names.json": DATA / "bulk_item_names.json",
    }
    for name, path in paths.items():
        if not path.exists():
            continue
        data = load_json(path)
        changed = 0
        merge_keys = CURRENCY_NAMES if name == "bulk_item_names.json" else targets
        if name == "bulk_item_names.json":
            for en, vi in CURRENCY_NAMES.items():
                if data.get(en) != vi:
                    data[en] = vi
                    changed += 1
            save_json(path, data)
            print(f"{name}: updated {changed}, total {len(data)}")
            continue
        for en, vi in merge_keys.items():
            old = data.get(en)
            if old != vi:
                data[en] = vi
                changed += 1
        save_json(path, data)
        print(f"{name}: updated {changed}, total {len(data)}")
    save_cache(cache)


def main() -> int:
    dat = BACKUP / "Data_Balance_CurrencyItems.datc64"
    if dat.exists():
        print(f"CurrencyItems strings from dat: {len(collect_currency_strings())}")
    else:
        print("Chưa có backup-ggpk/Data_Balance_CurrencyItems.datc64 — chạy Patch-Viet-Hoa (tắt game) để trích xuất.")
    merge_bulk()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())