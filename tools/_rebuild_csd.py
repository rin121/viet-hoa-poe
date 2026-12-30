# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.path.insert(0, r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\tools")
from build_vi_patch import patch_csd, BACKUP, DST

DST.mkdir(parents=True, exist_ok=True)
files = [
    "Data_StatDescriptions_stat_descriptions.csd",
    "Data_StatDescriptions_gem_stat_descriptions.csd",
    "Data_StatDescriptions_skill_stat_descriptions.csd",
    "Data_StatDescriptions_active_skill_gem_stat_descriptions.csd",
    "Data_StatDescriptions_passive_skill_stat_descriptions.csd",
    "Data_StatDescriptions_atlas_stat_descriptions.csd",
    "Data_StatDescriptions_map_stat_descriptions.csd",
    "Data_StatDescriptions_chest_stat_descriptions.csd",
    "Data_StatDescriptions_monster_stat_descriptions.csd",
]
for name in files:
    src = BACKUP / name
    print("patching", name, flush=True)
    blob = patch_csd(src)
    (DST / name).write_bytes(blob)
    assert (DST / name).stat().st_size == src.stat().st_size

# validate quotes on function lines
for name in files:
    text = (DST / name).read_bytes().decode("utf-16le")
    if text.startswith("\ufeff"):
        text = text[1:]
    bad = 0
    for line in text.splitlines():
        s = line.strip()
        if '# "' in s or s.startswith('# "'):
            # content between first and last quote should not contain raw "
            if s.count('"') != 2:
                bad += 1
                if bad <= 3:
                    print("BAD", name, s[:180])
    print(name, "bad quote lines", bad)
