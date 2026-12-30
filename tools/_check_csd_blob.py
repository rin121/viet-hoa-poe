# -*- coding: utf-8 -*-
from pathlib import Path
p = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-vi\Data_StatDescriptions_stat_descriptions.csd")
t = p.read_bytes().decode("utf-16le")
for s in ["{0}% increased [Physical] Damage", "{0}% tăng [Physical] ST", "Adds {0} to {1} [Fire|Fire] Damage", "Thêm {0} {1} [Fire|Hỏa.]", "{0}% tăng      [Attack]"]:
    print(repr(s), s in t)
