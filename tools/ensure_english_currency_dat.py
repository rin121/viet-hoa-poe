# -*- coding: utf-8 -*-
"""Giữ bản CurrencyItems.datc64 tiếng Anh — không ghi đè bằng file đã patch Việt."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUP = ROOT / "backup-ggpk"
SOURCE_DIR = ROOT / "data" / "source-dat"
SOURCE = SOURCE_DIR / "Data_Balance_CurrencyItems.datc64"
LIVE = BACKUP / "Data_Balance_CurrencyItems.datc64"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_vi_patch import collect_utf16_strings

EN_MARKERS = (
    "Augments a [ItemRarity|Magic] item with a new random modifier",
    "Right click this item then left click a magic item to apply it.",
    "Upgrades a [ItemRarity|Normal]",
    "Removes all modifiers from an item",
)


def english_score(path: Path) -> int:
    if not path.exists():
        return 0
    strings = set(collect_utf16_strings(path.read_bytes()))
    return sum(1 for m in EN_MARKERS if m in strings)


def resolve_currency_dat_for_rebuild() -> Path:
    """File .datc64 dùng làm khung EN cho rebuild (pointer + chuỗi gốc)."""
    if english_score(LIVE) >= 2:
        return LIVE
    if english_score(SOURCE) >= 2:
        if not english_score(LIVE):
            SOURCE_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SOURCE, LIVE)
        return SOURCE if SOURCE.exists() else LIVE
    return LIVE


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--after-extract",
        action="store_true",
        help="Gọi sau khi ExtractKnown ghi vào backup-ggpk",
    )
    args = ap.parse_args()

    if not args.after_extract:
        path = resolve_currency_dat_for_rebuild()
        print(f"CurrencyItems rebuild source: {path} (score EN {english_score(path)})")
        return 0 if path.exists() else 1

    if not LIVE.exists():
        print("Không thấy backup-ggpk/Data_Balance_CurrencyItems.datc64")
        return 1

    score = english_score(LIVE)
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)

    if score >= 2:
        shutil.copy2(LIVE, SOURCE)
        print(f"Lưu bản EN CurrencyItems -> {SOURCE} (markers {score})")
        return 0

    if english_score(SOURCE) >= 2:
        shutil.copy2(SOURCE, LIVE)
        print(
            "GGPK đã patch Việt — khôi phục CurrencyItems EN từ data/source-dat "
            f"(markers {english_score(SOURCE)})"
        )
        return 0

    print(
        "WARN: GGPK đã Việt hóa — tiếp tục patch từ bulk + file CurrencyItems hiện tại "
        "(không có khung EN trong source-dat). Muốn khung EN gốc: verify file game rồi "
        "xóa backup-ggpk/Data_Balance_CurrencyItems.datc64 và patch lại."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())