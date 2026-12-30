# -*- coding: utf-8 -*-
"""Dịch lại bản Việt theo ngữ cảnh PoE, giữ đủ ý trong đúng độ dài chuỗi gốc."""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_vi_patch import pad  # noqa: E402

MARKUP = re.compile(r"(\{[^}]*\}|<[^>]*>|\[[^\]]*\]|\\n|\r\n|\n)")

# Cụm dài đặt trước. Bản dịch ưu tiên đủ nghĩa; bộ rút gọn xử lý khi quá dài.
TERMS: list[tuple[str, str]] = [
    ("Energy Shield Recharge", "hồi Khiên năng lượng"),
    ("Energy Shield", "Khiên năng lượng"),
    ("maximum Life", "Máu tối đa"),
    ("Maximum Life", "Máu tối đa"),
    ("maximum Mana", "Mana tối đa"),
    ("Maximum Mana", "Mana tối đa"),
    ("Life Regeneration", "hồi Máu"),
    ("Mana Regeneration", "hồi Mana"),
    ("Life Flask", "bình Máu"),
    ("Mana Flask", "bình Mana"),
    ("Life Flasks", "bình Máu"),
    ("Mana Flasks", "bình Mana"),
    ("Physical Damage", "sát thương Vật lý"),
    ("Fire Damage", "sát thương Lửa"),
    ("Cold Damage", "sát thương Băng"),
    ("Lightning Damage", "sát thương Sét"),
    ("Chaos Damage", "sát thương Hỗn mang"),
    ("Spell Damage", "sát thương Phép"),
    ("Attack Damage", "sát thương Đòn đánh"),
    ("Elemental Damage", "sát thương Nguyên tố"),
    ("Damage over Time", "sát thương theo thời gian"),
    ("Attack Speed", "Tốc độ đánh"),
    ("Cast Speed", "Tốc độ niệm"),
    ("Movement Speed", "Tốc độ di chuyển"),
    ("Critical Hit Chance", "tỉ lệ Chí mạng"),
    ("Critical Damage Bonus", "thưởng sát thương Chí mạng"),
    ("Critical Strike", "đòn Chí mạng"),
    ("Critical Hits", "đòn Chí mạng"),
    ("Critical Hit", "đòn Chí mạng"),
    ("Fire Resistance", "Kháng Lửa"),
    ("Cold Resistance", "Kháng Băng"),
    ("Lightning Resistance", "Kháng Sét"),
    ("Chaos Resistance", "Kháng Hỗn mang"),
    ("Elemental Resistances", "Kháng Nguyên tố"),
    ("all Resistances", "mọi Kháng"),
    ("Area of Effect", "Phạm vi"),
    ("Skill Effect Duration", "thời gian hiệu ứng kỹ năng"),
    ("Cooldown Recovery", "hồi chiêu"),
    ("Accuracy Rating", "Độ chính xác"),
    ("Stun Threshold", "ngưỡng Choáng"),
    ("Ailment Threshold", "ngưỡng Hiệu ứng xấu"),
    ("Item Rarity", "độ hiếm đồ"),
    ("Rarity of Items", "độ hiếm đồ"),
    ("Quantity of Items", "số lượng đồ"),
    ("Support Gems", "Ngọc hỗ trợ"),
    ("Support Gem", "Ngọc hỗ trợ"),
    ("Skill Gems", "Ngọc kỹ năng"),
    ("Skill Gem", "Ngọc kỹ năng"),
    ("Passive Skills", "kỹ năng bị động"),
    ("Passive Skill", "kỹ năng bị động"),
    ("Frenzy Charges", "Frenzy Charge"),
    ("Power Charges", "Power Charge"),
    ("Endurance Charges", "Endurance Charge"),
    ("Frenzy Charge", "Frenzy Charge"),
    ("Power Charge", "Power Charge"),
    ("Endurance Charge", "Endurance Charge"),
    ("Two Handed", "hai tay"),
    ("One Handed", "một tay"),
    ("Two-Handed", "hai tay"),
    ("One-Handed", "một tay"),
    ("Body Armour", "áo giáp"),
    ("Item Level", "cấp vật phẩm"),
    ("Waystone", "Waystone"),
    ("Checkpoint", "điểm hồi sinh"),
    ("Checkpoints", "điểm hồi sinh"),
    ("Hideout", "Hideout"),
    ("Minions", "đệ"),
    ("Minion", "đệ"),
    ("Totems", "Totem"),
    ("Totem", "Totem"),
    ("Armour", "Giáp"),
    ("Evasion Rating", "Né tránh"),
    ("Evasion", "Né tránh"),
    ("Spirit", "Spirit"),
    ("Strength", "Sức mạnh"),
    ("Dexterity", "Khéo léo"),
    ("Intelligence", "Trí tuệ"),
    ("Life", "Máu"),
    ("Mana", "Mana"),
    ("Flasks", "bình thuốc"),
    ("Flask", "bình thuốc"),
    ("Monsters", "quái"),
    ("Monster", "quái"),
    ("Enemies", "kẻ địch"),
    ("Enemy", "kẻ địch"),
    ("Allies", "đồng minh"),
    ("Ally", "đồng minh"),
    ("Players", "người chơi"),
    ("Player", "người chơi"),
    ("Damage", "sát thương"),
    ("damage", "sát thương"),
    ("Resistance", "Kháng"),
    ("Resistances", "Kháng"),
    ("Blinded", "Mù"),
    ("Channelling", "đang niệm"),
    ("while Channelling", "khi đang niệm"),
    ("Off Hand", "Tay phụ"),
    ("total damage", "tổng sát thương"),
]

# more/less trong PoE là nhân, khác increased/reduced.
PHRASES: list[tuple[str, str]] = [
    ("each time they are Revived", "mỗi lần được hồi sinh"),
    ("each time they have been Revived", "mỗi lần đã được hồi sinh"),
    ("while you have no", "khi bạn không có"),
    ("while you have", "khi bạn đang có"),
    ("if you have", "nếu bạn có"),
    ("when you", "khi bạn"),
    ("per second", "mỗi giây"),
    ("for each", "cho mỗi"),
    ("chance to", "tỉ lệ"),
    ("increased", "tăng"),
    ("reduced", "giảm"),
    ("additional", "thêm"),
    ("more", "nhiều hơn"),
    ("less", "ít hơn"),
    ("Adds", "Thêm"),
    ("added", "thêm"),
    ("grants", "cho"),
    ("Grants", "Cho"),
    ("gain", "nhận"),
    ("Gain", "Nhận"),
    ("nearby", "gần đó"),
    ("Nearby", "Gần đó"),
    ("recently", "gần đây"),
    ("against", "lên"),
    ("taken", "nhận vào"),
    ("with this weapon", "với vũ khí này"),
    ("Supported Skills", "kỹ năng được hỗ trợ"),
    ("Supported Skill", "kỹ năng được hỗ trợ"),
    ("this Skill", "kỹ năng này"),
    ("your Skills", "kỹ năng của bạn"),
]

WORDS: dict[str, str] = {
    "the": "",
    "a": "",
    "an": "",
    "of": "của",
    "to": "",
    "and": "và",
    "or": "hoặc",
    "with": "với",
    "from": "từ",
    "for": "cho",
    "your": "của bạn",
    "you": "bạn",
    "You": "Bạn",
    "their": "của chúng",
    "they": "chúng",
    "this": "này",
    "that": "đó",
    "when": "khi",
    "while": "khi",
    "if": "nếu",
    "per": "mỗi",
    "each": "mỗi",
    "every": "mỗi",
    "all": "mọi",
    "maximum": "tối đa",
    "minimum": "tối thiểu",
    "chance": "tỉ lệ",
    "seconds": "giây",
    "second": "giây",
    "Hits": "đòn đánh",
    "Hit": "đòn đánh",
    "hits": "đánh trúng",
    "hit": "đánh trúng",
    "Kill": "hạ gục",
    "kill": "hạ gục",
    "Killed": "bị hạ",
    "deal": "gây",
    "deals": "gây",
    "dealt": "gây ra",
    "gain": "nhận",
    "gains": "nhận",
    "have": "có",
    "has": "có",
    "are": "",
    "is": "",
    "be": "",
    "been": "",
    "on": "khi",
    "in": "trong",
    "by": "bởi",
    "as": "như",
    "also": "cũng",
    "only": "chỉ",
    "not": "không",
    "no": "không",
    "can": "có thể",
    "cannot": "không thể",
    "Can't": "Không thể",
    "skills": "kỹ năng",
    "Skills": "Kỹ năng",
    "Skill": "Kỹ năng",
    "skill": "kỹ năng",
    "weapon": "vũ khí",
    "Weapon": "Vũ khí",
    "weapons": "vũ khí",
    "attack": "đòn đánh",
    "Attack": "Đòn đánh",
    "spell": "phép",
    "Spell": "Phép",
    "buff": "buff",
    "curse": "lời nguyền",
    "aura": "hào quang",
    "nearby": "gần đó",
    "Nearby": "Gần đó",
    "enemies": "kẻ địch",
    "enemy": "kẻ địch",
    "monster": "quái",
    "monsters": "quái",
    "ally": "đồng minh",
    "allies": "đồng minh",
    "revived": "hồi sinh",
    "Revived": "Hồi sinh",
    "poison": "Độc",
    "Poison": "Độc",
    "bleed": "Chảy máu",
    "Bleeding": "Chảy máu",
    "ignite": "Thiêu đốt",
    "shock": "Giật",
    "chill": "Ướp lạnh",
    "freeze": "Đóng băng",
    "stun": "Choáng",
    "impale": "Xuyên",
    "take": "nhận",
    "takes": "nhận",
    "taken": "nhận",
    "while": "khi",
    "While": "Khi",
    "against": "lên",
    "Blinded": "bị Mù",
    "blinded": "bị Mù",
    "Unnerve": "Uy hiếp",
    "unnerve": "uy hiếp",
    "Cast": "lần niệm",
    "currently": "hiện",
    "waiting": "chờ",
    "contains": "có",
    "Area": "Khu vực",
    "area": "khu vực",
    "additional": "thêm",
    "time": "lần",
    "keeping": "giữ",
    "highest": "cao nhất",
    "value": "giá trị",
    "values": "giá trị",
    "roll": "quay",
    "their": "của chúng",
    "Items": "đồ",
    "modifiers": "dòng",
    "Modifiers": "Dòng",
    "Suffix": "Hậu tố",
    "Prefix": "Tiền tố",
    "good": "tốt",
    "ears": "tai",
    "very": "rất",
    "hurry": "nhanh lên",
    "danger": "nguy hiểm",
    "destiny": "số phận",
    "foretold": "đã định sẵn",
    "mission": "nhiệm vụ",
    "complete": "hoàn thành",
    "now": "giờ",
    "die": "chết",
    "submit": "đầu hàng",
    "before": "trước khi",
    "would": "sẽ",
    "I": "Tôi",
    "I'm": "Tôi",
    "here": "đây",
    "death": "cái chết",
    "Death": "Cái chết",
    "wind": "gió",
    "control": "điều khiển",
    "We": "Chúng ta",
    "we": "chúng ta",
    "dance": "nhảy múa",
    "Enough": "Đủ rồi",
    "first": "trước",
    "then": "rồi",
    "finish": "kết thúc",
    "started": "bắt đầu",
    "what": "điều",
    "mural": "bích họa",
    "sense": "nghĩa",
    "make": "có",
    "Does": "Có",
    "does": "có",
    "any": "nào",
    "resurrecting": "hồi sinh",
    "Resurrecting": "Hồi sinh",
    "after": "sau khi",
    "beginning": "bắt đầu",
    "encounter": "trận",
    "remove": "xóa",
    "other": "khác",
    "shows": "hiện",
    "Shows": "Hiện",
    "icon": "biểu tượng",
    "screen": "màn hình",
    "top": "phía trên",
    "persistent": "duy trì",
    "activated": "đã bật",
    "buff": "buff",
    "smiths": "thợ rèn",
    "honour": "danh dự",
    "weapons": "vũ khí",
    "created": "tạo ra",
    "mad": "điên",
    "dark": "đen tối",
    "agree": "đồng ý",
    "disagree": "không đồng ý",
    "later": "sau",
    "still": "vẫn",
    "able": "thể",
    "hurt": "làm đau",
    "inflict": "gây",
    "Fortunately": "May là",
    "promises": "lời hứa",
    "stars": "vì sao",
    "harvested": "bị thu hoạch",
    "must": "phải",
    "even": "ngay cả",
    "allows": "cho phép",
    "Allows": "Cho phép",
    "game": "game",
    "automatically": "tự động",
    "switch": "đổi",
    "input": "điều khiển",
    "methods": "cách",
    "depending": "tùy",
    "device": "thiết bị",
    "loss": "mất",
    "connection": "kết nối",
    "recommended": "nên",
    "leave": "để",
    "option": "tùy chọn",
    "enabled": "bật",
    "block": "đỡ",
    "dodge": "né",
    "leech": "hút",
    "recover": "hồi",
    "restore": "hồi",
    "immune": "miễn nhiễm",
    "immunity": "miễn nhiễm",
    "duration": "thời gian",
    "radius": "bán kính",
    "range": "tầm",
    "level": "cấp",
    "Level": "Cấp",
    "quality": "phẩm chất",
    "socket": "ổ",
    "sockets": "ổ",
    "item": "vật phẩm",
    "items": "vật phẩm",
    "map": "bản đồ",
    "maps": "bản đồ",
    "area": "khu vực",
    "areas": "khu vực",
}

ITEM_WORDS: dict[str, str] = {
    "Random": "Ngẫu nhiên",
    "Two": "Hai",
    "Handed": "tay",
    "One": "Một",
    "Sword": "Kiếm",
    "Swords": "Kiếm",
    "Axe": "Rìu",
    "Mace": "Chùy",
    "Bow": "Cung",
    "Wand": "Đũa phép",
    "Staff": "Gậy",
    "Quarterstaff": "Gậy dài",
    "Dagger": "Dao găm",
    "Claw": "Vuốt",
    "Spear": "Giáo",
    "Crossbow": "Nỏ",
    "Shield": "Khiên",
    "Buckler": "Khiên nhỏ",
    "Helmet": "Mũ",
    "Gloves": "Găng",
    "Boots": "Giày",
    "Armour": "Giáp",
    "Ring": "Nhẫn",
    "Amulet": "Dây chuyền",
    "Belt": "Thắt lưng",
    "Quiver": "Ống tên",
    "Flask": "Bình",
    "Life": "Máu",
    "Mana": "Mana",
    "Orb": "Ngọc",
    "Chaos": "Hỗn mang",
    "Greater": "Đại",
    "Lesser": "Tiểu",
    "Perfect": "Hoàn hảo",
    "Currency": "Tiền tệ",
    "Rune": "Đá khắc",
    "Soul": "Hồn",
    "Core": "Lõi",
    "Captured": "Bắt giữ",
    "Key": "Chìa",
    "Reliquary": "Thánh tích",
    "Chain": "Xích",
    "Tiara": "Vương miện",
    "Golden": "Vàng",
    "Iron": "Sắt",
    "Steel": "Thép",
    "Vaal": "Vaal",
    "Waystone": "Waystone",
    "Tablet": "Phiến",
    "Gem": "Ngọc",
    "Uncut": "Chưa cắt",
    "Support": "Hỗ trợ",
    "Skill": "Kỹ năng",
    "Focus": "Tiêu điểm",
    "Sceptre": "Vương trượng",
    "Talisman": "Bùa",
    "Jewel": "Ngọc",
    "Charm": "Bùa hộ",
    "Map": "Bản đồ",
    "Fragment": "Mảnh",
    "Essence": "Tinh chất",
    "Catalyst": "Chất xúc tác",
    "Distilled": "Chưng cất",
    "Emotion": "Cảm xúc",
    "Splinter": "Mảnh vụn",
    "Breach": "Breach",
    "Ritual": "Ritual",
    "Expedition": "Expedition",
    "Boss": "Boss",
    "Unique": "Độc nhất",
    "Magic": "Ma pháp",
    "Rare": "Hiếm",
    "Normal": "Thường",
    "Superior": "Cao cấp",
    "Exceptional": "Xuất sắc",
    "Fine": "Tốt",
    "Crude": "Thô",
    "Iron": "Sắt",
    "Wooden": "Gỗ",
    "Leather": "Da",
    "Plate": "Tấm",
    "Scale": "Vảy",
    "Chain": "Xích",
    "Silk": "Lụa",
    "Velvet": "Nhung",
    "Cloth": "Vải",
    "Hide": "Da thú",
    "Robe": "Áo choàng",
    "Vest": "Áo",
    "Cap": "Mũ",
    "Hood": "Mũ trùm",
    "Crown": "Vương miện",
    "Circlet": "Vòng đầu",
    "Gauntlets": "Găng sắt",
    "Gloves": "Găng",
    "Greaves": "Giáp chân",
    "Slippers": "Hài",
    "Sabatons": "Giày sắt",
    "Sash": "Đai",
    "Belt": "Thắt lưng",
    "Heavy": "Nặng",
    "Light": "Nhẹ",
    "Long": "Dài",
    "Short": "Ngắn",
    "Great": "Đại",
    "Broad": "Rộng",
    "Jagged": "Răng cưa",
    "Serrated": "Răng cưa",
    "Hooked": "Móc",
    "Barbed": "Ngạnh",
    "Spiked": "Gai",
    "Bone": "Xương",
    "Glass": "Thủy tinh",
    "Crystal": "Pha lê",
    "Gold": "Vàng",
    "Silver": "Bạc",
    "Copper": "Đồng",
    "Bronze": "Đồng thau",
    "Sapphire": "Lam ngọc",
    "Ruby": "Hồng ngọc",
    "Emerald": "Lục bảo",
    "Diamond": "Kim cương",
    "Prismatic": "Lăng kính",
    "Resistance": "Kháng",
    "Life": "Máu",
    "Mana": "Mana",
    "Hybrid": "Hỗn hợp",
    "Grand": "Đại",
    "Giant": "Khổng lồ",
    "Colossal": "Cực đại",
    "Sacred": "Thánh",
    "Divine": "Thần thánh",
    "Exalted": "Exalted",
    "Regal": "Regal",
    "Alchemy": "Giả kim",
    "Chance": "May rủi",
    "Transmutation": "Biến đổi",
    "Augmentation": "Cường hóa",
    "Annulment": "Hủy bỏ",
    "Regal": "Regal",
    "Mirror": "Gương",
    "Kalandra": "Kalandra",
    "Scroll": "Cuộn",
    "Wisdom": "Thông thái",
    "Portal": "Cổng",
    "Identification": "Giám định",
}

UI_EXACT: dict[str, str] = {
    "Life": "Máu",
    "Mana": "Mana",
    "Energy Shield": "Khiên NL",
    "Mana is Low": "Mana thấp",
    "Life is Low": "Máu thấp",
    "Loot the Reward Chests": "Nhặt rương thưởng",
    "Item Level is too high": "Cấp VP quá cao",
    "Mission complete. Talk to Kirac.": "Xong nhiệm vụ. Nói với Kirac.",
    "Mission failed. You abandoned the mission.": "Nhiệm vụ thất bại. Bạn đã bỏ cuộc.",
    "Must input two Weapon or Quiver items": "Cần 2 vũ khí hoặc ống tên",
    "New password must be different from the old password": "Mật khẩu mới phải khác mật khẩu cũ",
    "Are you sure you want to respawn at last Checkpoint?": "Hồi sinh tại điểm gần nhất?",
    "Area progress will be reset.": "Tiến trình khu vực sẽ bị đặt lại.",
    "Continue": "Tiếp tục",
    "Quest Complete": "Xong nhiệm vụ",
    "Unidentified": "Chưa rõ",
    "Manage Shop": "Quản lý shop",
    "Manage Sockets": "Quản lý ổ",
    "Manage Guild": "Quản lý hội",
    "Manage Spirit": "Quản lý Spirit",
    "Manage Companion": "Quản lý bạn đồng hành",
    "Breach Stash": "Rương Breach",
    "You forgot this.": "Anh quên cái này.",
    "My mission is complete... for now.": "Nhiệm vụ xong... tạm thời.",
    "Grants +10 to Maximum Life": "Cho +10 Máu tối đa",
    "Protects you from {0} Damage from Hits": "Chặn {0} sát thương từ đòn đánh",
    "Recovers {0} Life over {1} Second": "Hồi {0} Máu trong {1} giây",
    "Recovers {0} Life over {1} Seconds": "Hồi {0} Máu trong {1} giây",
    "Recovers {0} Mana over {1} Second": "Hồi {0} Mana trong {1} giây",
    "Recovers {0} Mana over {1} Seconds": "Hồi {0} Mana trong {1} giây",
    "Recovers {0} Life every {1} Second": "Hồi {0} Máu mỗi {1} giây",
    "Recovers {0} Life every {1} Seconds": "Hồi {0} Máu mỗi {1} giây",
    "Recovers {0} Mana every {1} Second": "Hồi {0} Mana mỗi {1} giây",
    "Recovers {0} Mana every {1} Seconds": "Hồi {0} Mana mỗi {1} giây",
}

SHORTEN: list[tuple[str, str]] = [
    ("Khiên năng lượng", "Khiên NL"),
    ("sát thương Vật lý", "ST Vật lý"),
    ("sát thương Lửa", "ST Lửa"),
    ("sát thương Băng", "ST Băng"),
    ("sát thương Sét", "ST Sét"),
    ("sát thương Hỗn mang", "ST Hỗn mang"),
    ("sát thương", "ST"),
    ("Tốc độ di chuyển", "Tốc chạy"),
    ("Tốc độ đánh", "Tốc đánh"),
    ("Tốc độ niệm", "Tốc niệm"),
    ("kỹ năng được hỗ trợ", "KN hỗ trợ"),
    ("kỹ năng", "KN"),
    ("Kỹ năng", "KN"),
    ("nhiều hơn", "more"),
    ("ít hơn", "less"),
    ("tối đa", "t.đa"),
    ("của bạn", ""),
    ("người chơi", "bạn"),
    ("kẻ địch", "địch"),
    ("đồng minh", "đ.minh"),
    ("vật phẩm", "đồ"),
    ("Hỗn mang", "Hỗn"),
    ("  ", " "),
]

KEEP_NAME = re.compile(r"\b([A-Z][a-z]+(?:'[A-Za-z]+)?)\b")


def fit(en: str, vi: str) -> str:
    # Không cắt bản dịch cho vừa độ dài tiếng Anh.
    return re.sub(r"[ \t]{2,}", " ", vi).strip()


def translate_display_token(display: str) -> str:
    if display in UI_EXACT:
        return UI_EXACT[display]
    out = display
    for en, vi in TERMS:
        out = re.sub(rf"\b{re.escape(en)}\b", vi, out)
    return out


def translate_bracket(token: str) -> str:
    inner = token[1:-1]
    if "|" not in inner:
        return token
    tag, display = inner.split("|", 1)
    vi = translate_display_token(display)
    if len(vi) > len(display):
        vi = vi[: len(display)].rstrip()
    vi = vi + (" " * (len(display) - len(vi)))
    return "[" + tag + "|" + vi + "]"


def apply_terms(text: str) -> str:
    out = text
    for en, vi in TERMS:
        out = re.sub(rf"\b{re.escape(en)}\b", vi, out)
    for en, vi in PHRASES:
        out = re.sub(rf"\b{re.escape(en)}\b", vi, out)
    return out


def translate_words(text: str) -> str:
    parts = re.split(r"(\W+)", text)
    out: list[str] = []
    for p in parts:
        if not p or not re.search(r"[A-Za-z]", p):
            out.append(p)
            continue
        if p in WORDS:
            out.append(WORDS[p])
        elif p.lower() in WORDS and p[:1].islower():
            out.append(WORDS[p.lower()])
        else:
            out.append(p)
    text = "".join(out)
    return re.sub(r"[ \t]{2,}", " ", text).strip()


def translate_plain(text: str) -> str:
    if not text or not re.search(r"[A-Za-z]", text):
        return text
    lead = len(text) - len(text.lstrip(" "))
    trail = len(text) - len(text.rstrip(" "))
    core = text.strip()
    core = apply_terms(core)
    core = translate_words(core)
    core = polish_stat(core)
    return (" " * lead) + core + (" " * trail)


def polish_stat(text: str) -> str:
    text = text.replace("tăng tăng", "tăng")
    text = text.replace("% tăng", "% tăng")
    # "{0}% tăng Tốc độ đánh" đã đúng thứ tự sau khi thay increased.
    text = re.sub(r"\s+,", ",", text)
    text = re.sub(r"\s+\.", ".", text)
    return text.strip()


def translate_markup_text(en: str) -> str:
    parts = MARKUP.split(en)
    out: list[str] = []
    for p in parts:
        if not p:
            continue
        if p in {"\\n", "\n", "\r\n"} or (p.startswith("{") and p.endswith("}")) or (p.startswith("<") and p.endswith(">")):
            out.append(p)
        elif p.startswith("[") and p.endswith("]"):
            out.append(translate_bracket(p))
        else:
            out.append(translate_plain(p))
    return "".join(out)


def translate_stat(en: str) -> str:
    if en in UI_EXACT:
        return fit(en, UI_EXACT[en])
    vi = translate_markup_text(en)
    vi = vi.replace('"', "''")
    return fit(en, vi)


def translate_item(en: str) -> str:
    if en in UI_EXACT:
        return fit(en, UI_EXACT[en])
    words = en.split(" ")
    out: list[str] = []
    for w in words:
        bare = w[:-2] if w.endswith("'s") else w
        suffix = "" if not w.endswith("'s") else ""
        mapped = ITEM_WORDS.get(bare) or ITEM_WORDS.get(bare.rstrip("s") if bare.endswith("s") else bare)
        if mapped:
            out.append(mapped + suffix)
        elif bare.lower() in {"of", "the"}:
            out.append("của" if bare.lower() == "of" else "")
        elif bare.lower() in {"a", "an"}:
            continue
        else:
            out.append(w)
    vi = re.sub(r"\s{2,}", " ", " ".join(x for x in out if x)).strip() or en
    if en.endswith(" Orb") and vi.endswith(" Ngọc"):
        stem = vi[: -len(" Ngọc")].strip()
        vi = ("Ngọc " + stem).strip()
    if len(vi) > len(en):
        vi = vi.replace("Hỗn mang", "Hỗn").replace(" của ", " ")
    return fit(en, vi)


DIALOGUE_FIXES: list[tuple[str, str]] = [
    ("Phần thưởng ngực", "Nhặt rương thưởng"),
    ("Mana là thấp", "Mana thấp"),
    ("Mana là", "Mana"),
    ("Cuộc sống", "Máu"),
    ("Sinh lực", "Máu"),
    ("năng lượng tối đa", "Mana tối đa"),
    ("quân kháng chiến", "Kháng"),
    ("giết người", "hạ gục"),
    ("Lute lạc lối", "Đàn lute thất lạc"),
    ("đồn lũy", "lò rèn"),
    ("ổ cắm", "ổ ngọc"),
    ("bảng điều khiển", "ô Tablet"),
    ("Thánh Linh", "Spirit"),
    ("linh hồn bào thai", "linh hồn tiên"),
]


def looks_truncated(en: str, vi: str) -> bool:
    en_s = en.rstrip()
    vi_s = vi.rstrip()
    if not en_s or not vi_s:
        return False
    if en_s[-1] in ".!?…" and vi_s[-1] not in ".!?…\"'":
        return True
    if vi_s.endswith((" đã hoàn", " đáng", " của", " và", " là", " được", " sẽ")):
        return True
    return False


def english_left(text: str) -> int:
    plain = re.sub(r"\[[^\]]*\]|\{[^}]*\}|<[^>]*>", " ", text)
    return len(re.findall(r"\b[A-Za-z]{4,}\b", plain))


def translate_dialogue(en: str, old: str) -> str:
    if en in UI_EXACT:
        return fit(en, UI_EXACT[en])

    candidate = old.rstrip()
    for a, b in DIALOGUE_FIXES:
        candidate = candidate.replace(a, b)

    vi = translate_markup_text(en)
    vi = vi.replace("<continue>", " <continue> ")
    vi = re.sub(r"[ \t]{2,}", " ", vi).strip()
    if en.rstrip()[-1:] in ".!?" and vi and vi[-1] not in ".!?":
        vi += en.rstrip()[-1]

    old_ok = bool(candidate) and bool(
        re.search(
            r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
            candidate,
            re.I,
        )
    )
    # Câu cũ đã đọc được thì giữ, chỉ sửa thuật ngữ và câu bị cắt cụt.
    if old_ok and not looks_truncated(en, candidate) and english_left(candidate) <= 3:
        return fit(en, candidate)
    if old_ok and english_left(vi) >= english_left(candidate) and not looks_truncated(en, candidate):
        return fit(en, candidate)
    if old_ok and looks_truncated(en, candidate) and looks_truncated(en, vi):
        return fit(en, candidate)
    if old_ok and not looks_truncated(en, candidate) and english_left(vi) > english_left(candidate):
        return fit(en, candidate)
    return fit(en, vi)


def load_map(name: str) -> dict[str, str]:
    path = DATA / name
    return json.loads(path.read_text(encoding="utf-8"))


def save_map(name: str, data: dict[str, str]) -> None:
    path = DATA / name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")


def main() -> int:
    stats = load_map("bulk_stat_text.json")
    items = load_map("bulk_item_names.json")
    client = load_map("bulk_client_narrative.json")
    npc = load_map("bulk_npc_textaudio.json")
    game = load_map("bulk_game_text.json")

    new_stats = {}
    for en, old in stats.items():
        vi = translate_stat(en)
        # Giữ bản cũ nếu bản mới còn sót nhiều tiếng Anh hơn.
        if english_left(vi) > english_left(old) + 1 and not looks_truncated(en, old):
            new_stats[en] = fit(en, old)
        else:
            new_stats[en] = vi
    new_items = {}
    for en, old in items.items():
        vi = translate_item(en)
        if english_left(vi) == 0 and english_left(vi) <= english_left(old):
            new_items[en] = vi
        else:
            new_items[en] = fit(en, old)
    def choose_dialogue(src: dict[str, str]) -> dict[str, str]:
        out: dict[str, str] = {}
        for en, old in src.items():
            if en in UI_EXACT:
                out[en] = fit(en, UI_EXACT[en])
                continue
            vi = translate_dialogue(en, old)
            old_trunc = looks_truncated(en, old)
            new_trunc = looks_truncated(en, vi)
            if old_trunc and not new_trunc and english_left(vi) <= english_left(old) + 2:
                out[en] = vi
            elif english_left(vi) + 1 < english_left(old) and not new_trunc:
                out[en] = vi
            else:
                out[en] = fit(en, old) if not old_trunc else vi
        return out

    # Không chạy word-replace lên hội thoại/quest: sẽ ra câu nửa Anh nửa Việt.
    new_client = {en: old for en, old in client.items()}
    new_npc = {en: old for en, old in npc.items()}
    new_game = {en: old for en, old in game.items()}

    for label, src, dst in (
        ("stat", stats, new_stats),
        ("item", items, new_items),
        ("client", client, new_client),
        ("npc", npc, new_npc),
        ("game", game, new_game),
    ):
        bad = sum(1 for en, vi in dst.items() if len(vi) != len(en))
        print(f"{label}: {len(dst)} strings, length mismatch {bad}")

    save_map("bulk_stat_text.json", new_stats)
    save_map("bulk_item_names.json", new_items)
    save_map("bulk_client_narrative.json", new_client)
    save_map("bulk_npc_textaudio.json", new_npc)
    save_map("bulk_game_text.json", new_game)

    samples = [
        "{0}% increased Attack Speed",
        "Monsters gain {0}% increased [Attack] and Cast Speed each time they are Revived",
        "{0}% more Damage",
        "Loot the Reward Chests",
        "Mana is Low",
        "Chaos Orb",
        "Random Two Handed Sword",
        "My mission is complete... for now.",
    ]
    print("--- samples ---")
    pool = {}
    pool.update(new_stats)
    pool.update(new_items)
    pool.update(new_client)
    pool.update(new_npc)
    pool.update(new_game)
    for s in samples:
        if s in pool:
            print("EN:", s)
            print("VI:", pool[s].rstrip())
        else:
            print("EN:", s)
            print("VI:", translate_stat(s).rstrip(), "(generated)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
