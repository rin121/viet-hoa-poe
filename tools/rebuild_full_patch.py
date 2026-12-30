# -*- coding: utf-8 -*-
"""Rebuild Vietnamese game files with full-length strings."""
from __future__ import annotations

import json
import re
import struct
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUP = ROOT / "backup-ggpk"
DST = ROOT / "data" / "ggpk-vi"
DATA = ROOT / "data"


def dat_src(name: str) -> Path:
    p = BACKUP / name
    if name == "Data_Balance_CurrencyItems.datc64":
        from ensure_english_currency_dat import english_score, resolve_currency_dat_for_rebuild

        en = resolve_currency_dat_for_rebuild()
        if english_score(en) >= 2 and en.exists():
            return en
    return p

MAP_FILES = (
    "bulk_game_text.json",
    "bulk_npc_textaudio.json",
    "bulk_client_narrative.json",
    "bulk_item_names.json",
    "bulk_stat_text.json",
    "bulk_skill_descriptions.json",
)

DAT_FILES = (
    "Data_Balance_ClientStrings.datc64",
    "Data_Balance_BaseItemTypes.datc64",
    "Data_Balance_CurrencyItems.datc64",
    "Data_Balance_ItemClasses.datc64",
    "Data_Balance_Words.datc64",
    "Data_Balance_FlavourText.datc64",
    "Data_Balance_NPCTextAudio.datc64",
    "Data_Balance_NPCTalkDialogueTextAudio.datc64",
    "Data_Balance_CharacterTextAudio.datc64",
    "Data_Balance_Quest.datc64",
    "Data_Balance_QuestStates.datc64",
    "Data_Balance_NPCTalk.datc64",
    "Data_Balance_UITalkText.datc64",
)

CSD_FILES = (
    "Data_StatDescriptions_stat_descriptions.csd",
    "Data_StatDescriptions_gem_stat_descriptions.csd",
    "Data_StatDescriptions_skill_stat_descriptions.csd",
    "Data_StatDescriptions_active_skill_gem_stat_descriptions.csd",
    "Data_StatDescriptions_passive_skill_stat_descriptions.csd",
    "Data_StatDescriptions_atlas_stat_descriptions.csd",
    "Data_StatDescriptions_map_stat_descriptions.csd",
    "Data_StatDescriptions_chest_stat_descriptions.csd",
    "Data_StatDescriptions_monster_stat_descriptions.csd",
)


def load_mapping() -> dict[str, str]:
    mapping: dict[str, str] = {}
    for name in MAP_FILES:
        path = DATA / name
        if not path.exists():
            continue
        raw = json.loads(path.read_text(encoding="utf-8"))
        for en, vi in raw.items():
            if isinstance(en, str) and isinstance(vi, str) and vi.strip() and vi.strip() != en.strip():
                mapping[en] = vi.strip() if not en[:1].isspace() else vi
                if en[:1].isspace() and not mapping[en][:1].isspace():
                    mapping[en] = en[: len(en) - len(en.lstrip(" "))] + vi.strip()
    return mapping


def u16_at(buf: bytes | bytearray, pos: int) -> int:
    return buf[pos] | (buf[pos + 1] << 8)


def read_utf16(buf: bytes | bytearray, pos: int) -> str:
    chars: list[str] = []
    while pos + 1 < len(buf):
        code = u16_at(buf, pos)
        if code == 0:
            break
        chars.append(chr(code))
        pos += 2
    return "".join(chars)


def index_pointers(buf: bytes | bytearray, sep: int) -> dict[int, list[int]]:
    found: dict[int, list[int]] = defaultdict(list)
    limit = len(buf) - sep
    end = len(buf) - 7
    # Một số bảng (CurrencyItems row 225) có pointer ở offset lẻ.
    for pos in range(0, end):
        value = struct.unpack_from("<Q", buf, pos)[0]
        if 8 <= value < limit + 8:
            found[value].append(pos)
    return found


def find_strings(buf: bytes | bytearray, sep: int, mapping: dict[str, str], pointers: dict[int, list[int]]) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    seen: set[int] = set()
    # Ghi đè bản dịch cũ: con trỏ có thể trỏ chuỗi VI (value) thay vì EN
    value_to_en: dict[str, str] = {}
    for en, vi in mapping.items():
        if vi and vi.strip() and vi not in value_to_en:
            value_to_en[vi.strip()] = en
    for off in pointers:
        pos = sep + off
        if pos in seen or pos + 1 >= len(buf):
            continue
        text = read_utf16(buf, pos)
        if text in mapping and mapping[text] != text:
            seen.add(pos)
            hits.append((pos, text))
            continue
        en = value_to_en.get(text.strip())
        if en and en in mapping and mapping[en] != text:
            seen.add(pos)
            hits.append((pos, en))
    return hits


def rebuild_dat(src: Path, mapping: dict[str, str]) -> bytes:
    buf = bytearray(src.read_bytes())
    sep = buf.find(b"\xbb" * 8)
    if sep < 0:
        raise RuntimeError(f"no dat separator in {src.name}")
    pointers = index_pointers(buf, sep)
    hits = find_strings(buf, sep, mapping, pointers)
    inplace = 0
    moved = 0
    skipped = 0
    for pos, en in hits:
        vi = mapping[en]
        current = read_utf16(buf, pos)
        if vi == current:
            continue
        old_off = pos - sep
        refs = [p for p in pointers.get(old_off, []) if read_utf16(buf, sep + old_off) == current]
        if len(vi) <= len(current):
            encoded = vi.encode("utf-16le")
            buf[pos : pos + len(encoded)] = encoded
            # Terminate early so the game reads the full shorter sentence and stops.
            term = pos + len(encoded)
            buf[term : term + 2] = b"\x00\x00"
            inplace += 1
            continue
        if not refs:
            skipped += 1
            continue
        if len(buf) % 2:
            buf.append(0)
        new_off = len(buf) - sep
        buf.extend(vi.encode("utf-16le"))
        buf.extend(b"\x00\x00")
        packed = struct.pack("<Q", new_off)
        for ref in refs:
            buf[ref : ref + 8] = packed
        pointers[new_off] = refs
        moved += 1
    print(f"  {src.name}: inplace {inplace}, moved {moved}, skipped {skipped}, size {len(buf)}")
    return bytes(buf)


def rebuild_csd(src: Path, mapping: dict[str, str]) -> bytes:
    raw = src.read_bytes()
    text = raw.decode("utf-16le")
    feff = text.startswith("\ufeff")
    body = text[1:] if feff else text

    def skip_quoted(text: str) -> bool:
        if text.startswith("Data/") or text.startswith("Metadata/") or ".csd" in text:
            return True
        if text in {"Korean", "Japanese", "Traditional Chinese", "Simplified Chinese", "Thai", "Russian", "Turkish", "German", "French", "Spanish", "Portuguese"}:
            return True
        if len(text) < 3:
            return True
        return False

    def repl(match: re.Match[str]) -> str:
        quote = match.group(1)
        if skip_quoted(quote):
            return match.group(0)
        vi = mapping.get(quote)
        if not vi:
            return match.group(0)
        vi = vi.replace('"', "''").replace("\r", " ").replace("\n", " ")
        return '"' + vi + '"'

    chunks: list[str] = []
    n = 0
    for part in re.split(r"(?=^description\r?$)", body, flags=re.M):
        if 'lang "' in part:
            pre, rest = part.split('lang "', 1)
            new_pre, k = re.subn(r'"([^"\n]{2,})"', repl, pre)
            n += k
            chunks.append(new_pre + 'lang "' + rest)
        else:
            new_part, k = re.subn(r'"([^"\n]{2,})"', repl, part)
            n += k
            chunks.append(new_part)
    out_text = ("\ufeff" + "".join(chunks)) if feff else "".join(chunks)
    print(f"  {src.name}: {n} quotes, size {len(out_text) * 2}")
    return out_text.encode("utf-16le")


def verify_login(blob: bytes) -> None:
    sep = blob.find(b"\xbb" * 8)
    needle = "Log In".encode("utf-16le")
    # The English bytes may remain, but the row pointer must read Vietnamese.
    pos = 0
    found = False
    while True:
        i = blob.find(needle, pos)
        if i < 0:
            break
        pos = i + 2
    # Find pointer that used to target Log In by scanning for the new text.
    vi = "Đăng nhập".encode("utf-16le")
    if vi not in blob:
        raise RuntimeError("ClientStrings is missing Đăng nhập")
    # Confirm at least one pointer resolves to Đăng nhập
    limit = len(blob)
    sep_limit = limit - sep
    for ref in range(0, limit - 7, 2):
        off = struct.unpack_from("<Q", blob, ref)[0]
        if not (8 <= off < sep_limit):
            continue
        target = sep + off
        if blob[target : target + len(vi)] == vi and read_utf16(blob, target) == "Đăng nhập":
            found = True
            break
    if not found:
        raise RuntimeError("No ClientStrings pointer reads Đăng nhập")
    print("  login pointer reads Đăng nhập")


def main() -> int:
    DST.mkdir(parents=True, exist_ok=True)
    mapping = load_mapping()
    print("mapping", len(mapping))
    for name in DAT_FILES:
        src = dat_src(name)
        if not src.exists():
            print("missing", src)
            continue
        print("dat", name, flush=True)
        blob = rebuild_dat(src, mapping)
        if name == "Data_Balance_ClientStrings.datc64":
            verify_login(blob)
        (DST / name).write_bytes(blob)
    for name in CSD_FILES:
        src = BACKUP / name
        if not src.exists():
            print("missing", src)
            continue
        print("csd", name, flush=True)
        (DST / name).write_bytes(rebuild_csd(src, mapping))
    print("wrote", DST)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
