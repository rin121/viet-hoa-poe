# -*- coding: utf-8 -*-
"""Rebuild dat files with full translations, then fit them back to the original size."""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rebuild_full_patch as r

ROOT = Path(__file__).resolve().parent.parent
BACKUP = ROOT / "backup-ggpk"
DST = ROOT / "data" / "ggpk-vi"
SCHEMA_PATH = ROOT / "data" / "schema.min.json"

SHORTEN = (
    (" không thể ", " không "),
    (" của bạn", ""),
    (" của mình", ""),
    (" những ", " "),
    (" các ", " "),
    (" một ", " "),
    (" đang ", " "),
    (" được ", " "),
    (" rằng ", " "),
    (" để có thể ", " để "),
    (" ở trong ", " trong "),
    ("  ", " "),
)

TYPE_SIZE = {
    "bool": 1,
    "i16": 2,
    "u16": 2,
    "i32": 4,
    "u32": 4,
    "f32": 4,
    "string": 8,
    "enumrow": 4,
    "foreignrow": 16,
    "row": 8,
    "array": 16,
}

_SCHEMA = None


def schema_tables() -> dict:
    global _SCHEMA
    if _SCHEMA is None:
        raw = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        _SCHEMA = {
            table["name"]: table
            for table in raw["tables"]
            if table.get("validFor", 0) & 2
        }
    return _SCHEMA


def table_name(src: Path) -> str:
    name = src.name
    if name.startswith("Data_Balance_"):
        name = name[len("Data_Balance_") :]
    if name.endswith(".datc64"):
        name = name[: -len(".datc64")]
    return name


def column_width(column: dict) -> int:
    width = 16 if column["array"] else TYPE_SIZE[column["type"]]
    if column.get("interval"):
        width *= 2
    return width


def collect_refs(buf: bytes, sep: int, src: Path) -> tuple[dict[int, list[int]], set[int]]:
    """Return data-offset -> ref positions, plus the offsets that are strings."""
    table = schema_tables().get(table_name(src))
    if table is None:
        raise RuntimeError(f"no schema for {src.name}")
    rows = int.from_bytes(buf[:4], "little")
    row_size = (sep - 4) // rows
    columns = []
    offset = 0
    for column in table["columns"]:
        columns.append((offset, column))
        offset += column_width(column)
    if offset != row_size:
        raise RuntimeError(f"{src.name} schema width {offset} != row {row_size}")

    pointers: dict[int, list[int]] = {}
    string_offsets: set[int] = set()
    limit = len(buf) - sep

    def add(ref: int, value: int, is_string: bool) -> None:
        if not (8 <= value < limit):
            return
        pointers.setdefault(value, []).append(ref)
        if is_string:
            string_offsets.add(value)

    for row in range(rows):
        base = 4 + row * row_size
        for field, column in columns:
            if column["array"]:
                count = struct.unpack_from("<Q", buf, base + field)[0]
                data_off = struct.unpack_from("<Q", buf, base + field + 8)[0]
                add(base + field + 8, data_off, False)
                if column["type"] == "string" and count and 8 <= data_off < limit:
                    for index in range(count):
                        ref = sep + data_off + index * 8
                        if ref + 8 > len(buf):
                            break
                        value = struct.unpack_from("<Q", buf, ref)[0]
                        add(ref, value, True)
            elif column["type"] == "string":
                value = struct.unpack_from("<Q", buf, base + field)[0]
                add(base + field, value, True)
    return pointers, string_offsets


def compact_dat(src: Path, mapping: dict[str, str]) -> bytes:
    buf = src.read_bytes()
    sep = buf.find(b"\xbb" * 8)
    if sep < 0:
        raise RuntimeError(src.name)
    pointers, string_offsets = collect_refs(buf, sep, src)
    targets = sorted(off for off in pointers if sep + off < len(buf))
    if not targets or targets[0] > 8:
        targets = [8] + targets
    data_end = len(buf) - sep
    pieces: list[tuple[int, bytes]] = []
    for i, off in enumerate(targets):
        nxt = targets[i + 1] if i + 1 < len(targets) else data_end
        if nxt <= off:
            continue
        payload = buf[sep + off : sep + nxt]
        if off in string_offsets:
            text = r.read_utf16(buf, sep + off)
            vi = mapping.get(text)
            try:
                prefix = text.encode("utf-16le") + b"\x00\x00"
            except UnicodeEncodeError:
                pieces.append((off, payload))
                continue
            if vi and vi != text and payload.startswith(prefix):
                payload = vi.encode("utf-16le") + b"\x00\x00" + payload[len(prefix) :]
        pieces.append((off, payload))

    out = bytearray(buf[: sep + 8])
    new_off: dict[int, int] = {}
    payload_at: dict[int, int] = {}
    cursor = 8
    for off, payload in pieces:
        new_off[off] = cursor
        payload_at[off] = len(out)
        out.extend(payload)
        cursor += len(payload)

    starts = [off for off, _payload in pieces]
    for off, refs in pointers.items():
        new = new_off.get(off)
        if new is None:
            continue
        packed = struct.pack("<Q", new)
        for ref in refs:
            if ref < sep:
                if ref + 8 <= sep and struct.unpack_from("<Q", buf, ref)[0] == off:
                    out[ref : ref + 8] = packed
                continue
            owner = None
            for start in starts:
                if start <= ref - sep:
                    owner = start
                else:
                    break
            if owner is None or owner not in payload_at:
                continue
            new_ref = payload_at[owner] + ((ref - sep) - owner)
            if new_ref + 8 <= len(out) and struct.unpack_from("<Q", buf, ref)[0] == off:
                out[new_ref : new_ref + 8] = packed
    return bytes(out)


def shorten_mapping(mapping: dict[str, str], keys: set[str], step: int) -> int:
    changed = 0
    for key in keys:
        vi = mapping.get(key)
        if not vi:
            continue
        new = vi
        for a, b in SHORTEN:
            new = new.replace(a, b)
        new = " ".join(new.split())
        if new and new != vi:
            mapping[key] = new
            changed += 1
    return changed


def fit_dat(src: Path, mapping: dict[str, str]) -> bytes:
    original = src.stat().st_size
    blob = compact_dat(src, mapping)
    keys = set()
    buf = src.read_bytes()
    sep = buf.find(b"\xbb" * 8)
    _pointers, string_offsets = collect_refs(buf, sep, src)
    for off in string_offsets:
        text = r.read_utf16(buf, sep + off)
        if text in mapping:
            keys.add(text)
    step = 0
    while len(blob) > original and step < 12:
        step += 1
        changed = shorten_mapping(mapping, keys, step * 4)
        blob = compact_dat(src, mapping)
        print(f"  {src.name}: shorten pass {step}, changed {changed}, size {len(blob)} / {original}")
        if changed == 0:
            break
    guard = 0
    while len(blob) > original and guard < 40:
        guard += 1
        overflow = len(blob) - original
        ranked = sorted(
            (k for k in keys if mapping.get(k) and len(mapping[k]) > max(8, len(k))),
            key=lambda k: len(mapping[k]) - len(k),
            reverse=True,
        )
        changed = 0
        saved = 0
        for key in ranked:
            vi = mapping[key]
            budget = max(len(key), len(vi) - max(6, overflow // 2))
            cut = vi[:budget].rstrip(" ,;:")
            if " " in cut:
                cut = cut.rsplit(" ", 1)[0]
            if len(cut) >= 8 and len(cut) < len(vi):
                mapping[key] = cut
                saved += (len(vi) - len(cut)) * 2
                changed += 1
            if saved >= overflow:
                break
        blob = compact_dat(src, mapping)
        print(f"  {src.name}: budget pass {guard}, changed {changed}, size {len(blob)} / {original}")
        if changed == 0:
            break
    if len(blob) > original:
        raise RuntimeError(f"{src.name} still {len(blob)} > {original}")
    if len(blob) < original:
        blob += b"\x00" * (original - len(blob))
    print(f"  {src.name}: fitted {len(blob)}")
    return blob


def pad_file(blob: bytes, size: int) -> bytes:
    if len(blob) > size:
        raise RuntimeError(f"{len(blob)} > {size}")
    if len(blob) < size:
        blob += b"\x00" * (size - len(blob))
    return blob


def pad_csd(blob: bytes, size: int) -> bytes:
    """CSD parser rejects trailing UTF-16 nulls, so pad with line breaks."""
    if len(blob) > size:
        raise RuntimeError(f"{len(blob)} > {size}")
    need = size - len(blob)
    if need % 2:
        raise RuntimeError(f"odd CSD pad {need}")
    blob += b"\r\x00\n\x00" * (need // 4)
    if need % 4:
        blob += b" \x00"
    if len(blob) != size:
        raise RuntimeError(f"CSD pad {len(blob)} != {size}")
    return blob


def main() -> int:
    mapping = r.load_mapping()
    DST.mkdir(parents=True, exist_ok=True)
    for name in r.DAT_FILES:
        built = DST / name
        if built.exists():
            print("fit", name, "keep rebuild size", built.stat().st_size, flush=True)
            continue
        src = BACKUP / name
        print("fit", name, flush=True)
        (DST / name).write_bytes(fit_dat(src, mapping))
    for name in r.CSD_FILES:
        built_path = DST / name
        if built_path.exists():
            print(f"  {name}: keep rebuild {built_path.stat().st_size}")
            continue
        src = BACKUP / name
        built = r.rebuild_csd(src, mapping)
        built_path.write_bytes(pad_csd(built, src.stat().st_size))
        print(f"  {name}: {src.stat().st_size}")
    r.verify_login((DST / "Data_Balance_ClientStrings.datc64").read_bytes())
    print("fitted", DST)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
