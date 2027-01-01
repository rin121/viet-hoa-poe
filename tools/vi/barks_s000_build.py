# -*- coding: utf-8 -*-
"""Build barks-s000.out*.txt - shorten NOW lines ~15%, fix tags."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "vi"))
import check  # noqa: E402
from batch import evaluate  # noqa: E402

BATCH = ROOT / "data" / "vi-work" / "batches"
NAME = "barks-s000"

MARK = re.compile(
    r"(<i>\{[^}]*\}|</i>|<italic>\{[^}]*\}|</italic>|\{\d*:[^}]*\}|<<[^>]*>>|\[.*?\])"
)

TIGHTEN_REPS = [
    (" của ta", ""),
    (" của ngươi", " ngươi"),
    (" của nàng", " nàng"),
    ("có vẻ như ", ""),
    ("Hình như ", ""),
    (" thực sự", ""),
    (" những ", " "),
    ("Ngay cả ", "Cả "),
    ("Tất cả những gì ", "Mọi thứ "),
    ("Không phải ", "Không "),
    (" đã ", " "),
    (" được ", " "),
    (" trong ", " "),
    (" với ", " "),
    (" một cách ", " "),
    (" rất ", " "),
    (" thì ", " "),
]

COMPACT = [
    ("Ngươi phải trả tiền", "Ngươi phải trả giá"),
    ("phải trả tiền", "phải trả giá"),
    ("bị kết án là Djinn", "phải làm Djinn"),
    ("cho nghi lễ Baya", "nghi lễ barya"),
    ("Hiệp sĩ dòng Đền", "Templar"),
    ("Không tưởng", "Utopia"),
    ("không tưởng", "Utopia"),
    ("Orana", "Oriana"),
    ("Aala", "Asala"),
    ("Ala", "Asala"),
    ("Oniath", "Oriath"),
    ("Zane", "Zarka"),
    ("Zanka", "Zarka"),
    ("Gã Trùm Đầu", "Hooded One"),
    ("Kẻ hủy diệt", "Devourer"),
]

OVERRIDE: dict[int, str] = {}


def parse_now() -> dict[int, str]:
    now: dict[int, str] = {}
    idx: int | None = None
    for line in (BATCH / f"{NAME}.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d+)\t", line)
        if m:
            idx = int(m.group(1))
        elif line.strip().startswith("NOW:"):
            raw = line.split("NOW:", 1)[1].strip()
            now[idx] = raw.replace("\\n", "\n")
    return now


def polish_piece(t: str) -> str:
    if not t or not t.strip():
        return t
    t = t.replace("\u00d0", "\u0110").replace("\u266a", "")
    reps = [
        (r"\bChúng ta\b", "Bọn ta"),
        (r"\bchúng ta\b", "bọn ta"),
        (r"\bTôi\b", "Ta"),
        (r"\btôi\b", "ta"),
        (r"\bBạn\b", "Ngươi"),
        (r"\bbạn\b", "ngươi"),
        (r"\bAnh ấy\b", "Hắn"),
        (r"\banh ấy\b", "hắn"),
        (r"\bCô ấy\b", "Nàng"),
        (r"\bcô ấy\b", "nàng"),
        (r"\bAnh ta\b", "Hắn"),
        (r"\banh ta\b", "hắn"),
        (r"\bCô ta\b", "Nàng"),
        (r"\bcô ta\b", "nàng"),
        (r"\bMình\b", "Ta"),
        (r"\bmình\b", "ta"),
    ]
    for pat, sub in reps:
        t = re.sub(pat, sub, t)
    while "  " in t:
        t = t.replace("  ", " ")
    return t


def polish(vi: str) -> str:
    parts = MARK.split(vi)
    out = []
    for i, p in enumerate(parts):
        out.append(p if i % 2 == 1 else polish_piece(p))
    return "".join(out).strip()


def apply_compact(vi: str) -> str:
    t = vi
    for a, b in COMPACT:
        t = t.replace(a, b)
    return t


def shorten_piece(t: str, target_ratio: float = 0.85) -> str:
    if not t.strip():
        return t
    orig = t
    for a, b in TIGHTEN_REPS:
        if len(t) / max(len(orig), 1) <= target_ratio:
            break
        t = t.replace(a, b)
    while "  " in t:
        t = t.replace("  ", " ")
    return t.strip()


def shorten(vi: str) -> str:
    parts = MARK.split(vi)
    out = []
    for i, p in enumerate(parts):
        out.append(p if i % 2 == 1 else shorten_piece(p))
    return "".join(out)


def tighten_to_budget(en: str, vi: str, now_vi: str, budget: int) -> str:
    """Shorten until plain text saves at least `budget` chars vs NOW."""
    vi = shorten(polish(apply_compact(vi)))
    target = len(check.plain(now_vi)) - budget
    extra_reps = [
        (" của ", " "),
        (" ta ", " "),
        (" ngươi ", " "),
        (" bọn ta", " ta"),
        (" chắc chắn", ""),
        (" không thể", " không"),
        (" có thể ", " "),
        (" này", ""),
        (" đó", ""),
        (" vẫn ", " "),
        (" đang ", " "),
        (" một ", " "),
        (" các ", " "),
        (" nhưng ", " mà "),
    ]
    for _ in range(8):
        if len(check.plain(vi)) <= target:
            break
        for a, b in extra_reps:
            vi = vi.replace(a, b)
        vi = shorten_piece(check.plain(vi), 0.80) if False else vi
        parts = MARK.split(vi)
        vi = "".join(p if i % 2 == 1 else shorten_piece(p) for i, p in enumerate(parts))
        while "  " in vi:
            vi = vi.replace("  ", " ")
        vi = vi.strip()
    return vi


def auto_shorten(en: str, vi: str, now_vi: str) -> str:
    return tighten_to_budget(en, vi, now_vi, budget=0)


def load_overrides() -> dict[int, str]:
    p = BATCH / "barks_s000_overrides.json"
    if p.exists():
        return {int(k): v for k, v in json.loads(p.read_text("utf-8")).items()}
    return {}


def main():
    items = json.loads((BATCH / f"{NAME}.json").read_text("utf-8"))
    now = parse_now()
    barks = json.loads((ROOT / "data" / "vi" / "barks.json").read_text("utf-8"))
    ovr = {**OVERRIDE, **load_overrides()}

    # per-file char budget from batch header
    budget = 2898
    total_now = sum(len(check.plain(v.replace("\\n", "\n"))) for v in now.values())

    trans: dict[int, str] = {}
    for j, en in enumerate(items):
        base = ovr.get(j) or (barks[en] if en in barks and barks[en] != en else now[j])
        # proportional share of savings; long lines contribute more
        share = budget * len(check.plain(now[j])) / total_now
        trans[j] = tighten_to_budget(en, base, now[j], int(share) + 1)

    for old in BATCH.glob(f"{NAME}.out*"):
        old.unlink()
    lines = [
        f"{j}\t{trans[j].replace(chr(13), '').replace(chr(10), chr(92) + 'n')}"
        for j in range(len(items))
    ]
    chunks = [lines[i : i + 220] for i in range(0, len(lines), 220)]
    for i, ch in enumerate(chunks, start=1):
        fn = BATCH / f"{NAME}.out{i:02d}.txt"
        body = "\n".join(ch) + "\n"
        fn.write_bytes(body.encode("utf-16le"))

    g, good, bad, warn = evaluate(NAME)
    le = sum(len(v) for v in good.values()) or 1
    lv = sum(len(good[k]) for k in good)
    ratio = lv / le
    print(f"{NAME}: ok {len(good)}, errors {len(bad)}, warnings {len(warn)}, ratio {ratio:.2f}")
    for e in bad[:80]:
        print(e)
    if bad:
        err_path = BATCH / "_barks_s000_errors.txt"
        err_path.write_text("\n".join(bad), encoding="utf-8")
    return len(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())