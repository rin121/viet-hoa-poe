# -*- coding: utf-8 -*-
"""Build same-size Vietnamese blobs for in-place GGPK patch."""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "ggpk-known"
DST = ROOT / "data" / "ggpk-vi"
BACKUP = ROOT / "backup-ggpk"
INSPECT_EXACT_PATH = pathlib.Path(__file__).resolve().parent / "inspect_tooltip_exact.json"
BULK_ITEMS_PATH = ROOT / "data" / "bulk_item_names.json"
BULK_CLIENT_PATH = ROOT / "data" / "bulk_client_narrative.json"
BULK_NPC_PATH = ROOT / "data" / "bulk_npc_textaudio.json"
BULK_GAME_PATH = ROOT / "data" / "bulk_game_text.json"
BULK_STAT_PATH = ROOT / "data" / "bulk_stat_text.json"

# Tooltip lồng (Alt / valuedefault) làm sau; item + thoại/nhiệm vụ ưu tiên.
INCLUDE_INSPECT_TOOLTIPS = False
TRANSLATE_ITEM_NAMES = True

# Thuật ngữ game giữ tiếng Anh (in-place cắt chữ nếu dịch).
KEEP_ENGLISH_TERMS: frozenset[str] = frozenset(
    {
        "Energy Shield",
        "EnergyShield",
        "[EnergyShield|Energy Shield]",
    }
)

EXACT: dict[str, str] = {
    "Rune": "Khắc",
    "Augment": "Đá khắc",
    "SoulCore": "Lõi hồn",
    "Soul Core": "Lõi hồn",
    # labels
    "Stack Size": "Số chồng",
    "Item Level {0}": "Cấp độ {0}    ",
    "Item Level: {0}": "Cấp độ: {0}   ",
    "Item Level": "Cấp độ",
    "Unidentified": "Chưa rõ",
    "Attacks per Second": "Đòn đánh / giây",
    "[Physical] Damage": "Sát thương vật lý",
    "[ElementalDamage|Elemental] Damage": "[ElementalDamage|ST hệ]  ",
    "[Chaos] Damage": "Sát thương hỗn",
    "[Critical|Critical Hit] Chance": "Tỉ lệ chí mạng                ",
    "[Armour]": "[Giáp]",
    "[Evasion|Evasion Rating]": "[Evasion|Né tránh]",
    "[Reload] Time": "[Reload] Nạp",
    "[Block] chance": "[Block] chặn",
    "Wand or Staff": "Đũa hoặc gậy",
    "Martial Weapon": "Vũ khí cận chi",
    "Armour": "Giáp  ",
    "[MartialWeapon|Martial Weapon]": "[MartialWeapon|VK cận chiến  ]",
    "Any [MartialWeapon|Martial Weapon]": "Mọi [MartialWeapon|VK cận chiến]",
    "Amount in inventory: <valuedefault>{{{0}}}": "Số lượng túi: <valuedefault>{{{0}}}       ",
    "Place into an empty [Augment] Socket in a Weapon or Armour to apply its effect to that item. Once socketed it cannot be retrieved but can be replaced by other [Augment] items.":
        "Gắn vào ô [Đá khắc] trống trên Vũ khí hoặc Giáp để áp hiệu ứng. Gắn xong không tháo, chỉ thay bằng [Đá khắc] khác. ",
    "One Hand Sword": "Kiếm một tay  ",
    "One Hand Swords": "Kiếm một tay  ",
    "One Handed Sword": "Kiếm một tay",
    "Two Handed Sword": "Kiếm hai tay",
    "One Handed Mace": "Chùy một tay",
    "Two Handed Mace": "Chùy hai tay",
    "One Handed Axe": "Rìu một tay",
    "Two Handed Axe": "Rìu hai tay",
    "Thrusting One Handed Sword": "Kiếm đâm một tay",
    "Fishing Rod": "Cần câu",
    "Rune Dagger": "Dao khắc",
    "NotWeapon": "Không VK",
    "Crossbow": "Nỏ",
    "Spear": "Giáo ",
    "Flail": "Chùy ",
    "Talisman": "Bùa",
    "Wand": "Đũa",
    "Bow": "Nỏ ",
    "Dagger": "Dao  ",
    "Staff": "Gậy ",
    "Claw": "Vuốt",
    "Sceptre": "Trượng",
    "Shield": "Khiên",
}


def load_json_exact(path: pathlib.Path, label: str) -> dict[str, str]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for en, vi in raw.items():
        if not isinstance(en, str) or not isinstance(vi, str):
            continue
        out[en] = pad(en, vi)
        if len(out[en]) != len(en):
            print(f"  WARN {label} length {len(en)} vs {len(out[en])}: {en[:48]!r}")
    return out


def load_inspect_exact() -> dict[str, str]:
    if not INCLUDE_INSPECT_TOOLTIPS or not INSPECT_EXACT_PATH.exists():
        return {}
    raw = json.loads(INSPECT_EXACT_PATH.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for en, vi in raw.items():
        if not isinstance(en, str) or not isinstance(vi, str):
            continue
        out[en] = pad(en, vi)
        if len(out[en]) != len(en):
            print(f"  WARN inspect pad length {len(en)} -> {len(out[en])}: {en[:50]!r}")
    return out


PHRASES: list[tuple[str, str]] = [
    ("% increased Physical Damage", "% tăng sát thương vật lý   "),
    ("% reduced Physical Damage", "% giảm sát thương vật lý   "),
    ("% increased Spell Damage", "% tăng sát thương phép  "),
    ("% reduced Spell Damage", "% giảm sát thương phép  "),
    ("% increased Armour", "% tăng Giáp"),
    ("% increased Evasion", "% tăng né tránh"),
    ("Critical Hit Chance", "Tỉ lệ chí mạng"),
    ("Physical Damage", "Sát thương vật "),
    ("Spell Damage", "Sát thương phép"),
    ("Martial Weapon", "VK cận chiến"),
    ("Wand or Staff", "Đũa hoặc gậy"),
    ("Item Level", "Cấp VP"),
    ("Stack Size", "Số chồng"),
    ("Unidentified", "Chưa giám đị"),
    ("increased", "tăng"),
    ("reduced", "giảm"),
    ("additional", "thêm"),
    ("Maximum Life", "Sinh lực tối đa"),
    ("Maximum Mana", "Năng lượng tối đa"),
    ("to Accuracy Rating", "Độ chính xác"),
    ("Adds ", "Thêm "),
]


def pad(en: str, vi: str) -> str:
    # Giữ đủ nghĩa; không cắt chuỗi Việt theo độ dài tiếng Anh.
    return vi


def apply_phrases(s: str) -> str:
    out = s
    for en, vi in PHRASES:
        if en in KEEP_ENGLISH_TERMS:
            continue
        if en in out:
            out = out.replace(en, pad(en, vi))
    return out


NAME_WORDS = {
    "Lesser": "Nhỏ",
    "Greater": "Lớn",
    "Perfect": "Hảo",
    "Grand": "Đại",
    "Iron": "Sắt",
    "Steel": "Thép",
    "Storm": "Bão",
    "Fire": "Lửa",
    "Cold": "Băng",
    "Lightning": "Sét",
    "Chaos": "Hỗn",
    "Life": "Máu",
    "Mana": "MN",
    "Soul": "Hồn",
    "Spirit": "LH",
    "Rune": "Khắc",
    "Runeforged": "Rèn khắc",
    "Runemastered": "Thần khắc",
    "Wrapped": "Bọc",
    "Shortsword": "Kiếm ngắn",
    "Longsword": "Kiếm dài",
    "Quarterstaff": "Gậy dài",
    "Crossbow": "Nỏ",
    "Sword": "Kiếm",
    "Blade": "Lưỡi",
    "Spear": "Giáo",
    "Axe": "Rìu",
    "Mace": "Chùy",
    "Flail": "Chùy",
    "Bow": "Cung",
    "Staff": "Gậy",
    "Wand": "Đũa",
    "Dagger": "Dao",
    "Claw": "Vuốt",
    "Sceptre": "Trượng",
    "Shield": "Khiên",
    "Buckler": "Khiên",
    "Helmet": "Mũ",
    "Greathelm": "Mũ lớn",
    "Gloves": "Găng",
    "Gauntlets": "Găng",
    "Boots": "Giày",
    "Ring": "Nhẫn",
    "Amulet": "Dây",
    "Talisman": "Bùa",
    "Belt": "Lưng",
    "Armour": "Giáp",
    "Essence": "Tinh",
    "Orb": "Cầu",
    "Core": "Lõi",
    "Catalyst": "Xúc",
    "Fragment": "Mảnh",
    "Gem": "Ngọc",
    "Scarab": "Bọ",
    "Idol": "Tượng",
    "Ancient": "Xưa",
    "Golden": "Vàng",
    "Rusted": "Rỉ",
    "Charred": "Cháy",
    "Molten": "Nóng",
    "Runic": "Phù",
    "Kalguuran": "Kalgur",
    "Vaal": "Vaal",
}


def translate_item_name(s: str) -> str | None:
    if not TRANSLATE_ITEM_NAMES:
        return None
    if "/" in s or "Metadata" in s or "\n" in s:
        return None
    if len(s) < 3 or len(s) > 72:
        return None
    skip = frozenset({"of", "the", "a", "an", "in", "on", "to", "for", "and", "with", "The"})
    roman = frozenset({"I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"})
    words = s.split(" ")
    vi_words: list[str] = []
    changed = False
    for w in words:
        if w in skip:
            continue
        if w in roman:
            vi_words.append(w)
            continue
        bare = w[:-2] if w.endswith("'s") else w
        suffix = "'s" if w.endswith("'s") else ""
        mapped = NAME_WORDS.get(bare)
        if mapped:
            vi_words.append(mapped + suffix)
            changed = True
        else:
            vi_words.append(w)
    if not changed:
        return None
    vi = " ".join(vi_words)
    if len(vi) > len(s):
        cut = vi[: len(s)]
        if " " in cut:
            cut = cut.rsplit(" ", 1)[0]
        vi = cut
    return pad(s, vi)


def translate_display(s: str) -> str | None:
    if s in KEEP_ENGLISH_TERMS:
        return None
    if s in EXACT:
        return pad(s, EXACT[s])
    name = translate_item_name(s)
    if name:
        return name
    # skip keys / ids
    if "Metadata/" in s or s.startswith("Item") and " " not in s and "[" not in s:
        return None
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]+", s) and s[:1].isupper() and s[1:].islower() is False:
        # CamelCase identifier
        if s[0].isupper() and any(c.islower() for c in s) and any(c.isupper() for c in s[1:]):
            return None
    t = apply_phrases(s)
    if t == s:
        return None
    return pad(s, t)


def utf16_replace_exact(data: bytearray, mapping: dict[str, str]) -> int:
    """Replace whole UTF-16LE C strings in one pass (same length)."""
    encoded: dict[str, bytes] = {}
    for en, vi in mapping.items():
        if not en or en == vi:
            continue
        vi2 = pad(en, vi)
        if len(vi2) != len(en):
            continue
        encoded[en] = vi2.encode("utf-16le")
    n = 0
    length = len(data)
    for align in (0, 1):
        pos = align
        while pos + 2 <= length:
            end = pos
            chars: list[str] = []
            while end + 2 <= length:
                code = data[end] | (data[end + 1] << 8)
                if code == 0:
                    break
                chars.append(chr(code))
                end += 2
            if chars:
                s = "".join(chars)
                repl = encoded.get(s)
                if repl is not None and len(repl) == (end - pos):
                    data[pos:end] = repl
                    n += 1
            pos = end + 2 if end + 2 <= length else length
    return n


def collect_utf16_strings(blob: bytes) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for off in (0, 1):
        text = blob[off:].decode("utf-16le", "ignore")
        for s in text.split("\x00"):
            if 2 <= len(s) <= 400 and s not in seen:
                seen.add(s)
                out.append(s)
    return out


def patch_dat(
    src: pathlib.Path,
    extra: dict[str, str] | None = None,
    *,
    item_names_english: bool = False,
) -> bytearray:
    data = bytearray(src.read_bytes())
    if item_names_english:
        print(f"  {src.name}: skip (item names stay English), size {len(data)}")
        return data
    mapping = dict(EXACT)
    mapping.update(load_json_exact(BULK_ITEMS_PATH, "bulk_item"))
    mapping.update(load_json_exact(BULK_CLIENT_PATH, "bulk_client"))
    mapping.update(load_json_exact(BULK_NPC_PATH, "bulk_npc"))
    mapping.update(load_json_exact(BULK_GAME_PATH, "bulk_game"))
    mapping.update(load_inspect_exact())
    if extra:
        mapping.update(extra)
    # auto from strings
    for s in collect_utf16_strings(bytes(data)):
        if s in mapping:
            continue
        tr = translate_display(s)
        if tr and tr != s:
            mapping[s] = tr
    n = utf16_replace_exact(data, mapping)
    print(f"  {src.name}: {n} replacements, size {len(data)}")
    return data


def patch_dat_text(src: pathlib.Path) -> bytearray:
    """Replace whole UTF-16 strings from the offline game-text map only."""
    data = bytearray(src.read_bytes())
    mapping = load_json_exact(BULK_GAME_PATH, "bulk_game")
    mapping.update(load_json_exact(BULK_NPC_PATH, "bulk_npc"))
    mapping.update(load_json_exact(BULK_CLIENT_PATH, "bulk_client"))
    n = utf16_replace_exact(data, mapping)
    print(f"  {src.name}: {n} replacements, size {len(data)}")
    return data


def patch_csd(src: pathlib.Path) -> bytearray:
    raw = src.read_bytes()
    bom = raw[:2] == b"\xff\xfe"
    text = raw.decode("utf-16le")
    if text.startswith("\ufeff"):
        body = text[1:]
        feff = True
    else:
        body = text
        feff = False

    stat_map = load_json_exact(BULK_STAT_PATH, "bulk_stat")

    def repl_quote(m: re.Match[str]) -> str:
        q = m.group(1)
        if q in stat_map:
            vi = pad(q, stat_map[q]).replace('"', "''").replace("\r", " ").replace("\n", " ")
            return '"' + pad(q, vi) + '"'
        tr = translate_display(q)
        if not tr:
            t = apply_phrases(q)
            if t != q:
                tr = pad(q, t)
            else:
                return m.group(0)
        return '"' + tr + '"'

    chunks: list[str] = []
    n = 0
    for part in re.split(r"(?=^description\r?$)", body, flags=re.M):
        if 'lang "' in part:
            pre, rest = part.split('lang "', 1)
            new_pre, k = re.subn(r'"([^"\n]{2,})"', repl_quote, pre)
            n += k
            chunks.append(new_pre + 'lang "' + rest)
        else:
            new_part, k = re.subn(r'"([^"\n]{2,})"', repl_quote, part)
            n += k
            chunks.append(new_part)
    new_body = "".join(chunks)
    print(f"  csd quote replacements in English sections: {n}")
    out_text = ("\ufeff" + new_body) if feff else new_body
    out = bytearray(out_text.encode("utf-16le"))
    if bom and not out.startswith(b"\xff\xfe"):
        # encode utf-16le of BOM char already includes ff fe if feff in text
        pass
    if len(out) != len(raw):
        # keep size: this should not happen if pad() preserves char length
        print(f"  WARN size {src.name} {len(out)} vs {len(raw)}")
        if len(out) < len(raw):
            out.extend(b"\x00" * (len(raw) - len(out)))
        else:
            out = out[: len(raw)]
    print(f"  {src.name}: quote pass, size {len(out)}")
    return out


def main() -> int:
    DST.mkdir(parents=True, exist_ok=True)
    files = {
        "Data_Balance_ClientStrings.datc64": SRC / "Data_Balance_ClientStrings.datc64",
        "Data_Balance_BaseItemTypes.datc64": SRC / "Data_Balance_BaseItemTypes.datc64",
        "Data_Balance_ItemClasses.datc64": SRC / "Data_Balance_ItemClasses.datc64",
        "Data_Balance_Words.datc64": SRC / "Data_Balance_Words.datc64",
        "Data_Balance_FlavourText.datc64": SRC / "Data_Balance_FlavourText.datc64",
        "Data_Balance_NPCTextAudio.datc64": SRC / "Data_Balance_NPCTextAudio.datc64",
        "Data_Balance_NPCTalkDialogueTextAudio.datc64": SRC / "Data_Balance_NPCTalkDialogueTextAudio.datc64",
        "Data_Balance_CharacterTextAudio.datc64": SRC / "Data_Balance_CharacterTextAudio.datc64",
        "Data_Balance_Quest.datc64": SRC / "Data_Balance_Quest.datc64",
        "Data_Balance_QuestStates.datc64": SRC / "Data_Balance_QuestStates.datc64",
        "Data_Balance_NPCTalk.datc64": SRC / "Data_Balance_NPCTalk.datc64",
        "Data_Balance_UITalkText.datc64": SRC / "Data_Balance_UITalkText.datc64",
        "Data_StatDescriptions_stat_descriptions.csd": SRC / "Data_StatDescriptions_stat_descriptions.csd",
        "Data_StatDescriptions_gem_stat_descriptions.csd": SRC / "Data_StatDescriptions_gem_stat_descriptions.csd",
        "Data_StatDescriptions_skill_stat_descriptions.csd": SRC / "Data_StatDescriptions_skill_stat_descriptions.csd",
        "Data_StatDescriptions_active_skill_gem_stat_descriptions.csd": SRC / "Data_StatDescriptions_active_skill_gem_stat_descriptions.csd",
        "Data_StatDescriptions_passive_skill_stat_descriptions.csd": SRC / "Data_StatDescriptions_passive_skill_stat_descriptions.csd",
        "Data_StatDescriptions_atlas_stat_descriptions.csd": SRC / "Data_StatDescriptions_atlas_stat_descriptions.csd",
        "Data_StatDescriptions_map_stat_descriptions.csd": SRC / "Data_StatDescriptions_map_stat_descriptions.csd",
        "Data_StatDescriptions_chest_stat_descriptions.csd": SRC / "Data_StatDescriptions_chest_stat_descriptions.csd",
        "Data_StatDescriptions_monster_stat_descriptions.csd": SRC / "Data_StatDescriptions_monster_stat_descriptions.csd",
    }
    TEXT_TABLES = {
        "Data_Balance_NPCTalkDialogueTextAudio.datc64",
        "Data_Balance_CharacterTextAudio.datc64",
        "Data_Balance_Quest.datc64",
        "Data_Balance_QuestStates.datc64",
        "Data_Balance_NPCTalk.datc64",
        "Data_Balance_UITalkText.datc64",
        "Data_Balance_NPCTextAudio.datc64",
    }
    # prefer English backups for tables we already patched
    if (BACKUP / "Data_Balance_ClientStrings.datc64").exists():
        files["Data_Balance_ClientStrings.datc64"] = BACKUP / "Data_Balance_ClientStrings.datc64"
    if (BACKUP / "Data_Balance_BaseItemTypes.datc64").exists():
        files["Data_Balance_BaseItemTypes.datc64"] = BACKUP / "Data_Balance_BaseItemTypes.datc64"
    if (BACKUP / "Data_Balance_NPCTextAudio.datc64").exists():
        files["Data_Balance_NPCTextAudio.datc64"] = BACKUP / "Data_Balance_NPCTextAudio.datc64"
    for extra_name in (
        "Data_Balance_NPCTalkDialogueTextAudio.datc64",
        "Data_Balance_CharacterTextAudio.datc64",
        "Data_Balance_Quest.datc64",
        "Data_Balance_QuestStates.datc64",
        "Data_Balance_NPCTalk.datc64",
        "Data_Balance_UITalkText.datc64",
        "Data_Balance_ItemClasses.datc64",
        "Data_Balance_Words.datc64",
        "Data_Balance_FlavourText.datc64",
        "Data_StatDescriptions_stat_descriptions.csd",
        "Data_StatDescriptions_gem_stat_descriptions.csd",
        "Data_StatDescriptions_skill_stat_descriptions.csd",
        "Data_StatDescriptions_active_skill_gem_stat_descriptions.csd",
        "Data_StatDescriptions_passive_skill_stat_descriptions.csd",
        "Data_StatDescriptions_atlas_stat_descriptions.csd",
        "Data_StatDescriptions_map_stat_descriptions.csd",
        "Data_StatDescriptions_chest_stat_descriptions.csd",
        "Data_StatDescriptions_monster_stat_descriptions.csd",
    ):
        if (BACKUP / extra_name).exists():
            files[extra_name] = BACKUP / extra_name

    for name, src in files.items():
        if not src.exists():
            print("missing", src)
            continue
        print("patching", name, flush=True)
        if name.endswith(".csd"):
            blob = patch_csd(src)
        elif name == "Data_Balance_BaseItemTypes.datc64":
            blob = patch_dat(src, item_names_english=not TRANSLATE_ITEM_NAMES)
        elif name in TEXT_TABLES:
            blob = patch_dat_text(src)
        else:
            blob = patch_dat(src)
        (DST / name).write_bytes(blob)
        assert (DST / name).stat().st_size == src.stat().st_size
    print("wrote", DST)
    return 0


if __name__ == "__main__":
    sys.exit(main())
