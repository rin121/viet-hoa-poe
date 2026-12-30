# -*- coding: utf-8 -*-
import json, re
from pathlib import Path
import sys
sys.path.insert(0, r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\tools")
from build_vi_patch import pad

p = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\bulk_stat_text.json")
d = json.loads(p.read_text(encoding="utf-8"))
DISP = {
    "Fire Resistance": "Kháng lửa",
    "Cold Resistance": "Kháng băng",
    "Lightning Resistance": "Kháng sét",
    "Chaos Resistance": "Kháng hỗn",
    "Physical Damage": "ST vật lý",
    "Fire Damage": "ST lửa",
    "Cold Damage": "ST băng",
    "Lightning Damage": "ST sét",
    "Energy Shield": "Energy Shield",
    "Attack Speed": "Tốc đánh",
    "Cast Speed": "Tốc niệm",
    "Maximum Life": "Máu tối đa",
    "Maximum Mana": "Mana tối đa",
}
n = 0
for en, vi in list(d.items()):
    new = vi
    for tag_disp, viet in DISP.items():
        # replace display part inside [Tag|Display]
        def repl(m, viet=viet, tag_disp=tag_disp):
            inner = m.group(1)
            if "|" not in inner:
                return m.group(0)
            tag, display = inner.split("|", 1)
            if display.strip() == tag_disp or tag_disp in display:
                fitted = pad(display, viet) if len(viet) <= len(display) else viet[:len(display)]
                return "[" + tag + "|" + fitted + "]"
            return m.group(0)
        new = re.sub(r"\[([^\]]+)\]", repl, new)
    if new != vi:
        d[en] = pad(en, new)
        n += 1
p.write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding="utf-8")
print("updated", n)
# show fire resist sample
for k,v in d.items():
    if "Fire Resistance" in k:
        print(k)
        print(v)
        break
