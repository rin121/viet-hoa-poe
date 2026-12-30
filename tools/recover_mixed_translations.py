# -*- coding: utf-8 -*-
"""Restore full Vietnamese maps after word-by-word mixed EN/VI overwrite."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BACKUP = DATA / "mt-backup-before-full"
SNAP = DATA / "mt-backup-mixed-20261227"

VI_CHAR = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.I,
)
EN_WORD = re.compile(r"\b[A-Za-z]{4,}\b")
KEEP = {
    "grelwood",
    "ogham",
    "clearfell",
    "manor",
    "renly",
    "varric",
    "finn",
    "wraeclast",
    "ezomyte",
    "ezomytes",
}

FILES = (
    "bulk_game_text.json",
    "bulk_npc_textaudio.json",
    "bulk_client_narrative.json",
)


def leftover_english(vi: str) -> int:
    words = EN_WORD.findall(vi or "")
    return sum(1 for w in words if w.lower() not in KEEP)


def is_mixed(vi: str) -> bool:
    if not vi or not VI_CHAR.search(vi):
        return False
    return leftover_english(vi) >= 2


def score(vi: str) -> tuple[int, int, int]:
    """Higher is better: Vietnamese letters, fewer leftover English, longer text."""
    vi = vi or ""
    viet = len(VI_CHAR.findall(vi))
    return (viet, -leftover_english(vi), len(vi.strip()))


def load(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def main() -> int:
    SNAP.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        src = DATA / name
        if src.exists():
            shutil.copy2(src, SNAP / name)

    for name in FILES:
        cur = load(DATA / name)
        bak = load(BACKUP / name)
        changed = 0
        out: dict[str, str] = {}
        keys = set(cur) | set(bak)
        for en in keys:
            now = cur.get(en, "")
            old = bak.get(en, "")
            pick = now
            if old and (is_mixed(now) or leftover_english(now) > leftover_english(old) + 1):
                if score(old) > score(now):
                    pick = old
                    changed += 1
            elif not now and old:
                pick = old
                changed += 1
            if pick:
                out[en] = pick
        (DATA / name).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        mixed_left = sum(1 for v in out.values() if is_mixed(v))
        print(f"{name}: restored {changed}, mixed left {mixed_left}, entries {len(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
