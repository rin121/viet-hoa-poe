# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_vi_patch import collect_utf16_strings
from translate_game_text import argos_translate_raw, load_cache, save_cache

MARKUP = re.compile(r"(\[[^\[\]]+\]|<<[^>]+>>|\{[^{}]+\})")
LATIN = re.compile(r"[A-Za-z]")

DISPLAY = {
    "Normal": "Thường",
    "Magic": "Phép",
    "Rare": "Hiếm",
    "Unique": "Độc nhất",
    "quality": "chất lượng",
    "Quality": "Chất lượng",
    "Corrupted": "Đã tha hóa",
    "Corruption": "Tha hóa",
    "Armour": "Giáp",
    "Energy Shield": "Khiên năng lượng",
    "Evasion": "Né tránh",
    "Attribute": "Thuộc tính",
    "Caster": "Phép thuật",
    "Attack": "Tấn công",
    "Spell": "Kỹ năng phép",
    "Minion": "Đệ tử",
    "Physical": "Vật lý",
    "Fire": "Lửa",
    "Cold": "Băng",
    "Lightning": "Sét",
    "Chaos": "Hỗn loạn",
    "Low Life": "Máu thấp",
    "Support Gem": "Ngọc hỗ trợ",
    "Martial Weapon": "Vũ khí cận chiến",
    "martial weapon": "vũ khí cận chiến",
    "Tablet": "Phiến đá",
    "Waystone": "Đá dẫn đường",
    "Jewel": "Ngọc",
    "Quiver": "Ống tên",
    "Augment": "Cường hóa",
    "Rarity": "Độ hiếm",
}

ORB_NAMES = {
    "Chaos Orb": "Quả cầu Hỗn loạn",
    "Greater Chaos Orb": "Quả cầu Hỗn loạn lớn",
    "Perfect Chaos Orb": "Quả cầu Hỗn loạn hoàn hảo",
    "Orb of Alchemy": "Quả cầu Giả kim",
    "Orb of Chance": "Quả cầu May rủi",
    "Orb of Regret": "Quả cầu Hối tiếc",
    "Orb of Unmaking": "Quả cầu Giải tạo",
    "Orb of Transmutation": "Quả cầu Biến hình",
    "Greater Orb of Transmutation": "Quả cầu Biến hình lớn",
    "Perfect Orb of Transmutation": "Quả cầu Biến hình hoàn hảo",
    "Orb of Alteration": "Quả cầu Biến đổi",
    "Orb of Scouring": "Quả cầu Tẩy rửa",
    "Exalted Orb": "Quả cầu Thăng hoa",
    "Greater Exalted Orb": "Quả cầu Thăng hoa lớn",
    "Perfect Exalted Orb": "Quả cầu Thăng hoa hoàn hảo",
    "Regal Orb": "Quả cầu Vương giả",
    "Greater Regal Orb": "Quả cầu Vương giả lớn",
    "Perfect Regal Orb": "Quả cầu Vương giả hoàn hảo",
    "Orb of Augmentation": "Quả cầu Cường hóa",
    "Greater Orb of Augmentation": "Quả cầu Cường hóa lớn",
    "Perfect Orb of Augmentation": "Quả cầu Cường hóa hoàn hảo",
    "Chromatic Orb": "Quả cầu Sắc màu",
    "Orb of Fusing": "Quả cầu Kết nối",
    "Lesser Jeweller's Orb": "Quả cầu Thợ kim hoàn nhỏ",
    "Greater Jeweller's Orb": "Quả cầu Thợ kim hoàn lớn",
    "Perfect Jeweller's Orb": "Quả cầu Thợ kim hoàn hoàn hảo",
    "Artificer's Orb": "Quả cầu Thợ thủ công",
    "Divine Orb": "Quả cầu Thần thánh",
    "Blessed Orb": "Quả cầu Ban phước",
    "Sacred Orb": "Quả cầu Thánh",
    "Eternal Orb": "Quả cầu Vĩnh cửu",
    "Vaal Orb": "Quả cầu Vaal",
    "Architect's Orb": "Quả cầu Kiến trúc sư",
    "Vaal Cultivation Orb": "Quả cầu Nuôi dưỡng Vaal",
    "Orb of Annulment": "Quả cầu Hủy thuộc tính",
    "Orb of Binding": "Quả cầu Liên kết",
    "Orb of Horizons": "Quả cầu Chân trời",
    "Ancient Orb": "Quả cầu Cổ đại",
    "Engineer's Orb": "Quả cầu Kỹ sư",
    "Harbinger's Orb": "Quả cầu Báo hiệu",
    "Fracturing Orb": "Quả cầu Phân tách",
    "Mirror of Kalandra": "Gương Kalandra",
    "Scroll of Wisdom": "Cuộn giấy Thông thái",
    "Orb of Extraction": "Quả cầu Chiết xuất",
}

EXACT = {
    "Upgrades a [ItemRarity|Normal] item to a [ItemRarity|Magic] item with 1 modifier":
        "Nâng [ItemRarity|Thường] thành [ItemRarity|Phép] với 1 thuộc tính",
    "Upgrades a [ItemRarity|Magic] item to a [ItemRarity|Rare] item, adding 1 modifier":
        "Nâng [ItemRarity|Phép] thành [ItemRarity|Hiếm], thêm 1 thuộc tính",
    "Upgrades a [ItemRarity|Magic] item to a [ItemRarity|Rare] item, adding a guaranteed modifier":
        "Nâng [ItemRarity|Phép] thành [ItemRarity|Hiếm], thêm một thuộc tính chắc chắn",
    "Upgrades a [ItemRarity|Normal] or [ItemRarity|Magic] item to a [ItemRarity|Rare] item with 4 random modifiers":
        "Nâng [ItemRarity|Thường] hoặc [ItemRarity|Phép] thành [ItemRarity|Hiếm] với 4 thuộc tính ngẫu nhiên",
    "Augments a [ItemRarity|Magic] item with a new random modifier":
        "Cường hóa [ItemRarity|Phép] bằng một thuộc tính ngẫu nhiên mới",
    "Augments a [ItemRarity|Rare] item with a new random modifier":
        "Cường hóa [ItemRarity|Hiếm] bằng một thuộc tính ngẫu nhiên mới",
    "Removes all modifiers from an item": "Gỡ mọi thuộc tính khỏi vật phẩm",
    "Unpredictably either upgrades a [ItemRarity|Normal] item to [ItemRarity|Unique] rarity or destroys it":
        "Ngẫu nhiên nâng [ItemRarity|Thường] lên [ItemRarity|Độc nhất] hoặc phá hủy vật phẩm",
    "Stack Size": "Cỡ chồng",
    "Total": "Tổng số",
    "Unstack": "Tách chồng",
    "Shift click to unstack.": "Giữ Shift và bấm để tách chồng.",
    "Right click this item then left click a normal item to apply it.":
        "Bấm phải vật phẩm này, rồi bấm trái một vật thường để dùng.",
    "Right click this item then left click a magic item to apply it.":
        "Bấm phải vật phẩm này, rồi bấm trái một vật phép để dùng.",
    "Right click this item then left click a Magic item to apply it.":
        "Bấm phải vật phẩm này, rồi bấm trái một vật phép để dùng.",
    "Right click this item then left click a rare item to apply it.":
        "Bấm phải vật phẩm này, rồi bấm trái một vật hiếm để dùng.",
    "Right click this item then left click a Rare item to apply it.":
        "Bấm phải vật phẩm này, rồi bấm trái một vật hiếm để dùng.",
    "Right click this item then left click an item to apply it.":
        "Bấm phải vật phẩm này, rồi bấm trái một vật phẩm để dùng.",
    "Right click this item then left click an Endgame World Area affected by at least 100% [Delirious|Deliriousness] to apply it.":
        "Bấm phải vật phẩm này, rồi bấm trái một khu vực cuối game có ít nhất 100% [Delirious|Mê sảng] để dùng.",
    "Right click this item then left click on an item containing socketed [Augment|Augments] to apply it.":
        "Bấm phải vật phẩm này, rồi bấm trái một vật phẩm đang gắn [Augment|Cường hóa] để dùng.",
}

RIGHT_CLICK = re.compile(
    r"^Right click this item then left click (.+?) to apply it\.(.*)$",
    re.I | re.S,
)
XBOX_USE = re.compile(
    r"^<<xbox_button_x>> to use, then <<xbox_button_a>> (.+?) to apply it\.(.*)$",
    re.I | re.S,
)
STACK = re.compile(
    r"^A stack of (\d+) (shards|fragments) becomes an? (.+?)(\.?)$",
    re.I,
)


def load_json(path: Path) -> dict[str, str]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in raw.items() if isinstance(k, str) and isinstance(v, str)}


def save_json(path: Path, data: dict[str, str]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def translate_display(text: str, cache: dict[str, str]) -> str:
    if text in DISPLAY:
        return DISPLAY[text]
    if text in ORB_NAMES:
        return ORB_NAMES[text]
    if not LATIN.search(text):
        return text
    vi = argos_translate_raw(text, cache).strip()
    return vi or text


def translate_markup_token(token: str, cache: dict[str, str]) -> str:
    if token.startswith("<<") or token.startswith("{"):
        return token
    inner = token[1:-1]
    if "|" in inner:
        tag, display = inner.split("|", 1)
        return "[" + tag + "|" + translate_display(display, cache) + "]"
    return token


def translate_plain(text: str, cache: dict[str, str]) -> str:
    if not text or not LATIN.search(text):
        return text
    lead = text[: len(text) - len(text.lstrip())]
    trail = text[len(text.rstrip()) :]
    core = text.strip()
    if not core:
        return text
    vi = argos_translate_raw(core, cache).strip()
    return lead + (vi or core) + trail


def markup_ok(en: str, vi: str) -> bool:
    en_tags = re.findall(r"\[([^\]|]+)(?:\|[^\]]+)?\]", en)
    vi_tags = re.findall(r"\[([^\]|]+)(?:\|[^\]]+)?\]", vi)
    if en_tags != vi_tags:
        return False
    if "[" in en and en.count("|") != vi.count("|"):
        return False
    if "<<" in en and en.count("<<") != vi.count("<<" ):
        return False
    if "{" in en and re.findall(r"\{[^{}]+\}", en) != re.findall(r"\{[^{}]+\}", vi):
        return False
    if any(x in vi for x in ("ItemRamity", "ItemRatric", "Nomal]", "♫")):
        return False
    return True


def translate_item_phrase(text: str, cache: dict[str, str]) -> str:
    parts = MARKUP.split(text)
    out = []
    for part in parts:
        if not part:
            continue
        if MARKUP.fullmatch(part):
            out.append(translate_markup_token(part, cache))
        elif part in ORB_NAMES:
            out.append(ORB_NAMES[part])
        else:
            out.append(translate_display(part, cache) if part[:1].isupper() else translate_plain(part, cache))
    return "".join(out)


def translate_currency(en: str, cache: dict[str, str]) -> str:
    if en in EXACT:
        return EXACT[en]
    m = RIGHT_CLICK.match(en.strip())
    if m:
        target = translate_item_phrase(m.group(1), cache)
        rest = m.group(2) or ""
        extra = translate_currency(rest.strip(), cache) if rest.strip() else rest
        extra = extra if extra.startswith((" ", ".", ",")) or not extra else " " + extra
        return f"Bấm phải vật phẩm này, rồi bấm trái {target} để dùng.{extra}"
    m = XBOX_USE.match(en.strip())
    if m:
        built = translate_item_phrase(m.group(1), cache)
        rest = m.group(2) or ""
        extra = translate_plain(rest, cache) if rest.strip() else rest
        return f"Nhấn <<xbox_button_x>> để dùng, rồi <<xbox_button_a>> {built} để áp dụng.{extra}"
    m = STACK.match(en.strip())
    if m:
        n, kind, item, dot = m.group(1), m.group(2), m.group(3), m.group(4)
        kind_vi = "mảnh ghép" if kind.lower() == "shards" else "mảnh"
        item_vi = translate_item_phrase(item, cache)
        return f"Một chồng {n} {kind_vi} trở thành {item_vi}{dot}"
    parts = MARKUP.split(en)
    out = []
    for part in parts:
        if not part:
            continue
        if MARKUP.fullmatch(part):
            out.append(translate_markup_token(part, cache))
        else:
            out.append(translate_plain(part, cache))
    vi = "".join(out)
    vi = (
        vi.replace("mục chuẩn", "vật thường")
        .replace("Mục chuẩn", "Vật thường")
        .replace("mục ảo thuật", "vật phép")
        .replace("ảo thuật", "phép")
        .replace("một mục", "một vật phẩm")
    )
    return vi


def orb_name(en: str) -> str | None:
    if en in ORB_NAMES:
        return ORB_NAMES[en]
    if en.endswith(" Orb") or en.startswith("Orb of ") or " Orb of " in en or en.endswith("'s Orb"):
        if en.startswith("Greater "):
            base = orb_name(en[len("Greater ") :])
            return (base + " lớn") if base else None
        if en.startswith("Perfect "):
            base = orb_name(en[len("Perfect ") :])
            return (base + " hoàn hảo") if base else None
        if en.startswith("Lesser "):
            base = orb_name(en[len("Lesser ") :])
            return (base + " nhỏ") if base else None
        if en.startswith("Orb of "):
            rest = en[len("Orb of ") :]
            return "Quả cầu " + rest
        if en.endswith(" Orb"):
            return "Quả cầu " + en[: -len(" Orb")]
    return None


def collect_currency_strings() -> list[str]:
    path = DATA / "source-dat" / "Data_Balance_CurrencyItems.datc64"
    if not path.exists():
        path = ROOT / "backup-ggpk" / "Data_Balance_CurrencyItems.datc64"
    out = []
    for s in collect_utf16_strings(path.read_bytes()):
        if not LATIN.search(s):
            continue
        if s.startswith("Metadata") or s.startswith("Art/") or s.startswith("Audio/"):
            continue
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]+", s):
            continue
        if " " in s or "[" in s or "<" in s:
            out.append(s)
    return sorted(set(out))


def collect_orb_names() -> list[str]:
    path = DATA / "source-dat" / "Data_Balance_BaseItemTypes.datc64"
    names = []
    for s in collect_utf16_strings(path.read_bytes()):
        if orb_name(s):
            names.append(s)
    return sorted(set(names))


def merge(path: Path, updates: dict[str, str]) -> int:
    data = load_json(path) if path.exists() else {}
    changed = 0
    for k, v in updates.items():
        if data.get(k) != v:
            data[k] = v
            changed += 1
    save_json(path, data)
    return changed


def main() -> int:
    cache = load_cache()
    strings = collect_currency_strings()
    print("currency strings", len(strings), flush=True)
    translated: dict[str, str] = {}
    bad = 0
    for i, en in enumerate(strings, 1):
        vi = translate_currency(en, cache)
        if not markup_ok(en, vi):
            bad += 1
            print("MARKUP", repr(en[:80]), "=>", repr(vi[:80]), flush=True)
        translated[en] = vi
        if i % 50 == 0:
            save_cache(cache)
            print(f"  translated {i}/{len(strings)}", flush=True)
    save_cache(cache)
    names = {}
    for en in collect_orb_names():
        vi = orb_name(en)
        if vi:
            names[en] = vi
    names.update(ORB_NAMES)
    print("orb names", len(names), "markup issues", bad)
    for fname in ("bulk_game_text.json", "bulk_client_narrative.json"):
        n = merge(DATA / fname, translated)
        n2 = merge(DATA / fname, EXACT)
        print(fname, "currency", n, "exact", n2)
    n = merge(DATA / "bulk_item_names.json", names)
    print("bulk_item_names", n)
    key = "Upgrades a [ItemRarity|Normal] item to a [ItemRarity|Magic] item with 1 modifier"
    print(key, "=>", translated.get(key))
    print("Orb of Transmutation =>", names.get("Orb of Transmutation"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
