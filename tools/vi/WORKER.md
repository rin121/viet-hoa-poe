# Translation worker instructions

Project root: `C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa` (Windows PowerShell 5; use `;` not `&&`).

1. Read `data/vi/GUIDE.md` and `data/vi/glossary.json` fully; for dialogue also read `data/vi/voices.md` if present.
2. Batches: `data/vi-work/batches/<batch>.txt` — `<n><TAB><english>`. `#` lines give context. `KEEP:` proper names to leave English. `FR:` official French for disambiguation.
3. Translate every line yourself: full meaning, natural in-game Vietnamese. No MT services, word-substitution scripts, or old translation files.
4. Write ~150–250 lines per chunk to `<batch>.out01.txt`, `.out02.txt`, … One line: `<n><TAB><vietnamese>`. Keep `\n` as literal backslash-n. `=` keeps English.
5. Then `python tools/vi/batch.py check <batch>` from project root. Fix errors in `<batch>.out99.txt` (later overrides). Fix real warnings. Non-stat batches: length ratio ≤1.00 by concise rewording, no dropped meaning.
   Stat batches (stats*, skillstats*): no length cap. `% increased` → exactly one "tăng"; `% more` → one "gia tăng"; avoid those plus "giảm" elsewhere on the line (opposite auto-derived).
   story/barks: ratio ~0.98–1.03; idiomatic spoken VI by meaning, not English word order (e.g. "It's a miracle any of us made it out alive" → "Thật kỳ diệu là bọn ta còn sống mà thoát ra"). Glossary mechanics only when the word is a mechanic. lore: ratio ≤1.00.
   Queue: `python tools/vi/batch.py next` claims a batch; `NONE` = empty.
6. Do not run `batch.py merge` or `make`, or edit other files.
7. Reply one line per batch: ok count, remaining errors, ratio.