"""Translate repetitive cosmetic descriptions sentence by sentence.

  cosmetics.py make [chars]   write batches of unique sentence patterns
  cosmetics.py merge          expand translated patterns into data/vi/cosmetics.json

Proper names inside common patterns are replaced by {0}, {1} so each pattern is translated once.
"""
from __future__ import annotations

import re
import sys
from collections import Counter

import batch
import check
from dat import VI, WORK, load, save

G = "cosmetics"
UNITS = WORK / "cosmetics-units.json"
SPLIT = re.compile(r"((?<=[.!?])[ \t]+(?=[A-Z<\[])|[ \t]*\r?\n\s*)")
NAME = r"[A-Z0-9][\w'’:,&()\- ]*?"
PATTERNS = [
    rf"^((?:Changes?|Replaces?) the appearance of .+? (?:to|with|into) (?:the |an? )?)({NAME})(\.?)$",
    rf"^(This character's portals use (?:the )?)({NAME})( [Pp]ortal(?: [Ee]ffect)?\.?)$",
    rf"^(Your )({NAME})( becomes? (?:an? |the )?)({NAME})( [Ee]ffect\.?)$",
    rf"^((?:Adds|Attaches|Applies) (?:the |an? )?)({NAME})((?: [a-z][\w-]*)*? (?:to|onto) (?:any|your|this|an?) .+)$",
    rf"^({NAME})( Skin)$",
]
PATTERNS = [re.compile(p) for p in PATTERNS]


SUFFIX = re.compile(r" ((?:Back |Helmet |Hip )?[Aa]ttachment|(?:Weapon |Character |(?:Rare |Unique )?Finisher )?[Ee]ffect|"
                    r"[Ff]ootprints?|[Pp]ortrait(?: [Ff]rame)?|version)$")
GENERIC = re.compile(r"^(Aura|Herald|Curse|Mark|Spell|Minion|Totem|Golem|Warcry|Item|Weapon|Armour|Helmet|Gloves|Boots|"
                     r"Shield|Ring|Amulet|Belt|Flask|Character|Stash|Map Device|Portal|Skill|Dodge Roll|Merchant Page)")


def pattern(s):
    for i, p in enumerate(PATTERNS):
        m = p.match(s)
        if not m:
            continue
        g = list(m.groups())
        slots = {0} if i == 4 else {1, 3} if i == 2 else {1}
        if i == 4 and (g[0] not in check.keep() or GENERIC.match(g[0])):
            continue
        if i == 2 and GENERIC.match(g[1]):
            slots = {3}
        if i in (0, 3):
            x = SUFFIX.search(g[1])
            if x and x.start() > 2:
                g[1], g[2] = g[1][:x.start()], x.group(0) + g[2]
        if any(len(g[k].split()) > 7 or len(g[k]) < 3 for k in slots):
            continue
        names, out = [], ""
        for k, part in enumerate(g):
            if k in slots:
                out += "{%d}" % len(names)
                names.append(part)
            else:
                out += part
        return out, names
    return s, []


def split(s):
    """[(text, separator)]"""
    parts = SPLIT.split(s)
    return [(parts[i], parts[i + 1] if i + 1 < len(parts) else "") for i in range(0, len(parts), 2)]


def make(size=60000):
    src = load(WORK / "src" / f"{G}.json")
    count = Counter(pattern(t)[0] for s in src for t, _ in split(s.strip()) if t)
    plan, units = {}, {}
    for s, ctx in src.items():
        if "Tencent" in s or "Tencent" in ctx:
            continue
        segs = []
        for t, sep in split(s.strip()):
            u, names = pattern(t)
            if names and count[u] < 3:
                u, names = t, []
            if u.strip():
                units.setdefault(u, ctx.partition(": ")[2])
            segs.append([u, names, sep])
        plan[s] = segs
    save(UNITS, plan)
    for old in batch.B.glob(f"{G}-*.*"):
        old.unlink()
    keys = sorted(units, key=lambda u: ("{" not in u, u.lower()))
    chunks, cur, n = [], [], 0
    for u in keys:
        cur.append(u)
        n += len(u) + 20
        if n >= size:
            chunks.append(cur)
            cur, n = [], 0
    if cur:
        chunks.append(cur)
    for i, ch in enumerate(chunks):
        name = f"{G}-{i:03d}"
        save(batch.B / f"{name}.json", ch)
        lines = ["# Cosmetic shop descriptions. {0} and {1} stand for item or skill names kept in English."]
        for j, u in enumerate(ch):
            if "{" not in u and len(u) < 40:
                lines.append(f"# {units[u]}")
            lines.append(f"{j}\t{u}")
        (batch.B / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(plan)} strings -> {len(keys)} units, {sum(map(len, keys))} chars, {len(chunks)} batches")


def merge():
    done = {}
    for f in sorted(batch.B.glob(f"{G}-[0-9]*.json")):
        _, good, bad, _ = batch.evaluate(f.stem)
        done.update(good)
        if bad:
            print(f.stem, len(bad), bad[:3])
    out, errs = {}, 0
    for s, segs in load(UNITS).items():
        if any(u.strip() and u not in done for u, _, _ in segs):
            continue
        vi = ""
        for u, names, sep in segs:
            v = done.get(u, u)
            for i, n in enumerate(names):
                v = v.replace("{%d}" % i, n)
            vi += v + sep
        vi = s[:len(s) - len(s.lstrip())] + vi + s[len(s.rstrip()):]
        e = check.errors(s, vi)
        if e:
            errs += 1
            if errs < 5:
                print(e, repr(s[:80]))
            continue
        out[s] = vi
    save(VI / f"{G}.json", out)
    print(f"{G}: {len(out)} strings, {errs} errors")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    make(*map(int, sys.argv[2:])) if sys.argv[1] == "make" else merge()
