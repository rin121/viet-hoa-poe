# -*- coding: utf-8 -*-
"""Offline EN→VI maps for quest, dialogue, and remaining UI tables (same UTF-16 length)."""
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
KNOWN = ROOT / "data" / "ggpk-known"
CACHE_PATH = ROOT / "data" / "argos_mt_cache.json"
OUT_PATH = ROOT / "data" / "bulk_game_text.json"
OUT_NPC = ROOT / "data" / "bulk_npc_textaudio.json"
OUT_CLIENT = ROOT / "data" / "bulk_client_narrative.json"

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_vi_patch import pad  # noqa: E402

MARKUP_SPLIT = re.compile(r"(\{[^}]*\}|<[^>]*>|\[[^\]]*\])")
BRACE_INNER_VI: dict[str, str] = {
    "not": "ko ",
    "can": "có ",
    "son": "con",
    "you": "bạn",
    "You": "Bạn",
    "me?": "ta?",
    "me": "ta",
}

TABLES = [
    "Data_Balance_Quest.datc64",
    "Data_Balance_QuestStates.datc64",
    "Data_Balance_NPCTalk.datc64",
    "Data_Balance_NPCTalkDialogueTextAudio.datc64",
    "Data_Balance_CharacterTextAudio.datc64",
    "Data_Balance_UITalkText.datc64",
    "Data_Balance_NPCTextAudio.datc64",
    "Data_Balance_ClientStrings.datc64",
    "Data_Balance_FlavourText.datc64",
]

EXACT: dict[str, str] = {
    "Continue": "Tiếp tục",
    "Quest Complete": "Xong nhiệm vụ",
    "Talk to Renly for your reward": "Nói với Renly lấy thưởng",
    "Secrets in the Dark": "Bí mật bóng đêm",
    "A Call to Arms": "Kêu gọi vũ khí",
    "Treacherous Ground": "Đất hiểm nguy",
    "Travel through Clearfell to the Grelwood": "Xuyên Clearfell tới Grelwood",
    "Search the Grelwood for evidence of the Count's activities": "Tìm trong Grelwood bằng chứng về hoạt động của Bá tước.",
    "Search the Grelwood for any hint of what might have happened to the Count and his men that fateful night.": "Tìm trong Grelwood manh mối về điều xảy ra với Bá tước và quân hầu đêm định mệnh ấy.",
    "Search the Grelwood": "Khám phá Grelwood",
    "Find the entrance to the Red Vale in the Grelwood\nSearch the Red Vale for Obelisks of Rust which contain Runes of Power": "Tìm lối vào Thung lũng Đỏ trong Grelwood.\nTìm ở Thung lũng Đỏ các Đài tưởng niệm Rỉ sét chứa Rune Sức mạnh.",
    "Vanguard of Ogham,\r\n\r\nAll provisions sent to outposts must be returned to the Manor immediately. \r\n\r\nHonest subjects can come to me for aid. Disloyal parasites deserve to be starved.": "Tiên phong của Ogham,\r\n\r\nMọi lương thực gửi tới các tiền đồn phải được trả về Manor ngay lập tức.\r\n\r\nThần dân trung thành có thể đến gặp ta để xin giúp đỡ. Kẻ phản bội đáng bị bỏ đói.",
    "The Count's Messenger": "Sứ giả của Bá tước",
    "Speak to Varric to travel to the Forest Outpost": "Gặp Varric tới đồn rừng",
    "<i>{You} need to trust <i>{me?} ": "<i>{Bạn} cần tin <i>{ta?} ",
}

KEEP_WORDS = frozenset(
    {
        "Clearfell",
        "Grelwood",
        "Renly",
        "Varric",
        "Finn",
        "Wraeclast",
        "Ogham",
        "Ogham",
        "Manor",
        "Ranger",
        "Witch",
        "Warrior",
        "Monk",
        "Mercenary",
        "Sorceress",
        "Huntress",
        "Druid",
        "PoE",
        "NPC",
    }
)

SKIP_SUBSTR = (
    "Metadata/",
    "Audio/",
    ".ogg",
    "Art/",
    "http://",
    "https://",
    "();",
    "triggerer.",
    "SetGlobalAudioParam",
    "DelayIgnoringPause",
    "PanAtlas(",
    "PlayCharacterAudioEvent",
    "SetStateTo(",
    "globals.",
    "RequestAtlasTalk",
)


def collect_utf16_strings(blob: bytes, maxlen: int = 2500) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for off in (0, 1):
        text = blob[off:].decode("utf-16le", "ignore")
        for s in text.split("\x00"):
            if 2 <= len(s) <= maxlen and s not in seen:
                seen.add(s)
                out.append(s)
    return out


def is_game_text(s: str) -> bool:
    if any(x in s for x in SKIP_SUBSTR):
        return False
    if s.startswith("[DNT"):
        return False
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]+", s):
        return False
    if s.startswith("<valuedefault>"):
        return False
    letters = sum(c.isalpha() for c in s)
    if letters < 3:
        return False
    ascii_ratio = sum(1 for c in s if ord(c) < 128) / max(len(s), 1)
    if ascii_ratio < 0.82:
        return False
    if " " not in s and "<" not in s and "{" not in s:
        # short labels / titles still useful if they look like English words
        if not re.fullmatch(r"[A-Za-z][A-Za-z' \-]{2,40}", s):
            return False
    return True


def fit(en: str, vi: str) -> str:
    vi = vi.replace("\r\n", "\n").strip()
    lead = len(en) - len(en.lstrip(" "))
    if lead and not vi.startswith(" "):
        vi = (" " * lead) + vi
    return vi


def looks_vietnamese(s: str) -> bool:
    return bool(re.search(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]", s))


def load_cache() -> dict[str, str]:
    if not CACHE_PATH.exists():
        return {}
    raw = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def save_cache(cache: dict[str, str]) -> None:
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


_TRANSLATOR = None
KEEP_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in sorted(KEEP_WORDS, key=len, reverse=True)) + r")\b"
)


def argos_translate_raw(text: str, cache: dict[str, str]) -> str:
    global _TRANSLATOR
    lead = len(text) - len(text.lstrip(" "))
    trail = len(text) - len(text.rstrip(" "))
    key = text.strip()
    if not key or not re.search(r"[A-Za-z]", key):
        return text
    if key in cache:
        vi = cache[key]
    else:
        if _TRANSLATOR is None:
            import argostranslate.translate as _TRANSLATOR  # type: ignore
        try:
            vi = _TRANSLATOR.translate(key, "en", "vi")
        except Exception:
            vi = key
        cache[key] = vi
    return (" " * lead) + vi + (" " * trail)


def argos_translate(text: str, cache: dict[str, str]) -> str:
    parts = KEEP_RE.split(text)
    out: list[str] = []
    for p in parts:
        if not p:
            continue
        if p in KEEP_WORDS:
            out.append(p)
        else:
            out.append(argos_translate_raw(p, cache) if re.search(r"[A-Za-z]", p) else p)
    return "".join(out)


def restore_keep_words(en: str, vi: str) -> str:
    for w in ("Clearfell", "Grelwood", "Renly", "Varric", "Finn", "Wraeclast"):
        if w in en and w not in vi:
            vi = (vi + " " + w).strip()
    return vi


def translate_line(en: str, cache: dict[str, str]) -> str:
    if en in EXACT:
        return fit(en, EXACT[en])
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
            elif re.search(r"[A-Za-z]{2,}", inner) and not re.fullmatch(r"\d+", inner):
                fitted = fit(inner, argos_translate(inner, cache))
                out.append("{" + fitted + "}")
            else:
                out.append(p)
        else:
            lead = len(p) - len(p.lstrip(" "))
            trail = len(p) - len(p.rstrip(" "))
            core = p.strip(" ")
            if not core:
                out.append(p)
                continue
            vi_core = argos_translate(core, cache)
            vi_core = restore_keep_words(core, vi_core)
            out.append((" " * lead) + vi_core + (" " * trail))
    vi = "".join(out)
    return fit(en, vi)


def table_path(name: str) -> pathlib.Path | None:
    for folder in (BACKUP, KNOWN):
        p = folder / name
        if p.exists():
            return p
    return None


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
    for name in TABLES:
        src = table_path(name)
        if not src:
            print("missing", name)
            continue
        n = 0
        for s in collect_utf16_strings(src.read_bytes()):
            if s in seen or not is_game_text(s):
                continue
            seen.add(s)
            lines.append(s)
            n += 1
        print(f"{name}: {n} text lines")

    todo = [s for s in lines if s not in mapping or mapping[s].strip() == s.strip()]
    if args.limit > 0:
        todo = todo[: args.limit]
    print(f"total unique text {len(lines)}, already mapped {len(lines) - len([s for s in lines if s not in mapping or mapping[s].strip() == s.strip()])}, translating {len(todo)}")

    added = 0
    for i, en in enumerate(todo):
        vi = translate_line(en, cache)
        if vi.strip() and vi.strip() != en.strip():
            mapping[en] = vi
            added += 1
        if i and i % 50 == 0:
            save_cache(cache)
            OUT_PATH.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
            print(f"  progress {i}/{len(todo)} added {added} viet={looks_vietnamese(vi)}", flush=True)

    save_cache(cache)
    OUT_PATH.write_text(json.dumps(mapping, ensure_ascii=False, indent=0), encoding="utf-8")

    # Keep existing NPC/client maps in sync so old builders still see dialogue.
    npc = {}
    if OUT_NPC.exists():
        try:
            npc = json.loads(OUT_NPC.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            npc = {}
    client = {}
    if OUT_CLIENT.exists():
        try:
            client = json.loads(OUT_CLIENT.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            client = {}
    npc_src = table_path("Data_Balance_NPCTextAudio.datc64")
    if npc_src:
        for s in collect_utf16_strings(npc_src.read_bytes()):
            if s in mapping:
                npc[s] = mapping[s]
    cli_src = table_path("Data_Balance_ClientStrings.datc64")
    if cli_src:
        for s in collect_utf16_strings(cli_src.read_bytes()):
            if s in mapping:
                client[s] = mapping[s]
    OUT_NPC.write_text(json.dumps(npc, ensure_ascii=False, indent=0), encoding="utf-8")
    OUT_CLIENT.write_text(json.dumps(client, ensure_ascii=False, indent=0), encoding="utf-8")
    viet = sum(1 for v in mapping.values() if looks_vietnamese(v))
    print(f"wrote {len(mapping)} entries ({viet} with Vietnamese letters) -> {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
