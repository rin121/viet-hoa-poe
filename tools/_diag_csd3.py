# -*- coding: utf-8 -*-
from pathlib import Path
root = Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\ggpk-vi")
for p in sorted(root.glob("*.csd")):
    text = p.read_bytes().decode("utf-16le")
    if text.startswith("\ufeff"):
        text = text[1:]
    odd = 0
    samples = []
    for i, line in enumerate(text.splitlines(), 1):
        if line.count('"') % 2:
            odd += 1
            if len(samples) < 3:
                samples.append((i, line.strip()[:160]))
    print(p.name, "odd-quote lines", odd)
    for s in samples:
        print(" ", s)
