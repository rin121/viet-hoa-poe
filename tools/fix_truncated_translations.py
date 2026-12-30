# -*- coding: utf-8 -*-
"""Re-translate truncated or mixed EN/VI strings into full Vietnamese."""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(Path(__file__).resolve().parent))

from restore_full_vi import UI as RESTORE_UI, STAT as RESTORE_STAT, placeholders_ok  # noqa: E402
from translate_game_text import (  # noqa: E402
    BRACE_INNER_VI,
    EXACT as GAME_EXACT,
    KEEP_WORDS,
    MARKUP_SPLIT,
    argos_translate_raw,
    load_cache,
    restore_keep_words,
    save_cache,
)
from retranslate_quality import looks_truncated  # noqa: E402

BULK = (
    "bulk_game_text.json",
    "bulk_client_narrative.json",
    "bulk_npc_textaudio.json",
)

VI_CHAR = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.I,
)
EN_WORD = re.compile(r"\b[A-Za-z]{4,}\b")
KEEP_LOWER = {w.lower() for w in KEEP_WORDS} | {
    "manor",
    "ezomyte",
    "ezomytes",
    "ogham",
    "rune",
    "runes",
}

DANGLING = re.compile(
    r"\s(của|cho|các|với|trong|và|để|một|những|khi|nếu|hoặc|từ|về|theo|sau|trước|"
    r"đang|được|bị|sẽ|phải|đã|chưa|mà|này|đó|ấy|bằng)\s*$",
    re.I,
)

POST_REPLACE: list[tuple[str, str]] = [
    ("bá tước", "Bá tước"),
    ("Bá tước's", "Bá tước"),
    ("Lục soát nhà Grelwood", "Tìm trong Grelwood"),
    ("lục soát nhà Grelwood", "tìm trong Grelwood"),
    ("the Count", "Bá tước"),
    (" Count ", " Bá tước "),
]


def leftover_english(vi: str) -> int:
    return sum(1 for w in EN_WORD.findall(vi or "") if w.lower() not in KEEP_LOWER)


def is_mixed(en: str, vi: str) -> bool:
    """Word-salad: Vietnamese glue words plus English words copied from the source."""
    if not vi or not VI_CHAR.search(vi):
        return False
    src = {w.lower() for w in EN_WORD.findall(en or "")}
    kept = []
    for w in EN_WORD.findall(vi):
        low = w.lower()
        if low in KEEP_LOWER:
            continue
        if low in src:
            kept.append(low)
    return len(kept) >= 3


def is_truncated(en: str, vi: str) -> bool:
    if not en or not vi:
        return False
    stripped = vi.strip()
    if not stripped or stripped == "Name" or stripped == en.strip():
        return False
    en_s = en.rstrip()
    vi_s = vi.rstrip()
    if len(vi) == len(en) and vi.endswith(" "):
        return True
    if looks_truncated(en, vi):
        return True
    le = len(en.encode("utf-16-le"))
    lv = len(vi.encode("utf-16-le"))
    if abs(le - lv) <= 8 and len(en_s) > 32 and DANGLING.search(vi_s):
        return True
    if en_s and en_s[-1] in ".!?…" and vi_s and vi_s[-1] not in ".!?…»\"'" and lv >= le - 12:
        if len(en_s) > 28 and len(vi_s) >= len(en_s) * 0.45:
            return True
    return False


def needs_fix(en: str, vi: str) -> bool:
    return is_mixed(en, vi) or is_truncated(en, vi)


def polish_vi(en: str, vi: str) -> str:
    out = vi.strip()
    for a, b in POST_REPLACE:
        out = out.replace(a, b)
    out = restore_keep_words(en, out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    en_s = en.rstrip()
    if en_s and en_s[-1] in ".!?…" and out and out[-1] not in ".!?…":
        out += en_s[-1]
    return out


def full_translate(en: str, cache: dict[str, str]) -> str:
    if en in RESTORE_UI:
        return RESTORE_UI[en]
    if en in RESTORE_STAT:
        return RESTORE_STAT[en]
    if en in GAME_EXACT:
        return GAME_EXACT[en].strip()

    parts = MARKUP_SPLIT.split(en)
    out: list[str] = []
    for p in parts:
        if not p:
            continue
        if p.startswith("<") and p.endswith(">"):
            out.append(p)
        elif p.startswith("[") and p.endswith("]"):
            out.append(p)
        elif p.startswith("{") and p.endswith("}"):
            inner = p[1:-1]
            vi_inner = BRACE_INNER_VI.get(inner)
            if vi_inner and len(vi_inner) == len(inner):
                out.append("{" + vi_inner + "}")
            else:
                out.append(p)
        else:
            lead = len(p) - len(p.lstrip(" "))
            trail = len(p) - len(p.rstrip(" "))
            core = p.strip(" ")
            if not core:
                out.append(p)
                continue
            vi_core = argos_translate_raw(core, cache).strip()
            out.append((" " * lead) + vi_core + (" " * trail))
    vi = polish_vi(en, "".join(out))
    if not placeholders_ok(en, vi):
        return polish_vi(en, argos_translate_raw(en.strip(), cache))
    return vi


def rewrite_file(path: Path, cache: dict[str, str]) -> tuple[int, int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = 0
    scanned = 0
    out: dict[str, str] = {}
    items = list(data.items())
    t0 = time.time()
    for i, (en, vi) in enumerate(items):
        scanned += 1
        if en in RESTORE_UI:
            nxt = RESTORE_UI[en]
            if nxt != vi:
                vi = nxt
                changed += 1
        elif needs_fix(en, vi):
            nxt = full_translate(en, cache)
            if nxt and nxt.strip() and placeholders_ok(en, nxt):
                if leftover_english(nxt) < leftover_english(vi) or (
                    not is_truncated(en, nxt) and is_truncated(en, vi)
                ) or (is_mixed(en, vi) and not is_mixed(en, nxt)):
                    vi = nxt
                    changed += 1
        out[en] = vi
        if (i + 1) % 400 == 0:
            print(f"  {path.name}: {i + 1}/{len(items)} fixed {changed}", flush=True)
            path.write_text(json.dumps({**out, **dict(items[i + 1 :])}, ensure_ascii=False), encoding="utf-8")
            save_cache(cache)
    path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"{path.name}: fixes {changed} / {scanned} in {time.time() - t0:.1f}s")
    return changed, scanned


def main() -> int:
    cache = load_cache()
    total = 0
    for name in BULK:
        path = DATA / name
        if not path.exists():
            continue
        c, _ = rewrite_file(path, cache)
        total += c
    save_cache(cache)
    print(f"Total fixed: {total}")
    game = json.loads((DATA / "bulk_game_text.json").read_text(encoding="utf-8"))
    for sample in (
        "Search the Grelwood for evidence of the Count's activities",
        "Find the entrance to the Red Vale in the Grelwood\nSearch the Red Vale for Obelisks of Rust which contain Runes of Power",
        "Vanguard of Ogham,\r\n\r\nAll provisions sent to outposts must be returned to the Manor immediately. \r\n\r\nHonest subjects can come to me for aid. Disloyal parasites deserve to be starved.",
    ):
        if sample in game:
            print("SAMPLE =>", game[sample][:180].replace("\n", " | "))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
