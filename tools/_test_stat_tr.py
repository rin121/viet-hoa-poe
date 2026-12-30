# -*- coding: utf-8 -*-
import sys

sys.path.insert(0, r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\tools")
from translate_stat_csd import translate_stat

cache: dict[str, str] = {}
samples = [
    "Consuming [Glory] grants you {0}% increased [Attack] damage per [Glory] consumed for 6 seconds, up to 60%",
    "{0}% increased [Physical] Damage",
    "+{0} to maximum Energy Shield",
    "{0}% increased Energy Shield",
    "Adds {0} to {1} [Fire] Damage",
]
for s in samples:
    vi = translate_stat(s, cache)
    print(len(s), len(vi))
    print(" EN", s)
    print(" VI", vi)
    print()
