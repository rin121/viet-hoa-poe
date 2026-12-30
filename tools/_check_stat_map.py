# -*- coding: utf-8 -*-
import json
from pathlib import Path
p = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\bulk_stat_text.json")
d = json.loads(p.read_text(encoding="utf-8"))
needles = ["increased [Physical]", "Energy Shield", "Attack Speed", "Fire Resistance", "to Strength", "Adds {0}", "maximum Life"]
for n in needles:
    hits = [(k, v) for k, v in d.items() if n in k]
    print("====", n, len(hits))
    for k, v in hits[:4]:
        print(" EN", k)
        print(" VI", v)
