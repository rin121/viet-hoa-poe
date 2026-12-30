# -*- coding: utf-8 -*-
"""Translate English quoted strings in PoE2 stat description CSD files."""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

os.environ.setdefault("ARGOS_CHUNK_TYPE", "MINISBD")

ROOT = pathlib.Path(__file__).resolve().parent.parent
BACKUP = ROOT / "backup-ggpk"
CACHE_PATH = ROOT / "data" / "argos_mt_cache.json"
OUT_PATH = ROOT / "data" / "bulk_stat_text.json"

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_vi_patch import pad  # noqa: E402
from translate_game_text import argos_translate, fit, looks_vietnamese  # noqa: E402,F401

CSD_FILES = [
    "Data_StatDescriptions_stat_descriptions.csd",
    "Data_StatDescriptions_gem_stat_descriptions.csd",
    "Data_StatDescriptions_skill_stat_descriptions.csd",
    "Data_StatDescriptions_active_skill_gem_stat_descriptions.csd",
    "Data_StatDescriptions_passive_skill_stat_descriptions.csd",
    "Data_StatDescriptions_atlas_stat_descriptions.csd",
    "Data_StatDescriptions_map_stat_descriptions.csd",
    "Data_StatDescriptions_chest_stat_descriptions.csd",
    "Data_StatDescriptions_monster_stat_descriptions.csd",
]

MARKUP_SPLIT = re.compile(r"(\{[^}]*\}|<[^>]*>|\[[^\]]*\]|\\n)")
KEEP_ENGLISH = ("Energy Shield",)

STAT_EXACT: dict[str, str] = {
    "{0}% increased": "{0}% tăng     ",
    "{0}% reduced": "{0}% giảm    ",
    "{0}% more": "{0}% hơn ",
    "{0}% less": "{0}% bớt",
}

# Longest-first glossary. Vietnamese must be <= English length; pad() fills the rest.
GLOSSARY: list[tuple[str, str]] = [
    ("increased Physical Damage", "tăng sát thương vật lý"),
    ("reduced Physical Damage", "giảm sát thương vật lý"),
    ("increased Fire Damage", "tăng sát thương lửa"),
    ("increased Cold Damage", "tăng sát thương băng"),
    ("increased Lightning Damage", "tăng sát thương sét"),
    ("increased Chaos Damage", "tăng sát thương hỗn mang"),
    ("increased Spell Damage", "tăng sát thương phép"),
    ("increased Attack Speed", "tăng tốc đánh"),
    ("increased Cast Speed", "tăng tốc niệm"),
    ("increased Movement Speed", "tăng tốc chạy"),
    ("increased Attack Damage", "tăng sát thương đòn"),
    ("Fire Resistance", "Kháng lửa"),
    ("Cold Resistance", "Kháng băng"),
    ("Lightning Resistance", "Kháng sét"),
    ("Chaos Resistance", "Kháng hỗn mang"),
    ("all Elemental Resistances", "mọi kháng nguyên tố"),
    ("maximum Life", "máu tối đa"),
    ("maximum Mana", "mana tối đa"),
    ("Attack Speed", "tốc đánh"),
    ("Cast Speed", "tốc niệm"),
    ("Movement Speed", "tốc chạy"),
    ("Critical Hit Chance", "tỉ lệ chí mạng"),
    ("Critical Damage Bonus", "thưởng ST chí mạng"),
    ("Physical Damage", "sát thương vật lý"),
    ("Fire Damage", "sát thương lửa"),
    ("Cold Damage", "sát thương băng"),
    ("Lightning Damage", "sát thương sét"),
    ("Chaos Damage", "sát thương hỗn"),
    ("Spell Damage", "sát thương phép"),
    ("Attack Damage", "sát thương đòn"),
    ("Rarity of Items found", "độ hiếm đồ rơi"),
    ("Item Rarity", "độ hiếm đồ"),
    ("Strength", "Sức mạnh"),
    ("Dexterity", "Khéo léo"),
    ("Intelligence", "Trí tuệ"),
    ("Armour", "Giáp"),
    ("Evasion Rating", "Né tránh"),
    ("Stun Threshold", "Ngưỡng choáng"),
    ("Life Regeneration", "Hồi máu"),
    ("Mana Regeneration", "Hồi mana"),
    ("increased", "tăng"),
    ("reduced", "giảm"),
    ("Adds", "Thêm"),
    (" to ", " "),
    ("maximum", "tối đa"),
    ("Damage", "ST"),
    ("chance", "cơ hội"),
    ("more", "hơn"),
    ("less", "bớt"),
]
GLOSSARY.sort(key=lambda kv: len(kv[0]), reverse=True)
PLACEHOLDER = re.compile(r"\{[^}]+\}")


def english_quotes(path: pathlib.Path) -> list[str]:
    raw = path.read_bytes()
    text = raw.decode("utf-16le")
    if text.startswith("\ufeff"):
        text = text[1:]
    quotes: list[str] = []
    for part in re.split(r"(?=^description\r?$)", text, flags=re.M):
        pre = part.split('lang "', 1)[0] if 'lang "' in part else part
        quotes += re.findall(r'"([^"\n]{2,})"', pre)
    return quotes


def is_stat_text(s: str) -> bool:
    if s.startswith("Data/") or s.startswith("Metadata/"):
        return False
    if s in {"#", "{0} {1}"}:
        return False
    return bool(re.search(r"[A-Za-z]{3,}", s))


def translate_bracket(token: str, cache: dict[str, str]) -> str:
    inner = token[1:-1]
    if "|" not in inner:
        return token
    tag, display = inner.split("|", 1)
    if display in KEEP_ENGLISH or tag in {"EnergyShield", "Energy Shield"}:
        return token
    vi = fit(display, argos_translate(display, cache))
    return "[" + tag + "|" + vi + "]"


def apply_glossary(text: str) -> str:
    out = text
    for en, vi in GLOSSARY:
        if len(vi) > len(en):
            continue
        if " " in en or en[:1].islower() or en in {"Adds", "Damage"}:
            if en in out:
                out = out.replace(en, vi)
        else:
            out = re.sub(rf"\b{re.escape(en)}\b", vi, out)
    return out


def translate_free(text: str, cache: dict[str, str]) -> str:
    held: list[str] = []

    def hold(m: re.Match[str]) -> str:
        held.append(m.group(0))
        return f"§{len(held) - 1}§"

    protected = PLACEHOLDER.sub(hold, text)
    protected = apply_glossary(protected)
    segs = re.split(r"(Energy Shield|§\d+§)", protected)
    buf: list[str] = []
    for seg in segs:
        if not seg:
            continue
        if (
            seg == "Energy Shield"
            or re.fullmatch(r"§\d+§", seg)
            or not re.search(r"[A-Za-z]{3,}", seg)
            or looks_vietnamese(seg)
        ):
            buf.append(seg)
        else:
            lead = len(seg) - len(seg.lstrip(" "))
            trail = len(seg) - len(seg.rstrip(" "))
            core = seg.strip(" ")
            vi = argos_translate(core, cache) if core else core
            buf.append((" " * lead) + vi + (" " * trail))
    out = "".join(buf)
    for i, ph in enumerate(held):
        out = out.replace(f"§{i}§", ph)
    return out


def translate_stat(en: str, cache: dict[str, str]) -> str:
    if en in STAT_EXACT:
        return fit(en, STAT_EXACT[en])
    parts = MARKUP_SPLIT.split(en)
    out: list[str] = []
    for p in parts:
        if not p:
            continue
        if p == "\\n" or (p.startswith("{") and p.endswith("}")) or (p.startswith("<") and p.endswith(">")):
            out.append(p)
        elif p.startswith("[") and p.endswith("]"):
            out.append(translate_bracket(p, cache))
        else:
            out.append(translate_free(p, cache))
    vi = "".join(out).replace('"', "''").replace("\r", " ").replace("\n", " ")
    return fit(en, vi)


def load_cache() -> dict[str, str]:
    if not CACHE_PATH.exists():
        return {}
    raw = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    cache = load_cache()
    mapping: dict[str, str] = {}
    if OUT_PATH.exists():
        try:
            prev = json.loads(OUT_PATH.read_text(encoding="utf-8"))
            if isinstance(prev, dict):
                mapping.update({k: v for k, v in prev.items() if isinstance(k, str) and isinstance(v, str)})
        except json.JSONDecodeError:
            pass

    lines: list[str] = []
    seen: set[str] = set()
    for name in CSD_FILES:
        src = BACKUP / name
        if not src.exists():
            print("missing", src)
            continue
        n = 0
        for s in english_quotes(src):
            if s in seen or not is_stat_text(s):
                continue
            seen.add(s)
            lines.append(s)
            n += 1
        print(f"{name}: {n} stat lines")

    todo = [s for s in lines if s not in mapping or mapping[s].strip() == s.strip()]
    if args.limit:
        todo = todo[: args.limit]
    print(f"unique {len(lines)}, translating {len(todo)}")

    added = 0
    for i, en in enumerate(todo):
        vi = translate_stat(en, cache)
        if vi.strip() and vi.strip() != en.strip():
            mapping[en] = vi
            added += 1
        if i and i % 50 == 0:
            CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
            OUT_PATH.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
            print(f"  progress {i}/{len(todo)} added {added} viet={looks_vietnamese(vi)}", flush=True)

    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    OUT_PATH.write_text(json.dumps(mapping, ensure_ascii=False, indent=0), encoding="utf-8")
    viet = sum(1 for v in mapping.values() if looks_vietnamese(v))
    print(f"wrote {len(mapping)} entries ({viet} with Vietnamese letters) -> {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
