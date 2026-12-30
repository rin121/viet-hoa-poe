# -*- coding: utf-8 -*-
from __future__ import annotations
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from translate_game_text import argos_translate_raw, load_cache, save_cache
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FILES = ("bulk_game_text.json", "bulk_client_narrative.json")

def split_preserving(text: str):
    parts = []
    i, n = 0, len(text)
    while i < n:
        if text.startswith("<<", i):
            j = text.find(">>", i + 2)
            if j < 0:
                break
            parts.append(("keep", text[i:j+2]))
            i = j + 2
            continue
        ch = text[i]
        if ch == "{":
            depth = 0
            j = i
            while j < n:
                if text[j] == "{":
                    depth += 1
                elif text[j] == "}":
                    depth -= 1
                    if depth == 0:
                        parts.append(("keep", text[i:j+1]))
                        i = j + 1
                        break
                j += 1
            else:
                parts.append(("plain", text[i:]))
                break
            continue
        if ch == "<":
            j = text.find(">", i + 1)
            if j < 0:
                break
            parts.append(("keep", text[i:j+1]))
            i = j + 1
            continue
        if ch == "[":
            j = text.find("]", i + 1)
            if j < 0:
                break
            parts.append(("bracket", text[i:j+1]))
            i = j + 1
            continue
        if ch in "\r\n":
            parts.append(("keep", ch))
            i += 1
            continue
        j = i
        while j < n and text[j] not in "{<[\r\n":
            j += 1
        if j > i:
            parts.append(("plain", text[i:j]))
        i = max(j, i + 1)
    return parts

_CACHE = None


def translate_preserving_markup(en: str) -> str:
    global _CACHE
    if _CACHE is None:
        _CACHE = load_cache()
    out = []
    for kind, part in split_preserving(en):
        if kind in {"keep", "bracket"}:
            out.append(part)
        else:
            core = part.strip()
            if core and any(c.isalpha() for c in core):
                vi = argos_translate_raw(core, _CACHE).strip()
                lead = part[: len(part) - len(part.lstrip(" "))]
                trail = part[len(part.rstrip(" ")) :]
                out.append(lead + vi + trail)
            else:
                out.append(part)
    return "".join(out)

def keep_tokens(en: str):
    return [p for k, p in split_preserving(en) if k == "keep"]

def is_broken(en: str, vi: str) -> bool:
    if not keep_tokens(en):
        return False
    if vi.count("{") != vi.count("}"):
        return True
    for tok in keep_tokens(en):
        if tok not in vi:
            return True
    if "Được rồi" in vi and "{Được" not in en and "{{" in en:
        return True
    if re.search(r"\{\{\{[0-9]+\}\}\}", en) and not re.search(r"\{\{\{[0-9]+\}\}\}", vi):
        return True
    return False

def process_file(path: Path) -> int:
    raw = json.loads(path.read_text(encoding="utf-8"))
    changed = 0
    for en, vi in list(raw.items()):
        if not isinstance(en, str) or not isinstance(vi, str):
            continue
        if not is_broken(en, vi):
            continue
        new = translate_preserving_markup(en)
        if new != vi:
            raw[en] = new
            changed += 1
    if changed:
        path.write_text(json.dumps(raw, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{path.name}: fixed {changed}")
    return changed

def main():
    total = 0
    for name in FILES:
        p = DATA / name
        if p.exists():
            total += process_file(p)
    print("total", total)
    game = json.loads((DATA / "bulk_game_text.json").read_text(encoding="utf-8"))
    key = "Press <N>{{<normal>{{{0}}}}} to use a Life Flask."
    print("Life flask =>", game.get(key))
    if _CACHE is not None:
        save_cache(_CACHE)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
