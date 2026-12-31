"""Validation of a single translation."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from functools import lru_cache

from dat import VI, Dat, load

PH = re.compile(r"\{\d*(?::[^{}]*)?\}")
ICON = re.compile(r"<<[^<>]*>>")
TAG = re.compile(r"(?<!<)<([A-Za-z][^<>]*)>(?!>)(\{*)")
BR = re.compile(r"\[([^\[\]|<>{}]+)(?:\|([^\[\]]*))?\]")
VI_CHARS = set("àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ")
EN_WORDS = set("the and with your you when while from that this have has are for which each enemies enemy damage "
               "increased reduced chance skills skill cannot will their them into upon after before during".split())
STRICT = ["Energy Shield", "Armour", "Evasion", "Strength", "Dexterity", "Intelligence", "Lightning", "Chaos",
          "Minion", "Projectile", "Ignite", "Freeze", "Bleeding", "Poison", "Resistance", "Critical Hit"]


@lru_cache(None)
def keys():
    d = Dat("KeywordPopups")
    return {d.get(r, 0) for r in range(d.rows)}


@lru_cache(None)
def glossary():
    return load(VI / "glossary.json")


@lru_cache(None)
def keep():
    return {n for v in load(VI / "keep_en.json").values() for n in v}


@lru_cache(None)
def keep_index():
    idx = {}
    for n in keep():
        w = re.findall(r"[\w'’-]+", n)
        if len(w) >= 2 and len(n) >= 8:
            idx.setdefault(w[0], []).append(n)
    for v in idx.values():
        v.sort(key=len, reverse=True)
    return idx


def names_in(s):
    idx, found = keep_index(), []
    for w in dict.fromkeys(re.findall(r"[\w'’-]+", s)):
        for n in idx.get(w, ()):
            if n in s and not any(n in f for f in found):
                found.append(n)
    return found


def plain(s):
    s = ICON.sub(" ", s)
    s = TAG.sub(" ", s)
    s = PH.sub(" ", s)
    return BR.sub(lambda m: m.group(2) if m.group(2) is not None else m.group(1), s)


def plain_links(s):
    return BR.sub(lambda m: m.group(2) if m.group(2) is not None else m.group(0), s)


def sig(s, csd):
    k = keys()
    br = Counter(m.group(1) for m in BR.finditer(s) if m.group(1) in k or m.group(2) is not None)
    out = {
        "placeholder": Counter(PH.findall(s)),
        "icon": Counter(ICON.findall(s)),
        "tag": Counter(m.group(0) for m in TAG.finditer(s)),
        "keyword": br,
    }
    if csd:
        out["@"] = s.count("@")
        out["\\n"] = s.count("\\n")
    return out


def errors(en, vi, csd=False):
    if not vi or not vi.strip():
        return ["empty"]
    if vi == en:
        return []
    e = []
    a, b = sig(en, csd), sig(vi, csd)
    # a bare [Key] outside KeywordPopups may still be written as [Key|text]
    for m in BR.finditer(en):
        if m.group(2) is None and m.group(1) not in keys() and a["keyword"][m.group(1)] < b["keyword"][m.group(1)]:
            a["keyword"][m.group(1)] += 1
    for k in a:
        if a[k] != b[k]:
            e.append(f"{k} mismatch: {a[k]} != {b[k]}")
    if csd and ('"' in vi or "\n" in vi or "\r" in vi):
        e.append('quote/newline in csd')
    if not csd and "\\n" in vi and "\\n" not in en:
        e.append("literal \\n")
    if any(m.group(0).endswith("{") for m in TAG.finditer(en)):
        for ch in "{}":
            if en.count(ch) != vi.count(ch):
                e.append(f"brace count {ch}")
                break
    for ch in "[]":
        if en.count(ch) != vi.count(ch) and a["keyword"]:
            e.append(f"bracket count {ch}")
            break
    bad = {c for c in vi if ord(c) > 127 and c.lower() not in VI_CHARS and c not in en and c not in "–—…‘’“”•"}
    if bad:
        e.append("odd chars " + "".join(sorted(bad)))
    return e


def warnings(en, vi):
    if vi == en:
        return [] if en.strip() in keep() or len(plain(en).split()) < 4 else ["untranslated"]
    w = []
    p = plain(vi)
    for n in names_in(en):
        p = p.replace(n, " ")
    left = [x for x in re.findall(r"[A-Za-z]+", p) if x.lower() in EN_WORDS]
    if len(left) >= 2:
        w.append("english left: " + " ".join(left[:5]))
    le, lv = len(plain(en)), len(plain(vi))
    if le > 30 and (lv < le * 0.5 or lv > le * 1.8):
        w.append(f"length ratio {lv / le:.2f}")
    pe = plain(en).lower()
    for t in STRICT:
        if t.lower() in pe and glossary()[t].lower() not in vi.lower():
            w.append(f"term {t}->{glossary()[t]}")
    return w


def norm(vi):
    return unicodedata.normalize("NFC", vi)
