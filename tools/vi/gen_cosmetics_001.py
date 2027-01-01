# -*- coding: utf-8 -*-
"""Generate cosmetics-001 .out chunk files."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import batch
from dat import load, WORK

EN = load(WORK / "batches" / "cosmetics-001.json")
EXTRA_PATH = Path(__file__).with_name("cosmetics-001-extra.json")

WORD = {
    "shield": "khiên", "Shield": "Khiên", "Buckler": "Khiên tròn", "Spear": "Giáo", "spear": "giáo",
    "Quarterstaff": "Trường côn", "Talisman": "Hộ phù", "Staff": "Trượng", "Warstaff": "Trượng chiến",
    "Sceptre": "Quyền trượng", "Wand": "Đũa phép", "wand": "đũa phép", "Mace": "Chùy", "Sword": "Kiếm",
    "Axe": "Rìu", "Bow": "Cung", "Quiver": "Ống tên", "Dagger": "Dao găm", "Claw": "Vuốt",
    "Crossbow": "Nỏ", "Focus": "Pháp khí", "Flail": "Chùy xích",
    "One Hand Axe": "Rìu một tay", "One Hand Mace": "Chùy một tay", "One-hand Mace": "Chùy một tay",
    "Two Hand Axe": "Rìu hai tay", "Two Hand Mace": "Chùy hai tay", "Two Hand Sword": "Kiếm hai tay",
    "Two-hand Mace": "Chùy hai tay", "Hybrid Flask": "Bình lai", "Mana Flask": "Bình mana",
    "Utility Flask": "Bình tiện ích", "Life Flask": "Bình máu", "Jewel": "Bảo ngọc",
}

SKIN_GENERIC = {
    "Weapon Skin": "Ngoại hình vũ khí", "Shield Skin": "Ngoại hình khiên", "Armour Skin": "Ngoại hình giáp",
    "Helmet Skin": "Ngoại hình mũ", "Gloves Skin": "Ngoại hình găng tay", "Boots Skin": "Ngoại hình giày",
    "Amulet Skin": "Ngoại hình dây chuyền", "Belt Skin": "Ngoại hình thắt lưng", "Flask Skin": "Ngoại hình bình thuốc",
    "Ring Skin": "Ngoại hình nhẫn", "Character Skin": "Ngoại hình nhân vật", "Quiver Skin": "Ngoại hình ống tên",
    "Dagger Skin": "Ngoại hình dao găm", "Mace Skin": "Ngoại hình chùy", "Spear Skin": "Ngoại hình giáo",
    "Staff Skin": "Ngoại hình trượng", "Sceptre Skin": "Ngoại hình quyền trượng", "Sword Skin": "Ngoại hình kiếm",
    "Crossbow Skin": "Ngoại hình nỏ", "Focus Skin": "Ngoại hình pháp khí", "Golem Skin": "Ngoại hình golem",
    "Pet": "Thú cưng", "Polymorph": "Biến hình", "Consumable": "Tiêu hao", "Emote": "Biểu cảm",
    "Cursor Skin": "Skin con trỏ", "Item Skin": "Ngoại hình vật phẩm", "Portal Effect": "Hiệu ứng cổng",
    "TEMP": "TEMP", "FLAG@#$@#$@#$@#": "FLAG@#$@#$@#$@#", "Character Effect": "Hiệu ứng nhân vật",
    "Charge Skin": "Ngoại hình điểm tích lũy", "Charged Dash Skin": "Skin Charged Dash",
    "Chest Extra Effect": "Hiệu ứng rương thêm", "Cleave Skin": "Skin Cleave", "Convocation Skin": "Skin Convocation",
    "Consumable Effect": "Hiệu ứng tiêu hao",
}


def tr_items(part: str) -> str:
    chunks = re.split(r", or | or ", part)
    out = []
    for ch in chunks:
        sub = [s.strip() for s in ch.split(", ")]
        sub_vi = [WORD.get(s, s) for s in sub]
        out.append(", ".join(sub_vi))
    return " hoặc ".join(out)


def tr_changes(s: str):
    m = re.match(
        r"Changes the appearance of any(?: equipped)?(?: (.+?))? to (?:the |an? )?(.+?)\.?$",
        s,
    )
    if m:
        items, dest = m.group(1), m.group(2)
        if items:
            it = tr_items(items)
            return f"Đổi ngoại hình {it} đang trang bị thành {dest}."
        return f"Đổi ngoại hình trang bị thành {dest}."
    m = re.match(r"Changes the appearance of any (.+?) to (?:the |an? )?(.+?)\.?$", s)
    if m:
        items, dest = m.group(1), m.group(2)
        if items.startswith("equipped "):
            items = items[9:]
        it = tr_items(items)
        return f"Đổi ngoại hình {it} thành {dest}."
    m = re.match(r"Changes the appearance of the (.+?)\.?$", s)
    if m:
        return f"Đổi ngoại hình {m.group(1)}."
    m = re.match(r"Changes the appearance of your (.+?)\.?$", s)
    if m:
        return f"Đổi ngoại hình {m.group(1)} của bạn."
    m = re.match(r"Changes the default appearance of the (.+?)\.?$", s)
    if m:
        return f"Đổi ngoại hình mặc định của {m.group(1)}."
    m = re.match(r"Changes the default appearance of your (.+?)\.?$", s)
    if m:
        return f"Đổi ngoại hình mặc định {m.group(1)} của bạn."
    m = re.match(r"Changes the default appearance of (.+?)\.?$", s)
    if m:
        return f"Đổi ngoại hình mặc định {m.group(1)}."
    return None


def tr_replaces(s: str):
    m = re.match(r"Replaces the appearance of any equipped (.+?) with (?:the )?(.+?)\.?$", s)
    if m:
        return f"Thay ngoại hình {tr_items(m.group(1))} đang trang bị bằng {m.group(2)}."
    m = re.match(r"Replaces the appearance of (.+?) with (?:the |a )?(.+?)\.?$", s)
    if m:
        return f"Thay ngoại hình {m.group(1)} bằng {m.group(2)}."
    m = re.match(r"Replaces the (.+?) with (.+?)\.?$", s)
    if m:
        return f"Thay {m.group(1)} bằng {m.group(2)}."
    m = re.match(r"Replaces your (.+?) with (.+?)\.?$", s)
    if m:
        return f"Thay {m.group(1)} của bạn bằng {m.group(2)}."
    m = re.match(r"Replaces the default (.+?)\.?$", s)
    if m:
        return f"Thay {m.group(1)} mặc định."
    return None


def tr_skin(s: str):
    if s in SKIN_GENERIC:
        return SKIN_GENERIC[s]
    if s.endswith(" Skin"):
        return f"Skin {s[:-5]}"
    if s.endswith(" Effect") and len(s) < 50:
        return f"Hiệu ứng {s[:-7]}"
    if s.endswith(" Unique Item Skin"):
        return f"Skin {s[:-18]}"
    return None


def tr_opens(s: str):
    m = re.match(r"Opens to (?:your |the )?Stash Tab with the (.+?) set\.?$", s)
    if m:
        who = "tab kho của bạn" if "your " in s else "tab kho guild"
        return f"Mở {who} với bộ {m.group(1)}."
    m = re.match(r"Opens to the Guild Stash Tab with the (.+?) set\.?$", s)
    if m:
        return f"Mở tab kho guild với bộ {m.group(1)}."
    return None


def tr_requires(s: str):
    m = re.match(r"Requires class: (.+)$", s)
    if m:
        return f"Yêu cầu lớp: {m.group(1)}"
    return None




def tr_extended(s: str):
    m = re.match(r"Creates an Entranceway to the (.+?)\.?$", s)
    if m:
        return f"Tạo lối vào {m.group(1)}."
    if s == "Creates an object in your hideout":
        return "Tạo vật thể trong hideout."
    if s == "Creates an object in your hideout.":
        return "Tạo vật thể trong hideout."
    m = re.match(r"Combine this item with (.+) to use it$", s)
    if m:
        return f"Kết hợp vật phẩm này với {m.group(1)} để dùng."
    m = re.match(r"Interact with to add or remove an? (.+?) Rhoa to the race\.$", s)
    if m:
        return f"Tương tác để thêm hoặc bỏ Rhoa {m.group(1)} vào cuộc đua."
    if s == "Interact with to add or remove a Rhoa to the race.":
        return "Tương tác để thêm hoặc bỏ Rhoa vào cuộc đua."
    if s == "Interact with to spectate an active race.":
        return "Tương tác để xem cuộc đua đang diễn ra."
    if s == "Interact with to start or reset a race.":
        return "Tương tác để bắt đầu hoặc đặt lại cuộc đua."
    m = re.match(r"The (.+?) Apparition possesses your character\.?$", s)
    if m:
        return f"Apparition {m.group(1)} chiếm hữu nhân vật."
    m = re.match(r"The (.+?) possesses your character$", s)
    if m:
        return f"{m.group(1)} chiếm hữu nhân vật."
    m = re.match(r"The (.+?) Apparition possesses your amulet\.$", s)
    if m:
        return f"Apparition {m.group(1)} chiếm hữu dây chuyền."
    m = re.match(r"It grows more and more based on how much (.+?) you have recovered\.$", s)
    if m:
        return f"Lớn dần theo lượng {m.group(1)} bạn hồi phục."
    m = re.match(r"It grows more and more based on how many enemies you\'ve recently slain\.$", s)
    if m:
        return "Lớn dần theo số quái bạn vừa hạ gần đây."
    m = re.match(r"Summons a baby version of (.+)$", s)
    if m:
        return f"Triệu hồi phiên bản bé {m.group(1)}."
    m = re.match(r"Summons your (.+?) pet\.?$", s)
    if m:
        return f"Triệu hồi thú cưng {m.group(1)}."
    if s == "Summons your pet." or s == "Summons your pet":
        return "Triệu hồi thú cưng."
    m = re.match(r"Summons your pet who provides (.+?) commentary\.$", s)
    if m:
        return f"Triệu hồi thú cưng bình luận {m.group(1)}."
    if s == "Summons two pets.":
        return "Triệu hồi hai thú cưng."
    m = re.match(r"Grants you the ability to (.+?)\.$", s)
    if m:
        return f"Cho bạn khả năng {m.group(1)}."
    if s == "Grants a passive skill refund point":
        return "Cho 1 điểm hoàn passive."
    if s == "Grants an ability to raise your own demon.":
        return "Cho khả năng triệu hồi quỷ của riêng bạn."
    m = re.match(r"Grants the ability to (.+?)\.$", s)
    if m:
        return f"Cho khả năng {m.group(1)}."
    m = re.match(r"Imbues your (.+?) with a (.+?) effect\.$", s)
    if m:
        return f"Gắn hiệu ứng {m.group(2)} lên {m.group(1)}."
    m = re.match(r"Imbues your minions with an? (.+?) surge when summoned\.$", s)
    if m:
        return f"Gắn sóng {m.group(1)} cho lính khi triệu hồi."
    if s == "Endurance Charges attach to a tree that just so happens to be growing out of your back.":
        return "Điểm Bền bỉ bám vào cây mọc sau lưng bạn."
    if s == "Frenzy Charges attach to a tree that just so happens to be growing out of your back.":
        return "Điểm Cuồng nộ bám vào cây mọc sau lưng bạn."
    if s == "Power Charges attach to a tree that just so happens to be growing out of your back.":
        return "Điểm Uy lực bám vào cây mọc sau lưng bạn."
    if s in ("Demigod\'s Duty", "Demigod\'s Fortitude", "Demigod\'s Judgement", "Demigod\'s Loyalty", "Demigod\'s Valor", "Demigod\'s Virtue"):
        return s
    if s == "Helmet Attachment":
        return "Phụ kiện mũ"
    if s == "Hip Attachment":
        return "Phụ kiện hông"
    if s == "Helmet Skin and Attachment":
        return "Ngoại hình mũ và phụ kiện"
    if s == "Portal Modification":
        return "Chỉnh cổng"
    if s == "Portrait Frame Modification":
        return "Chỉnh khung chân dung"
    if s == "OLD - DO NOT USE":
        return "CŨ - KHÔNG DÙNG"
    if s == "TEMP - RECLAIM THIS IF POSSIBLE":
        return "TẠM - THU HỒI NẾU CÓ THỂ"
    return None

def auto(en: str):
    for fn in (tr_changes, tr_replaces, tr_skin, tr_opens, tr_requires, tr_extended):
        v = fn(en)
        if v:
            return v
    return None


def main():
    extra = load(EXTRA_PATH, {}) if EXTRA_PATH.exists() else {}
    vi = []
    miss = []
    for i, en in enumerate(EN):
        v = extra.get(str(i)) or extra.get(en) or auto(en)
        if not v:
            miss.append((i, en))
            v = en
        vi.append(v)
    if miss and "--write" not in sys.argv:
        print(f"missing {len(miss)}")
        for i, s in miss:
            print(i, s)
        return
    chunks, size = [], 220
    for j in range(0, len(vi), size):
        chunks.append(list(enumerate(vi[j:j + size], j)))
    for n, ch in enumerate(chunks, 1):
        path = batch.B / f"cosmetics-001.out{n:02d}.txt"
        lines = [f"{i}\t{v}" for i, v in ch]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print("wrote", path.name, len(ch))
    if miss:
        print("warning: used English for", len(miss), "lines")


if __name__ == "__main__":
    main()