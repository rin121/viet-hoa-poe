# -*- coding: utf-8 -*-
import json, re
from pathlib import Path

mp = json.loads(Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\bulk_stat_text.json").read_text(encoding="utf-8"))
nl = [(k,v) for k,v in mp.items() if "\n" in v or "\r" in v or '"' in v]
print("map entries with newline or quote", len(nl))
for k,v in nl[:10]:
    print("EN", repr(k)[:120])
    print("VI", repr(v)[:120])

vi = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-vi\Data_StatDescriptions_stat_descriptions.csd")
text = vi.read_bytes().decode("utf-16le")
if text.startswith("\ufeff"):
    text = text[1:]
lines = text.splitlines()
bad = []
for i, line in enumerate(lines):
    s = line.strip()
    if not s:
        continue
    # valid function lines typically contain |# or start with # after tabs, or are headers
    if s.startswith("#") or "|#" in s or s.startswith("lang ") or s=="description" or s.startswith("no_description") or s.startswith("canonical"):
        # check quotes balanced on this line
        if s.count('"') % 2 != 0:
            bad.append((i, "odd quotes", line))
        continue
    # identifier lines
    if re.match(r"^\d+$", s) or re.match(r"^\d+ ", s) or re.match(r"^[+\-%A-Za-z0-9_]+$", s):
        continue
    bad.append((i, "unexpected", line))
print("bad lines", len(bad))
for item in bad[:30]:
    print(item[0], item[1], repr(item[2])[:220])

# search the error fragment
for needle in ["là÷", "÷±", "là"]:
    print("find", needle, text.find(needle))
