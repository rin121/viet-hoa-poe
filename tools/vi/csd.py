"""Parser/writer for .csd stat description files."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from dat import en_root

LINE = re.compile(r'^([^"]*)"([^"]*)"([^"]*)$')
LANG = re.compile(r'^\s*lang "([^"]+)"\s*$')
DROP_ORDER = ["Turkish", "German", "French", "Spanish", "Portuguese", "Russian", "Thai", "Korean", "Japanese"]


@dataclass
class Block:
    ids: list[str] = field(default_factory=list)
    head: list[str] = field(default_factory=list)
    langs: dict[str, list[str]] = field(default_factory=dict)

    def quotes(self, lang=None):
        out = []
        for l in (self.head if lang is None else self.langs.get(lang, [])):
            m = LINE.match(l)
            if m and not l.lstrip().startswith(("include", "lang")):
                out.append(m.group(2))
        return out


class Csd:
    def __init__(self, rel: str, raw: bytes | None = None):
        self.rel = rel
        self.raw = raw if raw is not None else (en_root() / rel).read_bytes()
        text = self.raw.decode("utf-16le")
        self.bom = "\ufeff" if text.startswith("\ufeff") else ""
        self.nl = "\r\n" if "\r\n" in text else "\n"
        self.blocks: list[Block] = [Block()]
        cur = self.blocks[0].head
        want_ids = False
        for l in text[len(self.bom):].split(self.nl):
            s = l.strip()
            if s == "description":
                self.blocks.append(Block(head=[l]))
                cur = self.blocks[-1].head
                want_ids = True
                continue
            if s.startswith(("no_description", "include", "no_identifiers")):
                self.blocks.append(Block(head=[l]))
                cur = self.blocks[-1].head
                want_ids = False
                continue
            if want_ids and s:
                self.blocks[-1].ids = s.split()[1:]
                want_ids = False
            m = LANG.match(l)
            if m:
                cur = self.blocks[-1].langs.setdefault(m.group(1), [])
            cur.append(l)

    def render(self, mapping: dict[str, str], drop=(), compact=False) -> bytes:
        out = []
        for b in self.blocks:
            for l in b.head:
                m = LINE.match(l)
                if m and b.ids and m.group(2) in mapping:
                    l = f'{m.group(1)}"{mapping[m.group(2)]}"{m.group(3)}'
                if compact:
                    if not l.strip():
                        continue
                    l = l.strip()
                out.append(l)
            for name, ls in b.langs.items():
                if name in drop:
                    # keep trailing blank lines so block separation survives
                    out.extend(l for l in ls if not l.strip())
                else:
                    out.extend(ls)
        return (self.bom + self.nl.join(out)).encode("utf-16le")

    def pack(self, mapping: dict[str, str]) -> tuple[bytes, list[str]]:
        size = len(self.raw)
        drop: list[str] = []
        blob = self.render(mapping)
        present = {l for b in self.blocks for l in b.langs}
        for lang in [l for l in DROP_ORDER if l in present]:
            if len(blob) <= size:
                break
            drop.append(lang)
            blob = self.render(mapping, drop)
        if len(blob) > size:
            blob = self.render(mapping, drop, compact=True)
        if len(blob) > size:
            raise OverflowError((len(blob) - size) // 2)
        need = (size - len(blob)) // 2
        # same padding the previous packer used safely in game
        pad = " " * need
        blob += pad.encode("utf-16le")
        assert len(blob) == size and "\0" not in blob.decode("utf-16le")
        new = Csd(self.rel, blob)
        assert len(new.blocks) == len(self.blocks)
        for a, b in zip(self.blocks, new.blocks):
            assert a.ids == b.ids
            assert [mapping.get(q, q) for q in a.quotes()] == b.quotes()
            assert [LINE.sub(r'\1""\3', l).strip() for l in a.head if l.strip()] == \
                   [LINE.sub(r'\1""\3', l).strip() for l in b.head if l.strip()]
        return blob, drop



def all_csd() -> list[str]:
    root = en_root()
    return sorted(p.relative_to(root).as_posix() for p in (root / "data/statdescriptions").rglob("*.csd"))
