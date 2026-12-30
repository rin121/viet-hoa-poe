# -*- coding: utf-8 -*-
"""Pack full Vietnamese strings into the original dat size so the game index stays unchanged."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rebuild_full_patch as r

ROOT = Path(__file__).resolve().parent.parent
BACKUP = ROOT / "backup-ggpk"
DST = ROOT / "data" / "ggpk-vi"


def align2(n: int) -> int:
    return n + (n & 1)


def pack_dat(src: Path, mapping: dict[str, str]) -> bytes:
    original = src.read_bytes()
    buf = bytearray(original)
    sep = buf.find(b"\xbb" * 8)
    if sep < 0:
        raise RuntimeError(f"no separator in {src.name}")
    pointers = r.index_pointers(buf, sep)

    jobs: list[tuple[int, str, str, list[int]]] = []
    for off, refs in pointers.items():
        pos = sep + off
        if pos < sep + 8 or pos + 1 >= len(buf):
            continue
        text = r.read_utf16(buf, pos)
        vi = mapping.get(text)
        if not vi or vi == text:
            continue
        live = [p for p in refs if 0 <= p <= len(buf) - 8 and r.read_utf16(buf, sep + off) == text]
        if not live:
            continue
        jobs.append((off, text, vi, live))

    free: list[list[int]] = []
    pending: list[tuple[int, str, str, list[int]]] = []
    for off, text, vi, refs in jobs:
        pos = sep + off
        old_bytes = (len(text) + 1) * 2
        new_raw = vi.encode("utf-16le") + b"\x00\x00"
        if len(new_raw) <= old_bytes:
            buf[pos : pos + len(new_raw)] = new_raw
            tail = pos + len(new_raw)
            end = pos + old_bytes
            if end - tail >= 4:
                free.append([tail, end])
        else:
            pending.append((off, text, vi, refs))

    pending.sort(key=lambda item: len(item[2]), reverse=True)
    moved = 0
    failed: list[str] = []
    for off, text, vi, refs in pending:
        need = align2(len(vi.encode("utf-16le")) + 2)
        slot = None
        for hole in free:
            start = align2(hole[0])
            if hole[1] - start >= need:
                slot = hole
                write_at = start
                break
        if slot is None:
            failed.append(text)
            continue
        raw = vi.encode("utf-16le") + b"\x00\x00"
        buf[write_at : write_at + len(raw)] = raw
        new_off = write_at - sep
        packed = struct.pack("<Q", new_off)
        for ref in refs:
            buf[ref : ref + 8] = packed
        slot[0] = write_at + need
        moved += 1

    if len(buf) != len(original):
        raise RuntimeError(f"{src.name} size changed")
    print(f"  {src.name}: moved {moved}, could not fit {len(failed)}")
    for text in failed[:8]:
        print("   FIT", text[:90])
    return bytes(buf)


def pad_file(blob: bytes, size: int) -> bytes:
    if len(blob) == size:
        return blob
    if len(blob) > size:
        raise RuntimeError(f"blob {len(blob)} > original {size}")
    pad = size - len(blob)
    if pad % 2:
        blob += b"\x00"
        pad -= 1
    return blob + (b"\x20\x00" * (pad // 2))


def main() -> int:
    mapping = r.load_mapping()
    DST.mkdir(parents=True, exist_ok=True)
    for name in r.DAT_FILES:
        src = BACKUP / name
        print("pack", name, flush=True)
        (DST / name).write_bytes(pack_dat(src, mapping))
    for name in r.CSD_FILES:
        src = BACKUP / name
        built = DST / name
        if not built.exists():
            print("missing built", name)
            continue
        padded = pad_file(built.read_bytes(), src.stat().st_size)
        built.write_bytes(padded)
        print(f"  {name}: padded to {len(padded)}")
    client = (DST / "Data_Balance_ClientStrings.datc64").read_bytes()
    r.verify_login(client)
    print("packed", DST)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
