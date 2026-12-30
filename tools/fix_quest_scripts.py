# -*- coding: utf-8 -*-
"""Revert MT-corrupted quest/NPC script strings (must stay English)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME_TEXT = ROOT / "data" / "bulk_game_text.json"
NPC = ROOT / "data" / "bulk_npc_textaudio.json"

SCRIPT_MARKERS = (
    "SetGlobalAudioParam",
    "SetGlobalParam",
    "DelayIgnoringPause",
    "Delay(",
    "PanAtlas",
    "PlayCharacterAudioEvent",
    "SetStateTo",
    "globals.",
    "RequestAtlasTalk",
    "SuspendAtlasInput",
    "ResumeAtlasInput",
    "ShowNpcDialog",
    "GrantQuest",
    "CompleteQuest",
)


def is_quest_script(en: str) -> bool:
    if any(m in en for m in SCRIPT_MARKERS):
        return True
    if re.search(r"\b[A-Z][a-zA-Z]+\([^)]{2,}\)", en) and (";" in en or "{" in en):
        return True
    return False


def fix_map(path: Path) -> int:
    if not path.exists():
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    n = 0
    out: dict[str, str] = {}
    for en, vi in data.items():
        if is_quest_script(en) or "SetGlobalParam" in vi:
            if vi != en:
                n += 1
            out[en] = en
        else:
            out[en] = vi
    path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return n


def main() -> int:
    n1 = fix_map(GAME_TEXT)
    n2 = fix_map(NPC)
    print(f"reverted script lines: bulk_game_text={n1}, bulk_npc={n2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())