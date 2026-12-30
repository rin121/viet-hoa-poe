# -*- coding: utf-8 -*-
from pathlib import Path

bak = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\backup-ggpk\Data_StatDescriptions_stat_descriptions.csd")
vi = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-vi\Data_StatDescriptions_stat_descriptions.csd")
print("bak", bak.stat().st_size, "vi", vi.stat().st_size, "same", bak.stat().st_size==vi.stat().st_size)

def load(p):
    t = p.read_bytes().decode("utf-16le")
    if t.startswith("\ufeff"):
        t = t[1:]
    return t

tb, tv = load(bak), load(vi)
print("chars", len(tb), len(tv))
bl, vl = tb.splitlines(), tv.splitlines()
print("lines", len(bl), len(vl))

# find first differing line
n = min(len(bl), len(vl))
diff = 0
first = None
for i in range(n):
    if bl[i] != vl[i]:
        diff += 1
        if first is None:
            first = i
print("diff lines", diff, "first", first)
if first is not None:
    for j in range(max(0, first-3), min(n, first+8)):
        print(f"B{j}: {bl[j]!r}")
        print(f"V{j}: {vl[j]!r}")

# lines that are not quotes / lang / description / ids
bad = []
for i, line in enumerate(vl):
    s = line.strip()
    if not s:
        continue
    if s in {"description"} or s.startswith("lang ") or s.startswith("#") or s.isdigit() or s.replace("_","").replace("%","").replace("+","").isalnum() or s.startswith("canonical") or s.startswith("no_description"):
        continue
    # keep typical csd tokens
    if s.startswith("#"):
        continue
    bad.append((i, line))
print("odd lines", len(bad))
for i, line in bad[:20]:
    print(i, repr(line)[:200])

# search la
idx = tv.find("là")
print("first la", idx)
if idx>=0:
    print(repr(tv[max(0,idx-80):idx+80]))
