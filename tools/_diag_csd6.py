# -*- coding: utf-8 -*-
from pathlib import Path
p = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-verify\Data_StatDescriptions_stat_descriptions.csd")
text = p.read_bytes().decode("utf-16le")
print("VI phys", "{0}% tăng [Physical] ST" in text)
print("EN phys", "{0}% increased [Physical] Damage" in text)
bad=0
for line in text.splitlines():
    if "|#" in line or line.strip().startswith("#"):
        if line.count('"') != 2:
            bad += 1
print("bad quote lines", bad)
print("inner raw quote", 'Kích hoạt từ "' in text)
