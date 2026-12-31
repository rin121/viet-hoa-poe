"""Apply packed files to Content.ggpk with backup and verification.

  apply.py <dir>        back up live files, patch, verify
  apply.py all          apply every packed phase in order
  apply.py rollback     restore the most recent backup
  apply.py restore      restore English for every file touched
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from dat import DATA, ROOT, Dat, dat_rel, en_root

GGPK = ROOT.parent / "Content.ggpk"
BACKUPS = DATA / "ggpk-vi-backup"
TMP = DATA / "ggpk-vi-verify"
NEW = DATA / "ggpk-vi-new"


def exe(n):
    return str(ROOT / "tools" / n / "bin/Release/net8.0" / f"{n}.exe")


def files(d: Path):
    return sorted(p.relative_to(d).as_posix() for p in (d / "data").rglob("*") if p.is_file())


def fetch(dest: Path, rels):
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    lst = dest / "files.txt"
    lst.write_text("\n".join(rels), encoding="utf-8")
    subprocess.run([exe("ExtractKnown"), "--tree", str(GGPK), str(dest), str(lst)], check=True)


def game_running():
    o = subprocess.run(["tasklist"], capture_output=True, text=True, errors="ignore").stdout.lower()
    return "pathofexile" in o


def patchable(d: Path) -> Path:
    """Copy of d limited to per-file bundles (Folders/data/XX/), the layout the original patch used.

    Changing a shared bundle (Tiny.*, Folders/data/*.bundle.bin) makes the client restore every modified bundle.
    """
    (DATA / "vi-work").mkdir(exist_ok=True)
    lst, out = DATA / "vi-work" / "apply-rels.txt", DATA / "vi-work" / "apply-bundles.txt"
    lst.write_text("\n".join(files(d)), encoding="utf-8")
    subprocess.run([exe("ExtractKnown"), "--bundles", str(GGPK), str(lst), str(out)], check=True)
    where = dict(l.split("\t") for l in out.read_text(encoding="utf-8").splitlines())
    stage = DATA / "ggpk-vi-stage"
    shutil.rmtree(stage, ignore_errors=True)
    skipped = []
    for x in files(d):
        if not re.match(r"Folders/data/[0-9A-Fa-f]{2}/", where.get(x, "")):
            skipped.append(x)
            continue
        (stage / x).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(d / x, stage / x)
    if skipped:
        (DATA / "vi-work").mkdir(exist_ok=True)
        (DATA / "vi-work" / "skipped-shared.txt").write_text("\n".join(skipped), encoding="utf-8")
        print(f"skipped {len(skipped)} small files in shared bundles (list: data/vi-work/skipped-shared.txt)")
    return stage


def patch(d: Path, backup=True):
    if game_running():
        sys.exit("Game is running. Close Path of Exile 2 first.")
    d = patchable(d)
    rels = files(d)
    if not rels:
        sys.exit(f"nothing to patch in {d}")
    if backup:
        b = BACKUPS / time.strftime("%Y%m%d-%H%M%S")
        fetch(b, rels)
        print("backup ->", b)
    r = subprocess.run([exe("InPlacePatch"), str(GGPK), str(d)], capture_output=True, text=True, errors="replace")
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "", r.stderr)
    if r.returncode:
        sys.exit(r.returncode)
    if not r.stdout.strip().endswith(f"Patched {len(rels)} files in {r.stdout.strip().split()[-2]} bundles."):
        sys.exit("unexpected patch count")
    fetch(TMP, rels)
    bad = [x for x in rels if (TMP / x).read_bytes() != (d / x).read_bytes()]
    if bad:
        sys.exit(f"verify failed: {bad[:5]}")
    print(f"verified {len(rels)} files")


def regression():
    """Check that core content in the live GGPK is in the expected state."""
    want = ["ClientStrings", "BaseItemTypes", "Quest", "QuestStates", "NPCTalk", "CurrencyItems"]
    csds = ["data/statdescriptions/stat_descriptions.csd", "data/statdescriptions/passive_skill_stat_descriptions.csd"]
    fetch(TMP, [dat_rel(t) for t in want] + csds)
    live = {t: Dat(t, (TMP / dat_rel(t)).read_bytes()) for t in want}

    def col(d, c):
        return [s for *_, s in d.strings(c)]

    def changed(t, c):
        return sum(a != b for a, b in zip(col(Dat(t), c), col(live[t], c)))

    res = {
        "item names English": col(live["BaseItemTypes"], "Name") == col(Dat("BaseItemTypes"), "Name"),
        "UI translated": changed("ClientStrings", "Text") > 1000,
        "currency translated": changed("CurrencyItems", "Description") > 100,
        "quest titles translated": changed("Quest", "Name") > 50,
        "quest objectives translated": changed("QuestStates", "Message") > 300,
        "NPCTalk scripts intact": all(col(live["NPCTalk"], c) == col(Dat("NPCTalk"), c) for c in ("Script", "Script2")),
        "currency actions intact": col(live["CurrencyItems"], "Action") == col(Dat("CurrencyItems"), "Action"),
    }
    for c in csds:
        res[c.rsplit("/", 1)[1] + " translated"] = (TMP / c).read_bytes() != (en_root() / c).read_bytes()
    for k, v in res.items():
        print(("OK   " if v else "FAIL ") + k)
    return all(res.values())


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "prepare":
        root = en_root()
        stamp = NEW / "version.txt"
        if not (root / "data").exists():
            subprocess.run([sys.executable, str(ROOT / "tools/restore_english_cdn.py"), "--all"], check=True)
        if not stamp.exists() or stamp.read_text() != root.name:
            for p in sorted(NEW.glob("p*")):
                subprocess.run([sys.executable, str(ROOT / "tools/vi/pack.py"), p.name[1:]], check=True)
            NEW.mkdir(exist_ok=True)
            stamp.write_text(root.name)
        return 0
    if cmd == "check":
        return 0 if regression() else 1
    if cmd == "rollback":
        b = sorted(BACKUPS.iterdir())[-1]
        patch(b, backup=False)
        return 0
    if cmd == "restore":
        dirs = (list(BACKUPS.iterdir()) if BACKUPS.exists() else []) + list(NEW.glob("p*"))
        rels = sorted({x for b in dirs for x in files(b)})
        d = DATA / "ggpk-vi-restore"
        shutil.rmtree(d, ignore_errors=True)
        for x in rels:
            (d / x).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(en_root() / x, d / x)
        if rels:
            patch(d, backup=False)
        return 0
    if cmd == "all":
        d = DATA / "ggpk-vi-all"
        shutil.rmtree(d, ignore_errors=True)
        for p in sorted(NEW.glob("p*")):
            shutil.copytree(p, d, dirs_exist_ok=True)
        patch(d)
    else:
        patch(Path(cmd))
    return 0 if regression() else 1


if __name__ == "__main__":
    raise SystemExit(main())
