# -*- coding: utf-8 -*-
"""EN->VI chỉ mô tả skill (ActiveSkills), không dịch tên ngọc."""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUP = ROOT / "backup-ggpk"
DATA = ROOT / "data"
EXACT_PATH = DATA / "skill_descriptions_exact.json"
OUT_PATH = DATA / "bulk_skill_descriptions.json"
CACHE_PATH = DATA / "skill_description_mt_cache.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_vi_patch import collect_utf16_strings  # noqa: E402
from translate_skill_gems import (  # noqa: E402
    active_skill_strings,
    is_active_skill_line,
    skill_gem_names,
)
from translate_stat_csd import translate_stat  # noqa: E402

SKIP_STRING = re.compile(
    r"^(Data/|Metadata/|Art/)|\.(dds|ais|cgd|otc|fol|mat|it|ao|fx)$",
    re.IGNORECASE,
)


def load_json(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def is_skill_description(text: str, gem_names: set[str]) -> bool:
    if not is_active_skill_line(text):
        return False
    if text in gem_names:
        return False
    if text.strip() in gem_names:
        return False
    if len(text) < 22:
        return False
    if SKIP_STRING.search(text):
        return False
    # Tooltip mô tả: câu có dấu chấm hoặc markup PoE, không phải id ngắn.
    if "." in text or "[" in text or "{" in text:
        return True
    if len(text) >= 48 and " " in text:
        return True
    return False


def collect_descriptions() -> list[str]:
    gem_names = set(skill_gem_names())
    out: list[str] = []
    seen: set[str] = set()
    for s in active_skill_strings():
        if s in seen or not is_skill_description(s, gem_names):
            continue
        seen.add(s)
        out.append(s)
    return out


def fill_mt(mapping: dict[str, str], lines: list[str], *, limit: int, sleep_s: float) -> int:
    from deep_translator import MyMemoryTranslator

    cache = load_json(CACHE_PATH)
    argos = load_json(DATA / "argos_mt_cache.json")
    translator = MyMemoryTranslator(source="english", target="vietnamese")
    todo = [s for s in lines if mapping.get(s, s).strip() == s.strip()]
    if limit > 0:
        todo = todo[:limit]
    added = 0
    for i, en in enumerate(todo):
        if en in cache and cache[en].strip() and cache[en].strip() != en.strip():
            mapping[en] = cache[en]
            continue
        try:
            if "[" in en or "{" in en:
                vi = translate_stat(en, argos)
            else:
                vi = translator.translate(en)
            vi = vi.strip()
            if vi and vi != en:
                mapping[en] = vi
                cache[en] = vi
                added += 1
        except Exception as ex:
            print(f"  skip ({ex!r}): {en[:70]!r}")
        if i and i % 30 == 0:
            CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
            OUT_PATH.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
            print(f"  progress {i}/{len(todo)} added {added}", flush=True)
        time.sleep(sleep_s)
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return added


def strip_gem_names_from_item_bulk(gem_names: set[str]) -> int:
    path = DATA / "bulk_item_names.json"
    items = load_json(path)
    removed = 0
    for name in list(items):
        if name in gem_names:
            del items[name]
            removed += 1
    if removed:
        path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return removed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mt", action="store_true")
    ap.add_argument("--mt-limit", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=0.08)
    ap.add_argument("--strip-gem-names", action="store_true", help="Xóa tên ngọc khỏi bulk_item_names.json")
    args = ap.parse_args()

    exact = load_json(EXACT_PATH)
    mapping = load_json(OUT_PATH)
    mapping.update(exact)

    gems = set(skill_gem_names())
    lines = collect_descriptions()
    print(f"skill descriptions to map: {len(lines)} (exact {len(exact)})")

    if args.mt:
        added = fill_mt(mapping, lines, limit=args.mt_limit, sleep_s=args.sleep)
        print(f"MT added {added}")
    for en, vi in exact.items():
        mapping[en] = vi

    OUT_PATH.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
    mapped = sum(1 for s in lines if mapping.get(s, s).strip() != s.strip())
    print(f"wrote {len(mapping)} entries, covered {mapped}/{len(lines)} descriptions -> {OUT_PATH}")

    if args.strip_gem_names:
        n = strip_gem_names_from_item_bulk(gems)
        print(f"removed {n} gem names from bulk_item_names.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())