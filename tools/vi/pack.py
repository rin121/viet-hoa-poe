"""Pack translations into same-size DAT/CSD files. Never truncates text.

  pack.py <phase> [--only NAME ...]   build data/ggpk-vi-new/p<phase>/
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from collections import defaultdict

import check
import extract as ex
from csd import Csd
from dat import DATA, VI, WORK, Dat, dat_rel, en_root, load, save

OUT = DATA / "ggpk-vi-new"
RECLAIM_COLS = {"ActiveSkills": ["WebsiteDescription"]}
# Tiny label tables with no room for [Key|text]; the same Vietnamese text is shown without the link wrapper.
PLAIN_LINKS = {"EssenceTargetItemCategories", "GemTags", "SoulCoreTypes", "SoulCoreStatCategories",
               "ItemClassCategories", "CostTypes"}
# Tables whose labels share storage with their Ids, so no full translation can fit.
# Only the labels that fit are translated; the rest stay in English.
FIT_ONLY = {"PassiveSkillStatCategories", "HideoutDoodadCategory", "UniqueStashTypes"}
GARBAGE = ("Naong", "ItemRamity", "ItemRatric", "Cầu Transmutation")
# Spot checks carried over from tools/pack_inplace_vi.py
MUST = {
    "CurrencyItems": ["Upgrades a [ItemRarity|Normal] item to a [ItemRarity|Magic] item with 1 modifier"],
    "ClientStrings": ["Requirements"],
    "Quest": ["The Trail of Corruption"],
    "QuestStates": ["Find the entrance to the Village"],
    "ActiveSkills": ["Fire a burst of [Chaos] energy at the target.",
                     "Cause an explosion of bone fragments after a short delay."],
    "data/statdescriptions/stat_descriptions.csd": ["{0:+d} to maximum Life", "{0} Life Regeneration per second"],
}


def spot_fail(msg):
    # A later game patch may reword these strings; only enforce on the version they were written for.
    if en_root().name == "1.0.1.2.2":
        raise ValueError(msg)
    print("WARN", msg)


def shared_bundles():
    """Files stored in shared bundles, which apply.py cannot patch."""
    return set(load(VI / "shared_bundles.json", []))


def overrides():
    """{"Table": {"<english>": vi}} or {"Table": {"#<Id>": vi}}"""
    return load(VI / "overrides.json", {})


def write(out, rel, blob):
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(blob)


def reclaim(t, d, cols):
    extra = {}
    for c in cols:
        for _, _, p, s in d.strings(c):
            if s.startswith(("[DNT", "[UNUSED")) and len(s) > 6:
                extra[p] = "[DNT]"
    for c in RECLAIM_COLS.get(t, []):
        for _, _, p, s in d.strings(c):
            if s:
                extra[p] = ""
    return extra


def pack_table(t, parts, ov):
    d = ex.table(t)
    cfg = load(VI / "columns.json")
    repl, owner, cols = {}, {}, set()
    total = hit = 0
    seen = set()
    for g, gcols in parts:
        m = load(VI / f"{g}.json", {})
        for c in gcols:
            name = d.cols[d.col(c)]["name"] or ""
            if re.search(cfg["forbidden"], name):
                raise ValueError(f"{t}.{name} is a protected column")
            cols.add(d.col(c))
        for r, c, p, s in ex.rows(g, t, gcols):
            total += 1
            seen.add(s)
            rid = d.get(r, 0) if d.cols[0]["type"] == "string" and not d.cols[0]["array"] else r
            vi = ov.get(f"#{rid}", ov.get(s, m.get(s)))
            if vi is None:
                continue
            hit += 1
            if vi != s:
                err = check.errors(s, vi)
                if err and s in ov and "[" not in vi:
                    err = check.errors(check.BR.sub(lambda m: m.group(2) or m.group(1), s), vi)
                if err or any(x in vi for x in GARBAGE):
                    raise ValueError(f"{t}: {err} :: {s[:60]}")
                repl[p] = vi
                owner[s] = (g, vi)
    for s in MUST.get(t, []):
        if s in seen and s not in owner:
            spot_fail(f"{t}: missing translation for {s!r}")
    blob = d.rebuild(repl)
    size = len(d.buf)
    if len(blob) > size:
        repl.update(reclaim(t, d, cols))
        blob = d.rebuild(repl, tails=True)
    if len(blob) > size and (t in PLAIN_LINKS or size < 20000):
        repl = {p: check.plain_links(v) for p, v in repl.items()}
        owner = {s: (g, check.plain_links(v)) for s, (g, v) in owner.items()}
        blob = d.rebuild(repl, tails=True)
    if len(blob) > size and t in FIT_ONLY:
        full, repl = repl, {}
        for p in sorted(full, key=lambda p: len(full[p]) - len(d.at(p))):
            repl[p] = full[p]
            if len(d.rebuild(repl, tails=True)) > size:
                del repl[p]
                hit -= 1
        blob = d.rebuild(repl, tails=True)
    if len(blob) > size:
        return None, overflow(t, (len(blob) - size + 1) // 2, owner)
    free = size - len(blob)
    blob += b"\0" * free
    d.verify(blob, repl)
    return blob, {"table": t, "done": hit, "total": total, "free": free}


def overflow(t, need, owner):
    ranked = sorted(owner, key=lambda s: len(owner[s][1]) - len(s) * 0.8, reverse=True)
    pick, room = {}, 0
    for s in ranked:
        pick[s] = owner[s]
        room += len(owner[s][1]) * 0.12
        if room > need * 1.3:
            break
    return {"table": t, "over": need, "pick": pick}


def shorten_batches(items):
    """Queue the most expanded strings for concise rewording."""
    by = defaultdict(list)
    for it in items:
        for s, (g, vi) in it["pick"].items():
            by[g].append((s, vi, it["table"], it["over"]))
    B = WORK / "batches"
    enc = lambda s: s.strip().replace("\r\n", "\n").replace("\n", "\\n")
    for g, rows in by.items():
        k = len(list(B.glob(f"{g}-s*.json")))
        chunks, cur, n = [], [], 0
        for r in rows:
            cur.append(r)
            n += len(r[0]) + 20
            if n > 50000:
                chunks.append(cur)
                cur, n = [], 0
        if cur:
            chunks.append(cur)
        for ch in chunks:
            name = f"{g}-s{k:03d}"
            k += 1
            save(B / f"{name}.json", [r[0] for r in ch])
            save(B / f"{name}.tables", [r[2] for r in ch])
            lines = ["# REWRITE each NOW line about 15% shorter while keeping the full meaning. "
                     "Output one line per entry; repeat NOW unchanged only if it cannot be shortened."]
            last = None
            for j, (s, vi, t, over) in enumerate(ch):
                if t != last:
                    lines.append(f"# {t}: whole file must save {over} chars")
                    last = t
                lines += [f"{j}\t{enc(s)}", f"   NOW: {enc(vi)}"]
            (B / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
            print(f"  shorten batch {name}: {len(ch)} lines")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", type=int)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    cfg = load(VI / "columns.json")
    out = OUT / f"p{a.phase}"
    if not a.only and out.exists():
        shutil.rmtree(out)
    tables, active = defaultdict(list), set()
    for g, spec in cfg["groups"].items():
        if spec["phase"] > a.phase:
            continue
        for t, cols in spec["tables"].items():
            tables[t].append((g, cols))
            if spec["phase"] == a.phase:
                active.add(t)
    ov, over, report = overrides(), [], []
    shared = shared_bundles()
    for t in sorted(active):
        if a.only and t not in a.only:
            continue
        if dat_rel(t) in shared:
            report.append({"table": t, "skipped": "stored in a shared bundle"})
            continue
        try:
            blob, info = pack_table(t, tables[t], ov.get(t, {}))
        except ValueError as e:
            if "schema" in str(e) or "unreferenced" in str(e):
                print("SKIP", e)
                report.append({"table": t, "skipped": str(e)})
                continue
            raise
        if blob is None:
            over.append(info)
            print(f"OVER {t}: {info['over']} chars")
            continue
        write(out, dat_rel(t), blob)
        report.append(info)
        print(f"{t:40} {info['done']}/{info['total']} free={info['free']}")
    if a.phase == 1 and not a.only:
        for t in cfg["keep_english_tables"]:
            write(out, dat_rel(t), (en_root() / dat_rel(t)).read_bytes())
        if not any(s == "Orb of Transmutation" for *_, s in Dat("BaseItemTypes").strings("Name")):
            raise ValueError("Orb of Transmutation missing")
    cmap, cgroup = {}, {}
    for g in cfg["csd"]:
        m = load(VI / f"{g}.json", {})
        cmap.update(m)
        cgroup.update(dict.fromkeys(m, g))
    cmap.update(ov.get("csd", {}))
    cmap = {k: v for k, v in cmap.items() if k != v}
    for k, v in cmap.items():
        err = check.errors(k, v, True)
        if err:
            raise ValueError(f"csd {err}: {k[:60]}")
    n = 0
    for g, spec in cfg["csd"].items():
        if spec["phase"] != a.phase:
            continue
        for rel in ex.csd_files(spec["files"]):
            if a.only and rel.rsplit("/", 1)[1] not in a.only:
                continue
            if rel in shared:
                report.append({"csd": rel, "skipped": "stored in a shared bundle"})
                continue
            c = Csd(rel)
            qs = [q for b in c.blocks if b.ids for q in b.quotes() if ex.csd_ok(rel, b, q)]
            hit = sum(q in cmap for q in qs)
            for q in MUST.get(rel, []):
                if q in qs and q not in cmap:
                    spot_fail(f"{rel}: missing translation for {q!r}")
            if not hit:
                continue
            try:
                blob, drop = c.pack(cmap)
            except OverflowError as e:
                over.append(overflow(rel, e.args[0], {q: (cgroup.get(q, g), cmap[q]) for q in qs if q in cmap}))
                print(f"OVER {rel}: {e.args[0]} chars")
                continue
            write(out, rel, blob)
            report.append({"csd": rel, "done": hit, "total": len(qs), "dropped": drop})
            n += 1
            if "specific" not in rel:
                print(f"{rel:60} {hit}/{len(qs)} dropped={drop}")
    print(f"csd files: {n}")
    print(f"skipped files: {sum('skipped' in r for r in report)}")
    save(WORK / f"report-p{a.phase}.json", {"files": report, "skipped": cfg["skipped"]}, indent=1)
    if over:
        shorten_batches(over)
        if not a.only:
            shutil.rmtree(out, ignore_errors=True)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "version.txt").write_text(en_root().name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
