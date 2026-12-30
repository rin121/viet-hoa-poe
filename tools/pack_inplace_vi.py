# -*- coding: utf-8 -*-
"""Pack full Vietnamese into original dat/csd sizes so the client index check keeps the patch."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rebuild_full_patch as r
from compact_fit import collect_refs, compact_dat, fit_dat

ROOT = Path(__file__).resolve().parent.parent
BACKUP = ROOT / "backup-ggpk"
DST = ROOT / "data" / "ggpk-vi-inplace"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from translate_skill_gems import skill_gem_names  # noqa: E402

DAT_FILES = (
    "Data_Balance_ClientStrings.datc64",
    "Data_Balance_CurrencyItems.datc64",
    "Data_Balance_BaseItemTypes.datc64",
    "Data_Balance_ItemClasses.datc64",
    "Data_Balance_Words.datc64",
    "Data_Balance_FlavourText.datc64",
    "Data_Balance_ActiveSkills.datc64",
    "Data_Balance_Quest.datc64",
    "Data_Balance_QuestStates.datc64",
)

# Sửa MT hỏng trên tooltip item (Charges -> Name, Flask -> MN, ...).
ITEM_FIXES: dict[str, str] = {
    "Requires": "Yêu cầu",
    "Requires:": "Yêu cầu:",
    "Flask": "Bình",
    "Flask:": "Bình:",
    "Mana Flask": "Bình Mana",
    "Life Flask": "Bình Máu",
    "Consumes {0} of {1} Charge on use": "Tiêu {0}/{1} lần nạp",
    "Consumes {0} of {1} Charges on use": "Tiêu {0}/{1} lần nạp",
    "Consumes {0} of {1} Charges on Use": "Tiêu {0}/{1} lần nạp",
    "Currently has {0} of {1} Charge": "Hiện có {0}/{1} lần nạp",
    "Currently has {0} of {1} Charges": "Hiện có {0}/{1} lần nạp",
    "Currently has {0} Charges": "Hiện có {0} lần nạp",
    "Lesser Mana Flask": "Bình Mana nhỏ",
    "Medium Mana Flask": "Bình Mana vừa",
    "Greater Mana Flask": "Bình Mana lớn",
    "Grand Mana Flask": "Bình Mana đại",
    "Giant Mana Flask": "Bình Mana khổng lồ",
    "Colossal Mana Flask": "Bình Mana cực đại",
    "Gargantuan Mana Flask": "Bình Mana khổng lồ",
    "Transcendent Mana Flask": "Bình Mana siêu việt",
    "Ultimate Mana Flask": "Bình Mana tối thượng",
    "Lesser Life Flask": "Bình Máu nhỏ",
    "Medium Life Flask": "Bình Máu vừa",
    "Greater Life Flask": "Bình Máu lớn",
    "Grand Life Flask": "Bình Máu đại",
    "{0}% increased Charges gained": "{0}% tăng lượng nạp nhận được",
    "{0}% reduced Charges gained": "{0}% giảm lượng nạp nhận được",
    "{0}% more Recovery if used while on Low Mana": "{0}% hồi phục nhiều hơn khi dùng lúc Mana thấp",
    "{0}% more Recovery if used while on [LowLife|Low Life]": "{0}% hồi phục nhiều hơn khi dùng lúc [LowLife|Máu thấp]",
}

# NPCTalk chứa script (SetGlobalAudioParam). Giữ English — không vá Quest/QuestStates vì đó là chữ HUD.
QUEST_ENGLISH_DAT = (
    "Data_Balance_NPCTalk.datc64",
    "Data_Balance_NPCTalkDialogueTextAudio.datc64",
    "Data_Balance_UITalkText.datc64",
)

# CSD: pad space-only (không NUL — parser crash unexpected marker).
CSD_FILES = (
    "Data_StatDescriptions_stat_descriptions.csd",
    "Data_StatDescriptions_gem_stat_descriptions.csd",
    "Data_StatDescriptions_skill_stat_descriptions.csd",
    "Data_StatDescriptions_active_skill_gem_stat_descriptions.csd",
    "Data_StatDescriptions_passive_skill_stat_descriptions.csd",
    "Data_StatDescriptions_atlas_stat_descriptions.csd",
    "Data_StatDescriptions_map_stat_descriptions.csd",
    "Data_StatDescriptions_chest_stat_descriptions.csd",
    "Data_StatDescriptions_monster_stat_descriptions.csd",
)


def pad(blob: bytes, size: int) -> bytes:
    if len(blob) > size:
        raise RuntimeError(f"compact size {len(blob)} > original {size}")
    if len(blob) < size:
        blob += b"\x00" * (size - len(blob))
    return blob


def verify_dat(name: str, blob: bytes, mapping: dict[str, str]) -> None:
    src = BACKUP / name
    sep = blob.find(b"\xbb" * 8)
    _pointers, string_offsets = collect_refs(blob, sep, src)
    texts = [r.read_utf16(blob, sep + off) for off in string_offsets]
    bad = [t for t in texts if any(x in t for x in ("Naong", "ItemRamity", "ItemRatric", "Cầu Transmutation"))]
    if bad:
        raise RuntimeError(f"{name} still has garbage: {bad[0][:80]}")
    # Chỉ bắt placeholder Argos/MT (chuỗi đúng "Name"), không đụng [DNT] Name của GGG.
    if not name.endswith("ClientStrings.datc64"):
        named = [t for t in texts if t.strip() == "Name"]
        if named:
            raise RuntimeError(f"{name} still has Name placeholder: {named[0][:80]}")
    if name.endswith("CurrencyItems.datc64"):
        want = mapping["Upgrades a [ItemRarity|Normal] item to a [ItemRarity|Magic] item with 1 modifier"]
        if want not in texts:
            raise RuntimeError("CurrencyItems missing Transmutation description")
        print("  currency description OK:", want)
    if name.endswith("BaseItemTypes.datc64"):
        want = mapping["Orb of Transmutation"]
        if want not in texts:
            raise RuntimeError("BaseItemTypes missing Orb of Transmutation name")
        print("  item name OK:", want)
    if name.endswith("ClientStrings.datc64"):
        want = mapping.get("Requirements")
        if want and want not in texts:
            raise RuntimeError("ClientStrings missing Requirements label")
        if want:
            print("  requirements label OK:", want)
    if name.endswith("Quest.datc64"):
        want = mapping.get("The Trail of Corruption")
        if want and want not in texts:
            raise RuntimeError("Quest missing translated title")
        if want:
            print("  quest title OK:", want)
    if name.endswith("QuestStates.datc64"):
        want = mapping.get("Find the entrance to the Village")
        if want and want not in texts:
            raise RuntimeError("QuestStates missing translated objective")
        if want:
            print("  quest objective OK:", want)
        scripts = [t for t in texts if "SetGlobal" in t or "DelayIgnoringPause" in t]
        if scripts:
            raise RuntimeError(f"QuestStates unexpectedly contains script: {scripts[0][:80]}")
    if name.endswith("ActiveSkills.datc64"):
        for en, label in (
            ("Fire a burst of [Chaos] energy at the target.", "chaos bolt"),
            ("Cause an explosion of bone fragments after a short delay.", "bone explosion"),
        ):
            want = mapping.get(en)
            if want and want not in texts:
                raise RuntimeError(f"ActiveSkills missing {label} description")
            if want:
                print(f"  {label} description OK")


def verify_csd(name: str, blob: bytes, mapping: dict[str, str]) -> None:
    text = blob.decode("utf-16le").lstrip("\ufeff")
    if name == "Data_StatDescriptions_stat_descriptions.csd":
        for en, label in (
            ("{0:+d} to maximum Life", "max life mod"),
            ("{0} Life Regeneration per second", "life regen"),
        ):
            vi = mapping.get(en)
            if vi and vi not in text:
                raise RuntimeError(f"{name} missing {label}")
            if vi:
                print(f"  {label} OK")
    elif mapping.get("Fire a burst of [Chaos] energy at the target."):
        vi = mapping["Fire a burst of [Chaos] energy at the target."]
        if vi not in text:
            print(f"  note: {name} may still have English stat lines (partial map)")


def _is_description_only(en: str, gems: set[str]) -> bool:
    if en in gems:
        return False
    if en.startswith("Data/") or en.startswith("Metadata/") or en.startswith("Art/"):
        return False
    if len(en) < 22:
        return False
    if "." in en or "[" in en or "{" in en:
        return True
    return len(en) >= 48 and " " in en


def mapping_for_dat(name: str, mapping: dict[str, str]) -> dict[str, str]:
    gems = set(skill_gem_names())
    if name.endswith("BaseItemTypes.datc64"):
        return {en: vi for en, vi in mapping.items() if en not in gems}
    if name.endswith("ActiveSkills.datc64"):
        return {en: vi for en, vi in mapping.items() if _is_description_only(en, gems)}
    return mapping


def pack_dat(name: str, mapping: dict[str, str]) -> bytes:
    src = BACKUP / name
    if not src.exists():
        raise FileNotFoundError(src)
    m = mapping_for_dat(name, mapping)
    if name.endswith(("ActiveSkills.datc64", "FlavourText.datc64", "Quest.datc64", "QuestStates.datc64")):
        blob = fit_dat(src, dict(m))
    else:
        blob = compact_dat(src, m)
    return pad(blob, src.stat().st_size)


def pad_csd(blob: bytes, size: int) -> bytes:
    if len(blob) > size:
        raise RuntimeError(f"CSD compact {len(blob)} > original {size}")
    if len(blob) < size:
        # Không pad NULL — parser CSD đọc hết file và crash (unexpected marker \").
        pad = b" \x00" * ((size - len(blob)) // 2)
        if len(blob) + len(pad) < size:
            pad += b"\x00"
        blob += pad
    text = blob.decode("utf-16le")
    if "\x00" in text:
        raise RuntimeError("CSD contains NUL inside UTF-16 text")
    return blob


def pack_csd(name: str, mapping: dict[str, str]) -> bytes:
    src = BACKUP / name
    if not src.exists():
        raise FileNotFoundError(src)
    blob = pad_csd(r.rebuild_csd(src, mapping), src.stat().st_size)
    return blob


def apply_item_fixes(mapping: dict[str, str]) -> dict[str, str]:
    cleaned: dict[str, str] = {}
    for en, vi in mapping.items():
        text = vi.strip()
        if text == "Name":
            continue
        if text.endswith(" Name") and "Name" not in en:
            continue
        cleaned[en] = vi
    cleaned.update(ITEM_FIXES)
    return cleaned


def main() -> int:
    mapping = apply_item_fixes(r.load_mapping())
    DST.mkdir(parents=True, exist_ok=True)
    for name in DAT_FILES:
        src = BACKUP / name
        if not src.exists():
            print("skip missing", name)
            continue
        print("pack dat", name, flush=True)
        blob = pack_dat(name, mapping)
        verify_dat(name, blob, mapping)
        (DST / name).write_bytes(blob)
        print("  wrote", DST / name, len(blob))
    import shutil

    for name in QUEST_ENGLISH_DAT:
        src = BACKUP / name
        if not src.exists():
            print("skip missing quest restore", name)
            continue
        shutil.copy2(src, DST / name)
        print("restore EN quest dat", name, src.stat().st_size)
    for name in CSD_FILES:
        src = BACKUP / name
        if not src.exists():
            print("skip missing", name)
            continue
        print("pack csd", name, flush=True)
        blob = pack_csd(name, mapping)
        verify_csd(name, blob, mapping)
        (DST / name).write_bytes(blob)
        print("  wrote", DST / name, len(blob))
    for stale in DST.glob("Data_StatDescriptions_*.csd"):
        if stale.name not in CSD_FILES:
            stale.unlink()
            print("removed stale inplace csd (không patch):", stale.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())