# -*- coding: utf-8 -*-
"""Generate same-length EN→VI maps for items + ClientStrings/FlavourText narrative."""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
BACKUP = ROOT / "backup-ggpk"
KNOWN = ROOT / "data" / "ggpk-known"
OUT_ITEMS = ROOT / "data" / "bulk_item_names.json"
OUT_CLIENT = ROOT / "data" / "bulk_client_narrative.json"
OUT_NPC = ROOT / "data" / "bulk_npc_textaudio.json"
NPC_STORY_PATH = ROOT / "data" / "npc_story_exact.json"
NPC_MT_CACHE_PATH = ROOT / "data" / "npc_mt_cache.json"

MARKUP_SPLIT = re.compile(r"(\{[^}]*\}|<[^>]*>)")
# PoE dialogue braces: inner length must match when swapped ({not} = 5 chars)
BRACE_INNER_VI: dict[str, str] = {
    "not": "ko ",
    "can": "có ",
    "son": "con",
    "you": "bạn",
    "You": "Bạn",
}

UI_EXACT: dict[str, str] = {
    "Recovers {0} Life over {1} Second": "Hồi {0} Máu trong {1} giây ",
    "Recovers {0} Life over {1} Seconds": "Hồi {0} Máu trong {1} giây",
    "Recovers {0} Life every {1} Second": "Hồi {0} Máu mỗi {1} giây ",
    "Recovers {0} Life every {1} Seconds": "Hồi {0} Máu mỗi {1} giây",
    "Recovers {0} Mana over {1} Second": "Hồi {0} Mana trong {1} giây ",
    "Recovers {0} Mana over {1} Seconds": "Hồi {0} Mana trong {1} giây",
    "Recovers {0} Mana every {1} Second": "Hồi {0} Mana mỗi {1} giây ",
    "Recovers {0} Mana every {1} Seconds": "Hồi {0} Mana mỗi {1} giây",
    "Right click to drink. Can only hold charges while in belt. Refill at [Wells|Wells] or by killing monsters.": "Bấm phải uống. Chỉ nạp khi đeo lưng. Nạp tại [Wells|Giếng] hoặc giết quái.",
    "Consumes {0} of {1} Charges on Use": "Dùng {0}/{1} lần nạp khi uống    ",
    "Currently has {0} Charges": "Hiện có {0} lần nạp          ",
    "Continue": "Tiếp tục",
}

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_vi_patch import collect_utf16_strings, pad, apply_phrases  # noqa: E402

SKIP_NAME_WORDS = frozenset(
    {
        "of",
        "the",
        "a",
        "an",
        "in",
        "on",
        "to",
        "for",
        "and",
        "with",
        "The",
        "A",
        "An",
    }
)
ROMAN = frozenset({"I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"})

ITEM_TOKENS: dict[str, str] = {
    "Lesser": "Nhỏ",
    "Greater": "Lớn",
    "Perfect": "Hảo",
    "Grand": "Đại",
    "Greater": "Lớn",
    "Minor": "Nhỏ",
    "Major": "Lớn",
    "Ancient": "Xưa",
    "Golden": "Vàng",
    "Silver": "Bạc",
    "Iron": "Sắt",
    "Steel": "Thép",
    "Storm": "Bão",
    "Fire": "Lửa",
    "Cold": "Băng",
    "Lightning": "Sét",
    "Chaos": "Hỗn",
    "Physical": "VL",
    "Life": "Máu",
    "Mana": "MN",
    "Spirit": "LH",
    "Soul": "Hồn",
    "Rune": "Khắc",
    "Runes": "Khắc",
    "Runeforged": "Rèn khắc",
    "Runemastered": "Thần khắc",
    "Wrapped": "Bọc",
    "Shortsword": "Kiếm ngắn",
    "Longsword": "Kiếm dài",
    "Quarterstaff": "Gậy dài",
    "Crossbow": "Nỏ",
    "Sword": "Kiếm",
    "Blade": "Lưỡi",
    "Axe": "Rìu",
    "Mace": "Chùy",
    "Flail": "Chùy",
    "Spear": "Giáo",
    "Bow": "Cung",
    "Staff": "Gậy",
    "Wand": "Đũa",
    "Dagger": "Dao",
    "Claw": "Vuốt",
    "Sceptre": "Trượng",
    "Shield": "Khiên",
    "Buckler": "Khiên",
    "Targe": "Khiên",
    "Helm": "Mũ",
    "Helmet": "Mũ",
    "Greathelm": "Mũ lớn",
    "Crown": "Vương",
    "Mask": "Mặt",
    "Cap": "Mũ",
    "Hood": "Áo",
    "Gloves": "Găng",
    "Gauntlets": "Găng",
    "Mitts": "Găng",
    "Bracers": "Găng",
    "Cuffs": "Găng",
    "Boots": "Giày",
    "Greaves": "Giày",
    "Sabatons": "Giày",
    "Sandals": "Dép",
    "Shoes": "Giày",
    "Ring": "Nhẫn",
    "Amulet": "Dây",
    "Talisman": "Bùa",
    "Belt": "Lưng",
    "Armour": "Giáp",
    "Mail": "Giáp",
    "Plate": "Giáp",
    "Cuirass": "Ngực",
    "Coat": "Áo",
    "Vest": "Áo",
    "Robe": "Áo",
    "Jacket": "Áo",
    "Mantle": "Choàng",
    "Raiment": "Y",
    "Wraps": "Quấn",
    "Leggings": "Quần",
    "Essence": "Tinh",
    "Orb": "Quả cầu",
    "Core": "Lõi",
    "Key": "Chìa",
    "Scarab": "Bọ",
    "Idol": "Tượng",
    "Omen": "Điềm",
    "Contract": "Hợp",
    "Fragment": "Mảnh",
    "Incubator": "Ấp",
    "Catalyst": "Xúc",
    "Trap": "Bẫy",
    "Gem": "Ngọc",
    "Uncut": "Thô",
    "Level": "Cấp",
    "Legacy": "Di",
    "Knowledge": "Tri",
    "Focus": "Tụ",
    "Tower": "Tháp",
    "Crest": "Huy",
    "Reliquary": "Hài",
    "Watchstone": "Đá",
    "Stone": "Đá",
    "Liquid": "Dịch",
    "Random": "Ngẫu",
    "Vaal": "Vaal",
    "Book": "Sách",
    "Corrupted": "Bại",
    "Damaged": "Hỏng",
    "Crystal": "Tinh",
    "Prismatic": "Cầu",
    "Divine": "Thần",
    "Exalted": "Thăng",
    "Chaos": "Hỗn",
    "Regal": "Vương",
    "Alchemy": "Luyện",
    "Chance": "May",
    "Mirror": "Gương",
    "Adept": "Tinh",
    "Rusted": "Rỉ",
    "Charred": "Cháy",
    "Molten": "Nóng",
    "Runic": "Phù",
    "Sacred": "Thánh",
    "Grim": "U",
    "Grim ": "U",
}

DIALOGUE_PHRASES: list[tuple[str, str]] = [
    ("Quest", "Nhiệm"),
    ("quest", "nhiệm"),
    ("Complete", "Hoàn "),
    ("complete", "hoàn "),
    ("Return to", "Quay về"),
    ("Talk to", "Nói với"),
    ("Find the", "Tìm"),
    ("Kill ", "Giết "),
    ("Slay ", "Hạ "),
    ("Defeat ", "Hạ "),
    ("Collect ", "Lấy "),
    ("Take ", "Lấy "),
    ("Bring ", "Mang "),
    ("Deliver ", "Giao "),
    ("Speak to", "Nói với"),
    (" your ", " bạn "),
    (" Your ", " Bạn "),
    (" you ", " bạn "),
    (" You ", " Bạn "),
    ("Exile", "Lãnh"),
    ("exile", "lãnh"),
    ("Rogue Exiles", "Lãnh địa"),
    ("Encampment", "Trại  "),
    ("Wraeclast", "Wraeclast"),
    ("Rune ", "Đá khắc "),
    (" Rune", " Khắc"),
    ("Runes", "Đá khắc"),
    ("weapon", "vũ khí"),
    ("Weapon", "Vũ khí"),
    ("armour", "giáp"),
    ("Armour", "Giáp"),
    ("monster", "quái"),
    ("Monster", "Quái"),
    ("enemy", "địch"),
    ("Enemy", "Địch"),
    ("damage", "sát thương"),
    ("Damage", "Sát thương"),
    ("reward", "thưởng"),
    ("Reward", "Thưởng"),
    ("character", "nhân vật"),
    ("Character", "Nhân vật"),
    ("inventory", "túi đồ"),
    ("Inventory", "Túi đồ"),
    ("skill", "kỹ năng"),
    ("Skill", "Kỹ năng"),
    ("skills", "kỹ năng"),
    ("Skills", "Kỹ năng"),
    ("Map", "Bản đồ"),
    ("map", "bản đồ"),
    ("Atlas", "Atlas "),
    ("Cannot", "Không"),
    ("cannot", "không"),
    ("Must ", "Phải "),
    ("must ", "phải "),
    ("Warning", "Cảnh báo"),
    ("Choose", "Chọn"),
    ("Select", "Chọn"),
    ("Accept", "Nhận"),
    ("Cancel", "Hủy"),
    ("Requires ", "Cần "),
    ("Level ", "Cấp "),
    (" level ", " cấp "),
    ("never ", "không "),
    ("Never ", "Không "),
    ("officially ", "chính thức "),
    ("certainly ", "chắc chắn "),
    ("humble ", "khiêm tốn "),
    ("provider ", "người bán "),
    ("objects ", "đồ vật "),
    ("useful ", "hữu ích "),
    ("forest", "rừng "),
    ("Forest", "Rừng "),
    ("woman", "phụ nữ"),
    ("Woman", "Phụ nữ"),
    ("monster", "quái vật"),
    ("Monsters", "Quái vật"),
    ("monsters", "quái vật"),
    ("drink", "uống "),
    ("Drink", "Uống "),
    ("charges", "nạp  "),
    ("Charges", "Nạp  "),
    ("belt", "lưng "),
    ("Belt", "Lưng "),
    ("while ", "khi  "),
    ("While ", "Khi  "),
    ("Refill ", "Nạp lại"),
    ("killing ", "giết  "),
    ("Killing ", "Giết  "),
    ("Welcome", "Chào mừ"),
    ("welcome", "chào mừ"),
    ("hero", "anh hù"),
    ("Hero", "Anh hù"),
    ("quest", "nhiệm v"),
    ("Quest", "Nhiệm v"),
]

SKIP_CLIENT = (
    "http://",
    "https://",
    "customer support",
    "bug report",
    "Path of Exile's customer",
    "Terms of Use",
    "Privacy Notice",
    "Steam Path of Exile",
    "cheating software",
    "<valuedefault>",
    "Metadata/",
)


def translate_item_display(en: str) -> str | None:
    if "/" in en or "Metadata" in en or "\n" in en or len(en) < 3 or len(en) > 72:
        return None
    if not re.match(r"^[A-Za-z0-9]", en):
        return None
    words = en.split()
    vi_words: list[str] = []
    changed = False
    for w in words:
        if w in SKIP_NAME_WORDS:
            continue
        if w in ROMAN:
            vi_words.append(w)
            continue
        bare = w
        suffix = ""
        if w.endswith("'s"):
            bare = w[:-2]
            suffix = "'s"
        if bare in ITEM_TOKENS:
            vi_words.append(ITEM_TOKENS[bare] + suffix)
            changed = True
        else:
            vi_words.append(w)
    if not changed:
        return None
    vi = " ".join(vi_words)
    return vi


def is_narrative(s: str) -> bool:
    if len(s) < 18 or len(s) > 1400:
        return False
    if any(x in s for x in SKIP_CLIENT):
        return False
    if s.startswith("<") or s.startswith("{") or "|" in s[:12]:
        return False
    if "Metadata" in s:
        return False
    if sum(c.isalpha() for c in s) < len(s) * 0.45:
        return False
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]+", s):
        return False
    return " " in s


def _apply_dialogue_phrases(text: str) -> str:
    t = apply_phrases(text)
    for e, v in DIALOGUE_PHRASES:
        if len(e) != len(v):
            continue
        if e in t:
            t = t.replace(e, v)
    return t


def translate_narrative(en: str) -> str | None:
    if en in UI_EXACT:
        return pad(en, UI_EXACT[en])
    t = _apply_dialogue_phrases(en)
    if t == en:
        return None
    return pad(en, t)


def is_npc_line(s: str) -> bool:
    """English NPC / VO line in NPCTextAudio (exclude paths, ids, garbage UTF-16)."""
    if len(s) < 20 or len(s) > 1200:
        return False
    if "Audio/" in s or ".ogg" in s.lower():
        return False
    if "Metadata/" in s:
        return False
    if " " not in s:
        return False
    if not re.search(r"[a-zA-Z]{4}", s):
        return False
    ascii_ratio = sum(1 for c in s if ord(c) < 128) / len(s)
    if ascii_ratio < 0.9:
        return False
    return True


def localize_dialogue_braces(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        inner = m.group(1)
        vi = BRACE_INNER_VI.get(inner)
        if vi and len(vi) == len(inner):
            return "{" + vi + "}"
        return m.group(0)

    return re.sub(r"\{([^}]+)\}", repl, text)


def translate_segment_mt(text: str, translator, cache: dict[str, str]) -> str:
    text = text.strip()
    if not text or not re.search(r"[a-zA-Z]", text):
        return text
    if text in cache:
        return cache[text]
    if len(text) > 480:
        text = text[:480]
    try:
        vi = translator.translate(text)
    except Exception:
        vi = text
    cache[text] = vi
    return vi


def translate_npc_line_mt(en: str, translator, cache: dict[str, str]) -> str:
    parts = MARKUP_SPLIT.split(en)
    out: list[str] = []
    for p in parts:
        if not p:
            continue
        if p.startswith("{") and p.endswith("}"):
            out.append(localize_dialogue_braces(p))
        elif p.startswith("<") and p.endswith(">"):
            out.append(p)
        else:
            out.append(translate_segment_mt(p, translator, cache))
    vi = "".join(out)
    vi = localize_dialogue_braces(vi)
    return pad(en, vi)


def _load_mt_cache() -> tuple[dict[str, str], dict[str, str]]:
    if not NPC_MT_CACHE_PATH.exists():
        return {}, {}
    raw = json.loads(NPC_MT_CACHE_PATH.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "lines" in raw:
        lines = {k: v for k, v in raw.get("lines", {}).items() if isinstance(k, str) and isinstance(v, str)}
        segments = {k: v for k, v in raw.get("segments", {}).items() if isinstance(k, str) and isinstance(v, str)}
        return lines, segments
    # legacy: flat segment cache
    return {}, {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def _save_mt_cache(lines: dict[str, str], segments: dict[str, str]) -> None:
    NPC_MT_CACHE_PATH.write_text(
        json.dumps({"lines": lines, "segments": segments}, ensure_ascii=False),
        encoding="utf-8",
    )


def fill_npc_mt(
    npc: dict[str, str],
    lines: list[str],
    *,
    limit: int = 0,
    sleep_s: float = 0.12,
) -> int:
    from deep_translator import MyMemoryTranslator

    line_cache, seg_cache = _load_mt_cache()
    for en, vi in line_cache.items():
        if en not in npc:
            npc[en] = pad(en, vi)
    translator = MyMemoryTranslator(source="english", target="vietnamese")
    todo = [s for s in lines if s not in npc]
    if limit > 0:
        todo = todo[:limit]
    added = 0
    for i, en in enumerate(todo):
        if en in line_cache:
            npc[en] = pad(en, line_cache[en])
            continue
        if i and i % 25 == 0:
            _save_mt_cache(line_cache, seg_cache)
            print(f"  mt progress {i}/{len(todo)}", flush=True)
        try:
            vi = translate_npc_line_mt(en, translator, seg_cache)
            alt = _apply_dialogue_phrases(vi)
            if alt != vi:
                vi = pad(en, alt)
            line_cache[en] = vi
            if vi != en:
                npc[en] = vi
                added += 1
            elif en not in npc:
                # MT returned same length English — keep for retry; do not cache as final
                del line_cache[en]
        except Exception as ex:
            print(f"  mt skip ({ex!r}): {en[:60]!r}", flush=True)
        time.sleep(sleep_s)
    _save_mt_cache(line_cache, seg_cache)
    return added


def load_story_exact() -> dict[str, str]:
    if not NPC_STORY_PATH.exists():
        return {}
    raw = json.loads(NPC_STORY_PATH.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for en, vi in raw.items():
        out[en] = pad(en, vi)
    return out


def collect_item_names(blob: bytes) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for s in collect_utf16_strings(blob):
        if s in seen:
            continue
        if translate_item_display(s) is not None or (
            3 <= len(s) <= 70
            and re.match(r"^[A-Za-z]", s)
            and "/" not in s
            and "Metadata" not in s
            and "<" not in s
        ):
            seen.add(s)
            out.append(s)
    return out


def load_prev_map(path: pathlib.Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--mt",
        action="store_true",
        help="Dịch MT (MyMemory) các dòng NPCTextAudio chưa có trong map; dùng npc_mt_cache.json",
    )
    ap.add_argument("--mt-limit", type=int, default=0, help="Giới hạn dòng MT (0 = hết)")
    ap.add_argument(
        "--no-merge",
        action="store_true",
        help="Ghi đè bulk_item_names / bulk_client (mặc định: giữ dòng đã dịch trước)",
    )
    args = ap.parse_args()

    bit_path = BACKUP / "Data_Balance_BaseItemTypes.datc64"
    if not bit_path.exists():
        bit_path = KNOWN / "Data_Balance_BaseItemTypes.datc64"
    cli_path = BACKUP / "Data_Balance_ClientStrings.datc64"
    if not cli_path.exists():
        cli_path = KNOWN / "Data_Balance_ClientStrings.datc64"
    flav_path = KNOWN / "Data_Balance_FlavourText.datc64"

    prev_items = {} if args.no_merge else load_prev_map(OUT_ITEMS)
    prev_client = {} if args.no_merge else load_prev_map(OUT_CLIENT)

    items: dict[str, str] = dict(prev_items)
    skill_exact: set[str] = set()
    skill_exact_path = ROOT / "data" / "skill_gems_exact.json"
    if skill_exact_path.exists():
        try:
            skill_exact = set(json.loads(skill_exact_path.read_text(encoding="utf-8")).keys())
        except json.JSONDecodeError:
            pass
    for en in collect_item_names(bit_path.read_bytes()):
        if en in skill_exact and en in prev_items:
            continue
        vi = translate_item_display(en)
        if vi and vi != en and en not in skill_exact:
            items[en] = vi

    client: dict[str, str] = dict(prev_client)
    for en, vi in UI_EXACT.items():
        client[en] = pad(en, vi)
    for src in (cli_path, flav_path):
        if not src.exists():
            continue
        for s in collect_utf16_strings(src.read_bytes()):
            if not is_narrative(s) and s not in UI_EXACT:
                continue
            vi = translate_narrative(s)
            if vi and vi != s:
                client[s] = vi

    npc: dict[str, str] = {}
    if OUT_NPC.exists():
        try:
            prev = json.loads(OUT_NPC.read_text(encoding="utf-8"))
            if isinstance(prev, dict):
                npc.update({k: pad(k, v) for k, v in prev.items() if isinstance(k, str) and isinstance(v, str)})
        except json.JSONDecodeError:
            pass
    npc.update(load_story_exact())
    npc_path = BACKUP / "Data_Balance_NPCTextAudio.datc64"
    if not npc_path.exists():
        npc_path = KNOWN / "Data_Balance_NPCTextAudio.datc64"
    dialogue_lines: list[str] = []
    if npc_path.exists():
        seen_npc: set[str] = set()
        for s in collect_utf16_strings(npc_path.read_bytes()):
            if not is_npc_line(s) or s in seen_npc:
                continue
            seen_npc.add(s)
            dialogue_lines.append(s)
        for s in dialogue_lines:
            if s in npc:
                continue
            vi = translate_narrative(s)
            if vi and vi != s:
                npc[s] = vi
        miss = [s for s in dialogue_lines if s not in npc]
        print(f"NPC dialogue lines: {len(dialogue_lines)}, phrase-mapped: {len(npc)}, still English: {len(miss)}")
        if args.mt and miss:
            print(f"MT translating {len(miss) if not args.mt_limit else min(len(miss), args.mt_limit)} lines...")
            n_mt = fill_npc_mt(npc, dialogue_lines, limit=args.mt_limit)
            print(f"MT added {n_mt} lines -> total npc map {len(npc)}")

    try:
        from fix_currency_quality import ORB_NAMES, orb_name

        for en in list(items):
            vi = ORB_NAMES.get(en) or orb_name(en)
            if vi:
                items[en] = vi
        for en, vi in ORB_NAMES.items():
            items[en] = vi
    except Exception as exc:
        print("orb name overlay skipped:", exc)
    OUT_ITEMS.write_text(json.dumps(items, ensure_ascii=False, indent=0), encoding="utf-8")
    OUT_CLIENT.write_text(json.dumps(client, ensure_ascii=False, indent=0), encoding="utf-8")
    OUT_NPC.write_text(json.dumps(npc, ensure_ascii=False, indent=0), encoding="utf-8")
    if not args.no_merge:
        print(f"merge item names: kept {len(prev_items)} + new -> {len(items)}")
        print(f"merge client: kept {len(prev_client)} + new -> {len(client)}")
    print(f"wrote {len(items)} item names -> {OUT_ITEMS}")
    print(f"wrote {len(client)} client/flavour strings -> {OUT_CLIENT}")
    print(f"wrote {len(npc)} NPC textaudio lines -> {OUT_NPC}")
    return 0


if __name__ == "__main__":
    sys.exit(main())