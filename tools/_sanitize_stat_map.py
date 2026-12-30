# -*- coding: utf-8 -*-
import json
from pathlib import Path
import sys
sys.path.insert(0, r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\tools")
from build_vi_patch import pad

p = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\bulk_stat_text.json")
d = json.loads(p.read_text(encoding="utf-8"))
n = 0
for en, vi in list(d.items()):
    clean = vi.replace('"', "''").replace("\r", " ").replace("\n", " ")
    clean = pad(en, clean)
    if clean != vi:
        d[en] = clean
        n += 1
p.write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding="utf-8")
print("sanitized", n, "of", len(d))
print("remaining quotes", sum(1 for v in d.values() if '"' in v))
