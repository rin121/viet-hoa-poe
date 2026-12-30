# -*- coding: utf-8 -*-
from pathlib import Path
p = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-vi\Data_StatDescriptions_stat_descriptions.csd")
text = p.read_bytes().decode("utf-16le")
for needle in ["GenesisTreeRingCommandSkillSpeedCrafted", "Kích hoạt từ", "{0}% tăng [Physical] ST"]:
    i = text.find(needle)
    print("---", needle, i)
    if i>=0:
        print(repr(text[max(0,i-30):i+140]))
# any function line with more than 2 quotes
bad=0
for line in text.splitlines():
    if "|#" in line or line.strip().startswith("#"):
        if line.count('"') != 2:
            bad += 1
            if bad<=5:
                print("BAD", repr(line.strip())[:200])
print("bad", bad)
