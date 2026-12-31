"""Schema-driven reader/writer for .datc64 tables."""
from __future__ import annotations

import bisect
import json
import struct
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
VI = DATA / "vi"
WORK = DATA / "vi-work"
sys.path.insert(0, str(ROOT / "tools"))

SIZE = {"bool": 1, "i16": 2, "u16": 2, "i32": 4, "u32": 4, "f32": 4, "string": 8,
        "enumrow": 4, "foreignrow": 16, "row": 8, "array": 16}
SEP = b"\xbb" * 8


def en_root() -> Path:
    from restore_english_cdn import installed_patch
    return DATA / "ggpk-en" / installed_patch()


def load(path, default=None):
    path = Path(path)
    if default is not None and not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, obj, indent=0):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=indent), encoding="utf-8", newline="\n")
    tmp.replace(path)


@lru_cache(None)
def schema() -> dict:
    return {t["name"]: t for t in load(DATA / "schema.min.json")["tables"] if t.get("validFor", 0) & 2}


def elem(c):
    return SIZE[c["type"]] * (2 if c.get("interval") else 1)


def width(c):
    return 16 if c["array"] else elem(c)


def dat_rel(table: str) -> str:
    return f"data/balance/{table.lower()}.datc64"


class Dat:
    def __init__(self, table: str, buf: bytes | None = None):
        self.name = table
        self.buf = buf if buf is not None else (en_root() / dat_rel(table)).read_bytes()
        self.rows = struct.unpack_from("<I", self.buf)[0]
        self.cols = schema()[table]["columns"]
        self.rs = sum(width(c) for c in self.cols)
        self.sep = 4 + self.rows * self.rs
        if self.buf[self.sep:self.sep + 8] != SEP:
            raise ValueError(f"{table}: schema width {self.rs} does not match")
        self.off = []
        o = 0
        for c in self.cols:
            self.off.append(o)
            o += width(c)
        self._s: dict[int, str] = {}

    def col(self, name):
        if isinstance(name, int):
            return name
        for i, c in enumerate(self.cols):
            if c["name"] == name:
                return i
        raise KeyError(f"{self.name}.{name}")

    def has(self, name):
        return any(c["name"] == name for c in self.cols)

    def s(self, o: int) -> str:
        v = self._s.get(o)
        if v is None:
            p = q = self.sep + o
            b = self.buf
            while b[q] or b[q + 1]:
                q += 2
            v = self._s[o] = b[p:q].decode("utf-16le", "surrogatepass")
        return v

    def arr(self, row, c):
        return struct.unpack_from("<QQ", self.buf, 4 + row * self.rs + self.off[c])

    def slots(self, row, c) -> list[int]:
        """Absolute positions of string pointers for a cell."""
        base = 4 + row * self.rs + self.off[c]
        if not self.cols[c]["array"]:
            return [base]
        n, d = struct.unpack_from("<QQ", self.buf, base)
        return [self.sep + d + i * 8 for i in range(n)]

    def at(self, pos):
        return self.s(struct.unpack_from("<Q", self.buf, pos)[0])

    def get(self, row, c):
        c = self.col(c)
        col = self.cols[c]
        base = 4 + row * self.rs + self.off[c]
        if col["array"]:
            n, d = struct.unpack_from("<QQ", self.buf, base)
            w = elem(col)
            return [self._val(col, self.sep + d + i * w) for i in range(n)]
        return self._val(col, base)

    def _val(self, col, p):
        t = col["type"]
        b = self.buf
        if t == "string":
            return self.s(struct.unpack_from("<Q", b, p)[0])
        if t in ("foreignrow", "row"):
            v = struct.unpack_from("<Q", b, p)[0]
            return None if v > 10_000_000 else v
        fmt = {"bool": "<B", "i16": "<h", "u16": "<H", "i32": "<i", "u32": "<I", "f32": "<f", "enumrow": "<I"}.get(t)
        return struct.unpack_from(fmt, b, p)[0] if fmt else None

    def strings(self, c):
        c = self.col(c)
        for r in range(self.rows):
            for i, p in enumerate(self.slots(r, c)):
                yield r, i, p, self.at(p)

    def rebuild(self, repl: dict[int, str], tails=False) -> bytes:
        """Rebuild the variable section, replacing strings at the given pointer positions.

        The original layout is preserved: arrays and untouched strings keep their order and identity,
        and empty-array pointers are remapped. The client crashes when arrays are merged or moved.
        With tails=True a replaced string that is the suffix of another replaced string shares its bytes.
        """
        b, sep = self.buf, self.sep
        total = len(b) - sep
        enc = lambda s: s.encode("utf-16le", "surrogatepass")
        arrs: dict[int, int] = {}          # old offset -> length
        arr_ptrs: list[tuple[int, int]] = []  # (pointer position, old offset)
        str_ptrs: list[tuple[int, int]] = []
        for r in range(self.rows):
            for c, col in enumerate(self.cols):
                base = 4 + r * self.rs + self.off[c]
                if col["array"]:
                    n, d = struct.unpack_from("<QQ", b, base)
                    arr_ptrs.append((base + 8, d))
                    if n:
                        arrs[d] = max(arrs.get(d, 0), n * elem(col))
                        if col["type"] == "string":
                            str_ptrs += [(sep + d + i * 8, struct.unpack_from("<Q", b, sep + d + i * 8)[0])
                                         for i in range(n)]
                elif col["type"] == "string":
                    str_ptrs.append((base, struct.unpack_from("<Q", b, base)[0]))
        str_ptrs = list(dict(str_ptrs).items())

        # Merge overlapping original chunks into segments.
        chunks = dict(arrs)
        for o in {o for _, o in str_ptrs}:
            chunks[o] = max(chunks.get(o, 0), len(enc(self.s(o))) + 4)
        segs: list[list[int]] = []
        end = 8
        for o in sorted(chunks):
            if o > end:
                raise ValueError(f"{self.name}: {o - end} unreferenced bytes, refusing to rebuild")
            if o < end and segs:
                segs[-1][1] = max(segs[-1][1], o + chunks[o])
            else:
                segs.append([o, o + chunks[o]])
            end = max(end, o + chunks[o])
        if end < total:
            raise ValueError(f"{self.name}: {total - end} unreferenced bytes, refusing to rebuild")
        starts = [s for s, _ in segs]

        def seg_of(o):
            return bisect.bisect_right(starts, o) - 1

        keep = {seg_of(o) for o in arrs}
        keep |= {seg_of(o) for p, o in str_ptrs if p not in repl}
        # Each new string is stored once, in place of the first string it replaces.
        home: dict[str, int] = {}
        for p, o in str_ptrs:
            if p in repl:
                home.setdefault(repl[p], seg_of(o))
        inner: dict[str, tuple[str, int]] = {}
        if tails:
            prev = ""
            for s in sorted(home, key=lambda x: x[::-1], reverse=True):
                if s and prev.endswith(s):
                    inner[s] = (prev, len(enc(prev[:len(prev) - len(s)])))
                else:
                    prev = s
        placed: dict[int, list[str]] = {}
        for s, i in home.items():
            if s not in inner:
                placed.setdefault(i, []).append(s)

        out = bytearray(b[:sep + 8])
        moved, strs = [], {}
        for i, (s0, s1) in enumerate(segs):
            moved.append(len(out) - sep)
            if i in keep:
                out.extend(b[sep + s0:sep + s1])
            for s in placed.get(i, ()):
                strs[s] = len(out) - sep
                out.extend(enc(s) + b"\0\0\0\0")
        for s, (host, k) in inner.items():
            strs[s] = strs[host] + k

        def remap(o):
            if o >= total:
                return len(out) - sep + (o - total)
            if o < 8 or not segs:
                return o
            i = seg_of(o)
            return moved[i] + (o - segs[i][0] if i in keep else 0)

        for p, o in arr_ptrs:
            struct.pack_into("<Q", out, p, remap(o))
        for p, o in str_ptrs:
            q = p if p < sep else sep + remap(p - sep)
            struct.pack_into("<Q", out, q, strs[repl[p]] if p in repl else remap(o))
        return bytes(out)

    def verify(self, new: bytes, repl: dict[int, str]):
        o = Dat(self.name, new)
        assert o.rows == self.rows
        for c, col in enumerate(self.cols):
            for r in range(self.rows):
                base = 4 + r * self.rs + self.off[c]
                if col["type"] == "string":
                    want = [repl.get(p, self.at(p)) for p in self.slots(r, c)]
                    got = [o.at(p) for p in o.slots(r, c)]
                elif col["array"]:
                    n, d = self.arr(r, c)
                    n2, d2 = o.arr(r, c)
                    ln = n * elem(col)
                    want = self.buf[self.sep + d:self.sep + d + ln]
                    got = new[o.sep + d2:o.sep + d2 + n2 * elem(col)]
                else:
                    w = width(col)
                    want, got = self.buf[base:base + w], new[base:base + w]
                if want != got:
                    raise AssertionError(f"{self.name} row {r} col {c} mismatch")
