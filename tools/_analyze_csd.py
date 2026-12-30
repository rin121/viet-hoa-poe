# -*- coding: utf-8 -*-
import re
from pathlib import Path

VI = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.I,
)


def english_quotes(path: Path) -> list[str]:
    raw = path.read_bytes()
    text = raw.decode("utf-16le")
    if text.startswith("\ufeff"):
        text = text[1:]
    quotes: list[str] = []
    for part in re.split(r"(?=^description\r?$)", text, flags=re.M):
        pre = part.split('lang "', 1)[0] if 'lang "' in part else part
        quotes += re.findall(r'"([^"\n]{3,})"', pre)
    return quotes


files = {
    "backup_main": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\backup-ggpk\Data_StatDescriptions_stat_descriptions.csd"),
    "live_main": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-csd\Data_StatDescriptions_stat_descriptions.csd"),
    "gem": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-csd\Data_StatDescriptions_gem_stat_descriptions.csd"),
    "skill": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-csd\Data_StatDescriptions_skill_stat_descriptions.csd"),
    "passive": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-csd\Data_StatDescriptions_passive_skill_stat_descriptions.csd"),
    "active": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-csd\Data_StatDescriptions_active_skill_gem_stat_descriptions.csd"),
    "atlas": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-csd\Data_StatDescriptions_atlas_stat_descriptions.csd"),
    "map": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-csd\Data_StatDescriptions_map_stat_descriptions.csd"),
    "chest": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-csd\Data_StatDescriptions_chest_stat_descriptions.csd"),
    "monster": Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-csd\Data_StatDescriptions_monster_stat_descriptions.csd"),
}

for name, p in files.items():
    qs = english_quotes(p)
    uniq = list(dict.fromkeys(qs))
    long = sum(1 for q in uniq if len(q) > 400)
    viet = sum(1 for q in uniq if VI.search(q))
    mixed = sum(1 for q in uniq if "tăng" in q or "giảm" in q)
    print(f"{name}: quotes={len(qs)} unique={len(uniq)} long>400={long} viet={viet} mixed={mixed}")
    if uniq:
        print("  ", uniq[0][:140])
        print("  ", uniq[min(25, len(uniq) - 1)][:140])
