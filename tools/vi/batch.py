"""Split pending strings into batches and merge translated batches back.

  batch.py make <group> [chars]     create batches for untranslated strings
  batch.py check <batch>            validate one batch output
  batch.py merge [group...]         merge valid lines into data/vi/<group>.json
  batch.py status
"""
from __future__ import annotations

import re
import sys

import check
from dat import VI, WORK, load, save

B = WORK / "batches"
CSD_GROUPS = {"stats", "skillstats", "stats2"}
REUSE = {"stats", "skillstats", "stats2", "ui", "currency", "skills", "buffs", "world", "endgame", "misc", "keywords"}
NUM = re.compile(r"(?<![\w{:|])\d+(?:\.\d+)?(?![\w}])")
PROTECT = re.compile(r"(\{\d*(?::[^{}]*)?\}|<<[^<>]*>>|<[^<>]*>|\[[^\[\]|]*\|?)")


def store(g):
    return load(VI / f"{g}.json", {})


def groups():
    c = load(VI / "columns.json")
    return list(c["groups"]) + list(c["csd"])


def enc(s, csd):
    return s if csd else s.replace("\r\n", "\n").replace("\n", "\\n")


def dec(en, vi, csd):
    vi = check.norm(vi.strip())
    if vi == "=":
        return en
    if csd:
        vi = vi.replace('"', "''")
    else:
        vi = vi.replace("\\n", "\r\n" if "\r\n" in en else "\n")
    lead = en[:len(en) - len(en.lstrip())]
    trail = en[len(en.rstrip()):]
    return lead + vi + trail


def template(s):
    """Replace standalone numbers outside markup so near-duplicates are translated once."""
    nums = []

    def f(m):
        nums.append(m.group(0))
        return f"§{len(nums) - 1}§"
    parts = PROTECT.split(s)
    return "".join(p if i % 2 else NUM.sub(f, p) for i, p in enumerate(parts)), nums


def fill(t, nums):
    for i, n in enumerate(nums):
        t = t.replace(f"§{i}§", n)
    return t


def shared(g):
    if g not in REUSE:
        return {}
    fam = CSD_GROUPS if g in CSD_GROUPS else REUSE - CSD_GROUPS
    out = {}
    for o in fam - {g}:
        out.update(store(o))
    return out


def pending(g):
    src, done = load(WORK / "src" / f"{g}.json"), store(g)
    sh = shared(g)
    keep = check.keep()
    for en in src:
        if en in done:
            continue
        if en in sh:
            done[en] = sh[en]
        elif en.strip() in keep and g not in ("ui", "keywords") and " " in en.strip():
            done[en] = en
    save(VI / f"{g}.json", done)
    return {k: v for k, v in src.items() if k not in done}


PAIRS = [("increased", "reduced", "tăng", "giảm"), ("more", "less", "gia tăng", "suy giảm")]


def opposite(en):
    """For 'X% reduced ...' return ('X% increased ...', pair) so the pair is translated once."""
    for up, down, vu, vd in PAIRS:
        if len(re.findall(rf"\b{down}\b", en)) == 1 and f"% {down} " in en and not re.search(rf"\b{up}\b", en, re.I):
            return re.sub(rf"\b{down}\b", up, en), (vu, vd)
    return None


def derive(en, done):
    o = opposite(en)
    if not o or o[0] not in done:
        return None
    src, (vu, vd) = o
    vi = done[src]
    if vi == src:
        return en
    hits = list(re.finditer(rf"(?:(?<!\w)|(?<=\\n)){vu}(?!\w)", vi, re.I))
    if len(hits) != 1 or re.search(r"giảm", vi, re.I) or (vu == "tăng" and re.search(r"gia tăng", vi, re.I)):
        return None
    w = hits[0].group(0)
    new = vd[0].upper() + vd[1:] if w[0].isupper() else vd
    return vi[:hits[0].start()] + new + vi[hits[0].end():]


def make(g, size=30000, pair=True):
    csd = g in CSD_GROUPS
    todo = pending(g)
    B.mkdir(parents=True, exist_ok=True)
    for old in B.glob(f"{g}-*.*"):
        old.unlink()
    reps, tmpl = [], {}
    for en in todo:
        if csd and pair:
            o = opposite(en)
            if o and o[0] in todo:
                continue
        if g in REUSE:
            t, nums = template(en)
            if nums:
                if t in tmpl:
                    continue
                tmpl[t] = en
        reps.append(en)
    chunks, cur, n = [], [], 0
    for en in reps:
        cur.append(en)
        n += len(en) + 20
        if n >= size:
            chunks.append(cur)
            cur, n = [], 0
    if cur:
        chunks.append(cur)
    for i, ch in enumerate(chunks):
        name = f"{g}-{i:03d}"
        save(B / f"{name}.json", ch)
        lines, last = [], None
        for j, en in enumerate(ch):
            ctx, _, ref = todo[en].partition(" || ")
            if g in ("story", "barks"):
                who, _, a = ctx.split("|")
                ctx = f"{who.split('_')[0]} ({a[2:]})"
            else:
                ctx = ctx[:60]
            if csd:
                ctx = ctx.split(":")[0]
            if ctx != last and ctx != en and not ctx.endswith(": " + en):
                lines.append(f"# {ctx}")
                last = ctx
            lines.append(f"{j}\t{enc(en.strip(), csd)}")
            hint = check.names_in(check.plain(en))
            if hint:
                lines.append("   KEEP: " + "; ".join(hint))
            if ref and len(en) < 25:
                lines.append(f"   FR: {ref}")
        (B / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{g}: {len(todo)} pending, {len(reps)} unique, {len(chunks)} batches")


def read_out(name):
    res = {}
    for f in sorted(B.glob(f"{name}.out*")):
        raw = f.read_bytes()
        txt = raw.decode("utf-16le" if raw[1:2] == b"\0" else "utf-8-sig")
        for l in txt.splitlines():
            m = re.match(r"\s*(\d+)(?:\t|\s*[|:]\s*|\s{1,})(.*)$", l)
            if m:
                res[int(m.group(1))] = m.group(2)
    return res


def evaluate(name):
    g = name.rsplit("-", 1)[0]
    csd = g in CSD_GROUPS
    items, out = load(B / f"{name}.json"), read_out(name)
    good, bad, warn = {}, [], []
    for j, en in enumerate(items):
        if j not in out:
            bad.append(f"{j}: missing")
            continue
        vi = dec(en, out[j], csd)
        e = check.errors(en, vi, csd)
        if e and "-s" in name and "[" not in vi:
            e = check.errors(check.BR.sub(lambda m: m.group(2) or m.group(1), en), vi, csd)
        if e:
            bad.append(f"{j}: {'; '.join(e)}")
            continue
        good[en] = vi
        w = check.warnings(en, vi)
        if w:
            warn.append(f"{j}: {'; '.join(w)}")
    return g, good, bad, warn


def merge(gs):
    for g in gs:
        if g == "cosmetics":
            import cosmetics
            cosmetics.merge()
        done = store(g)
        n = nb = 0
        for f in sorted(B.glob(f"{g}-*.json")):
            if g == "cosmetics" and not f.with_suffix(".tables").exists():
                continue
            _, good, bad, _ = evaluate(f.stem)
            n += len(good)
            nb += len(bad)
            side = f.with_suffix(".tables")
            if side.exists():
                # concise rewrites apply only to the table that ran out of space
                ov = load(VI / "overrides.json", {})
                out = read_out(f.stem)
                for j, (en, t) in enumerate(zip(load(f), load(side))):
                    if en in good and j in out:
                        ov.setdefault("csd" if g in CSD_GROUPS else t, {})[en] = dec(en, out[j], g in CSD_GROUPS)
                save(VI / "overrides.json", ov, indent=1)
                continue
            done.update(good)
        if g in REUSE:
            tm = {}
            for en, vi in done.items():
                t, nums = template(en)
                if nums:
                    tv, vn = template(vi)
                    if sorted(vn) == sorted(nums):
                        # map positions back to source order
                        pool = list(enumerate(nums))
                        order = []
                        for x in vn:
                            k = next(i for i, (idx, y) in enumerate(pool) if y == x)
                            order.append(pool.pop(k)[0])
                        tm[t] = re.sub(r"§(\d+)§", lambda m: f"§{order[int(m.group(1))]}§", tv)
            for en in load(WORK / "src" / f"{g}.json"):
                if en not in done:
                    t, nums = template(en)
                    if nums and t in tm:
                        done[en] = fill(tm[t], nums)
        if g in CSD_GROUPS:
            for en in load(WORK / "src" / f"{g}.json"):
                if en not in done:
                    v = derive(en, done)
                    if v:
                        done[en] = v
        done.update(load(VI / "fixes.json", {}).get(g, {}))
        save(VI / f"{g}.json", done)
        print(f"{g}: merged {n}, invalid/missing {nb}, total {len(done)}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cmd, *a = sys.argv[1:]
    if cmd == "make":
        make(a[0], int(a[1]) if len(a) > 1 else 30000, pair="nopair" not in a)
    elif cmd == "check":
        for name in a:
            g, good, bad, warn = evaluate(name)
            le = sum(map(len, good)) or 1
            print(f"{name}: ok {len(good)}, errors {len(bad)}, warnings {len(warn)}, ratio {sum(map(len, good.values())) / le:.2f}")
            print("\n".join(bad[:60]))
            print("\n".join(warn[:40]))
    elif cmd == "merge":
        merge(a or groups())
    elif cmd == "next":
        for line in (WORK / "queue.txt").read_text().split():
            try:
                (B / f"{line}.claim").open("x").close()
            except FileExistsError:
                continue
            print(line)
            return
        print("NONE")
    elif cmd == "status":
        for g in groups():
            src, done = load(WORK / "src" / f"{g}.json"), store(g)
            print(f"{g:12} {sum(k in done for k in src):6}/{len(src)}")


if __name__ == "__main__":
    main()
