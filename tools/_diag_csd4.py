# -*- coding: utf-8 -*-
from pathlib import Path
p = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-vi\Data_StatDescriptions_stat_descriptions.csd")
text = p.read_bytes().decode("utf-16le")
for needle in ["Những viên ngọc", "Cluster Jewels from Delirium", "Kích hoạt từ"]:
    i = text.find(needle)
    print(needle, i)
    if i>=0:
        print(repr(text[max(0,i-40):i+120]))
