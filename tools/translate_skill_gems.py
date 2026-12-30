# -*- coding: utf-8 -*-
"""Build EN→VI maps for skill gem names (BaseItemTypes) and ActiveSkills text."""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUP = ROOT / "backup-ggpk"
DATA = ROOT / "data"
EXACT_PATH = DATA / "skill_gems_exact.json"
OUT_PATH = DATA / "bulk_skill_gems.json"
CACHE_PATH = DATA / "skill_mt_cache.json"
ITEM_NAMES = DATA / "bulk_item_names.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compact_fit as cf  # noqa: E402
import rebuild_full_patch as r  # noqa: E402
from build_vi_patch import collect_utf16_strings  # noqa: E402
from translate_stat_csd import translate_stat  # noqa: E402

MARKUP_SPLIT = re.compile(r"(\{[^}]*\}|<[^>]*>|\[[^\]]*\])")
SKIP_STRING = re.compile(
    r"^(Data/|Metadata/|Art/)|\.(dds|ais|cgd|otc|fol|mat|it|ao|fx|png)$",
    re.IGNORECASE,
)

GEM_CLASS_IDS: set[int] | None = None


def load_exact() -> dict[str, str]:
    if not EXACT_PATH.exists():
        return {}
    raw = json.loads(EXACT_PATH.read_text(encoding="utf-8"))
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def load_json(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def gem_class_ids() -> set[int]:
    global GEM_CLASS_IDS
    if GEM_CLASS_IDS is not None:
        return GEM_CLASS_IDS
    ic_buf = (BACKUP / "Data_Balance_ItemClasses.datc64").read_bytes()
    ic_sep = ic_buf.find(b"\xbb" * 8)
    table = cf.schema_tables()["ItemClasses"]
    rows = int.from_bytes(ic_buf[:4], "little")
    row_size = (ic_sep - 4) // rows
    name_off = 0
    for col in table["columns"]:
        if col.get("name") == "Name":
            break
        name_off += cf.column_width(col)
    names: list[str] = []
    for row in range(rows):
        base = 4 + row * row_size
        ptr = struct.unpack_from("<Q", ic_buf, base + name_off)[0]
        names.append(r.read_utf16(ic_buf, ic_sep + ptr))
    GEM_CLASS_IDS = {
        i for i, n in enumerate(names) if "Gem" in n or n in {"Skill Gems", "Support Gems"}
    }
    return GEM_CLASS_IDS


def skill_gem_names() -> list[str]:
    buf = (BACKUP / "Data_Balance_BaseItemTypes.datc64").read_bytes()
    sep = buf.find(b"\xbb" * 8)
    table = cf.schema_tables()["BaseItemTypes"]
    rows = int.from_bytes(buf[:4], "little")
    row_size = (sep - 4) // rows
    name_off = ic_off = None
    off = 0
    for col in table["columns"]:
        if col.get("name") == "Name":
            name_off = off
        if col.get("name") == "ItemClass":
            ic_off = off
        off += cf.column_width(col)
    if name_off is None or ic_off is None:
        raise RuntimeError("BaseItemTypes schema missing Name/ItemClass")
    gems: list[str] = []
    seen: set[str] = set()
    ids = gem_class_ids()
    for row in range(rows):
        base = 4 + row * row_size
        ic_idx = struct.unpack_from("<i", buf, base + ic_off)[0]
        if ic_idx not in ids:
            continue
        ptr = struct.unpack_from("<Q", buf, base + name_off)[0]
        name = r.read_utf16(buf, sep + ptr)
        if not name or name in seen:
            continue
        seen.add(name)
        gems.append(name)
    return gems


def is_active_skill_line(s: str) -> bool:
    if len(s) < 3 or len(s) > 900 or "\x00" in s:
        return False
    if SKIP_STRING.search(s):
        return False
    if not re.search(r"[A-Za-z]{3}", s):
        return False
    if s.startswith("http"):
        return False
    return True


def active_skill_strings() -> list[str]:
    path = BACKUP / "Data_Balance_ActiveSkills.datc64"
    if not path.exists():
        print("missing", path, "(run CDN extract for ActiveSkills)")
        return []
    seen: set[str] = set()
    out: list[str] = []
    for s in collect_utf16_strings(path.read_bytes()):
        if s in seen or not is_active_skill_line(s):
            continue
        seen.add(s)
        out.append(s)
    return out


def translate_gem_name(en: str, cache: dict[str, str]) -> str:
    if en in cache:
        return cache[en]
    parts = en.split()
    # Giữ tên riêng / số La Mã; dịch từng từ phổ biến.
    tokens = {
        "Greater": "Lớn",
        "Lesser": "Nhỏ",
        "Support": "Hỗ trợ",
        "Storm": "Bão",
        "Fire": "Lửa",
        "Cold": "Băng",
        "Ice": "Băng",
        "Lightning": "Sét",
        "Chaos": "Hỗn",
        "Poison": "Độc",
        "Spirit": "Linh",
        "Summon": "Triệu",
        "Raise": "Gọi",
        "Bolt": "Tia",
        "Arrow": "Tên",
        "Shot": "Bắn",
        "Strike": "Đòn",
        "Slam": "Đập",
        "Shield": "Khiên",
        "Warrior": "Chiến binh",
        "Minion": "Lính",
        "Totem": "Trụ",
        "Trap": "Bẫy",
        "Mine": "Mìn",
        "Aura": "Hào quang",
        "Curse": "Nguyền",
        "Warcry": "Gầm",
        "Offering": "Hiến tế",
        "Grenade": "Lựu đạn",
        "Crossbow": "Nỏ",
        "Spear": "Giáo",
        "Flail": "Chùy",
        "Quarterstaff": "Côn",
    }
    vi_parts: list[str] = []
    changed = False
    for w in parts:
        bare = w.rstrip("'s") if w.endswith("'s") else w
        if bare in tokens:
            vi_parts.append(tokens[bare])
            changed = True
        else:
            vi_parts.append(w)
    if changed and " ".join(vi_parts) != en:
        vi = " ".join(vi_parts)
        cache[en] = vi
        return vi
    return en


def fill_mt(mapping: dict[str, str], lines: list[str], *, limit: int, sleep_s: float) -> int:
    from deep_translator import MyMemoryTranslator

    cache = load_json(CACHE_PATH)
    translator = MyMemoryTranslator(source="english", target="vietnamese")
    todo = [s for s in lines if s not in mapping or mapping[s].strip() == s.strip()]
    if limit > 0:
        todo = todo[:limit]
    added = 0
    argos = load_json(DATA / "argos_mt_cache.json")
    for i, en in enumerate(todo):
        if en in cache and cache[en].strip() and cache[en].strip() != en.strip():
            mapping[en] = cache[en]
            continue
        try:
            if "[" in en or "{" in en:
                vi = translate_stat(en, argos)
            elif len(en) < 48 and "\n" not in en:
                vi = translate_gem_name(en, cache)
                if vi == en:
                    vi = translator.translate(en)
            else:
                vi = translator.translate(en)
            vi = vi.strip()
            if vi and vi != en:
                mapping[en] = vi
                cache[en] = vi
                added += 1
        except Exception as ex:
            print(f"  skip MT ({ex!r}): {en[:70]!r}")
        if i and i % 40 == 0:
            CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
            OUT_PATH.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
            print(f"  progress {i}/{len(todo)} added {added}", flush=True)
        time.sleep(sleep_s)
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return added


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mt", action="store_true", help="Dịch MT phần còn thiếu (MyMemory)")
    ap.add_argument("--mt-limit", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=0.08)
    args = ap.parse_args()

    exact = load_exact()
    mapping: dict[str, str] = load_json(OUT_PATH)
    mapping.update(exact)

    for extra_name in ("bulk_stat_text.json", "bulk_game_text.json"):
        extra = load_json(DATA / extra_name)
        for en, vi in extra.items():
            if vi.strip() and vi.strip() != en.strip() and en not in mapping:
                mapping[en] = vi

    gems = skill_gem_names()
    active = active_skill_strings()
    keys = list(dict.fromkeys(gems + active))
    print(f"skill gems {len(gems)}, active skill strings {len(active)}, unique keys {len(keys)}")

    for en in keys:
        if en in exact:
            mapping[en] = exact[en]
            continue
        if en in gems and en not in mapping:
            vi = translate_gem_name(en, {})
            if vi != en:
                mapping[en] = vi

    # Xóa dịch token sai cũ trong bulk_item_names (vd. Hỗn Bolt).
    bad_prefix = load_json(ITEM_NAMES)
    for en in gems:
        if en in exact:
            continue
        old = bad_prefix.get(en)
        if old and old != en and len(old) < len(en) + 8:
            mapping.pop(en, None)

    if args.mt:
        todo = [s for s in keys if mapping.get(s, s).strip() == s.strip()]
        print(f"MT queue {len(todo)} lines")
        added = fill_mt(mapping, todo, limit=args.mt_limit, sleep_s=args.sleep)
        print(f"MT added {added}")

    for en, vi in exact.items():
        mapping[en] = vi

    OUT_PATH.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(mapping)} -> {OUT_PATH}")

    # Đồng bộ tên ngọc vào bulk_item_names.
    items = load_json(ITEM_NAMES)
    for en in gems:
        vi = mapping.get(en) or exact.get(en)
        if vi and vi.strip() and vi.strip() != en.strip():
            items[en] = vi
    for en, vi in exact.items():
        if en in gems or en in items:
            items[en] = vi
    ITEM_NAMES.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    print(f"merged gem names into {ITEM_NAMES} ({len(items)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())