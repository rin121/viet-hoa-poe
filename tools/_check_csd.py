# -*- coding: utf-8 -*-
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
b = (ROOT / "data/ggpk-vi-inplace/Data_StatDescriptions_active_skill_gem_stat_descriptions.csd").read_bytes().decode(
    "utf-16le"
)
for pat in ['""', '" "', 'lang ""', '# ""']:
    hits = [m.start() for m in re.finditer(re.escape(pat), b)]
    print(pat, len(hits), hits[:5])
# null chars in text
if "\x00" in b:
    print("NUL in text at", b.index("\x00"))