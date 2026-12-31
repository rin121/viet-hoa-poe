"""Extract translatable strings with context into data/vi-work/src/<group>.json."""
from __future__ import annotations

import fnmatch
import re
from collections import Counter
from functools import lru_cache

from csd import Csd, all_csd
from dat import VI, WORK, Dat, dat_rel, en_root, load, save, schema

DNT = re.compile(r"\[(DNT|UNUSED|NOAUDIO|DO NOT TRANSLATE|OLD AUDIO|RESTRICTED|Not Displayed|ANY MONSTER)|DO NOT TRANSLATE|\bPLACEHOLDER\b", re.I)
TECH = re.compile(r"^(Metadata|Art|Audio|Data|Shaders)/|^https?://|\.(dds|bk2|ogg|png|txt|ui|ao)$|^[a-z0-9]+(_[a-z0-9]+)+$|^[a-z]+(\|[a-z ]+)+$", re.I)

SKIP_UI = re.compile(r"^(GameName$|Orb\w*Value$|CommandLineOption|SearchFilter|ItemFilterRule|ExactPrice$|"
                     r"\w*AtlasKeyword$|ThousandUnitSymbol|MillionUnitSymbol|ChatTimeoutMessage|ChatBoxChannelPopup(Global|Trade)$|"
                     r"TooLowLevelToSendChat|SkillPopupSeconds?$)")
LEGACY_UI = re.compile(r"^(Prophecy|Heist|Betrayal|Harvest|Synthesis|Labyrinth|Bestiary|Menagerie|Delve|Sentinel|Blight|"
                       r"Hellscape|Metamorph|Tencent|Mobile|Royale|MissionTrack|MapModTempest|TutorialPanel|Scarab|Lake)")
LEGACY_CUR = re.compile(r"Scarab|Fossil|Resonator|Incubator|Sextant| Rope Net|Eldritch (Ember|Ichor|Chaos|Exalted)|"
                        r"Scouting Report .*Emblem|Convention Treasure|Blessing of (Xoph|Tul|Esh|Uul|Chayula)|"
                        r"'s (Charged|Enriched|Pure|Flawless)? ?Breachstone|Regrading Lens|Deregulation|Enkindling|"
                        r"Instilling|Orb of (Horizons|Binding|Unmaking|Conflict|Dominance)|Harbinger|Sacred Blossom|"
                        r"Sacrifice at|Mortal (Grief|Rage|Hope|Ignorance)|Maven's|Watchstone|Remnant of Corruption")
LEGACY_CUR_PATH = re.compile(r"Metadata/Items/(Scarabs|Delve|Heist|AtlasExiles|Classic|DivinationCards|Currency/Bestiary)")
LEGACY_STAT = re.compile(r"\b(Heist|Contracts?|Blueprints?|Blight|Cassia|Niko|Einhar|Jun|Kirac|Zana|Maven|Eater of Worlds|"
                         r"Searing Exarch|Eldritch|Shaper|Elder Guardian|Conquerors? of the Atlas|Sextant|Scarabs?|Legion|"
                         r"Harbingers?|Metamorph|Harvest|Lifeforce|Betrayal|Syndicate|Divination Cards?|Labyrinth|"
                         r"Pantheon|Watchstones?|Voidstones?|Azurite|Fossils?|Cluster Jewel|Tormented|Perandus|"
                         r"Prophec|Incubators?|Scourge|Tattoos?|Veiled|Bestiary|"
                         r"Red Beasts?|Yellow Beasts?|Memory Lines?|Favoured Map|Map Device|Brands?|"
                         r"Fortif|Spell Suppression|Unnerve|Scorch|Brittle|Sap|"
                         r"Ruthless|Elderslayers?|Karui Shores|Rogue Markers?|Rogue's Markers?)\b")
LEGACY_FLAV = re.compile(r"^(Unique|Divination|Scarab|Heist|Map|Shaper|Talisman|Fated|Divine|Warping|Legacy|Incursion|"
                         r"The|Atziri|Keyblade|Uber|Fossil|Prophecy|Bestiary|Labyrinth|Royale|Delve|Synthesis)")
REUSED_POE1 = re.compile(r"/(Trialmaster|Delirium)\w*/")


def clean(s: str) -> bool:
    t = s.strip()
    if len(t) < 2 or DNT.search(t) or TECH.search(t):
        return False
    bare = re.sub(r"\{[^{}]*\}|<<[^<>]*>>|<[^<>]*>", "", t)
    return bool(re.search(r"[A-Za-z]{2}", bare))


@lru_cache(None)
def table(name):
    return Dat(name)


def ref(d, r, col, target, field="Name"):
    v = d.get(r, col)
    if isinstance(v, list):
        v = v[0] if v else None
    return table(target).get(v, field) if v is not None else ""


def first(v):
    return (v[0] if v else "") if isinstance(v, list) else v


@lru_cache(None)
def gem_names():
    g, e = table("SkillGems"), table("GemEffects")
    out = {}
    for r in range(g.rows):
        for x in g.get(r, "GemEffects"):
            out.setdefault(x, ref(g, r, "BaseItemType", "BaseItemTypes"))
    return out


def audio(d, r):
    for c in ("AudioFiles", "OGGFiles", "SoundFile"):
        if d.has(c):
            return first(d.get(r, c))
    return ""


def dialogue_group(t, i, a):
    """Route a dialogue row to story / barks / lore, or None for PoE1 leftovers."""
    if t == "NPCTalkDialogueTextAudio":
        return "story"
    if t == "CharacterTextAudio":
        return "barks" if "/4.0/" in a or not a or "Null" in a else None
    if "/4.0/" in a:
        if "/Glyph/" in a:
            return "lore"
        if re.search(r"/(Monsters|MTX|Companions)/", a):
            return "barks"
        return "story"
    if not a or "NullFile" in a:
        return None if i.startswith("Prophecy") else "story"
    return "barks" if REUSED_POE1.search(a) else None


def speaker(a):
    p = a.split("/")
    if len(p) > 6 and p[3] == "Characters":
        return p[5]
    if len(p) > 4:
        return p[-2]
    return ""


def act(a):
    p = a.split("/")
    if len(p) > 6 and p[3] == "NPC":
        return {"Part1": "1", "Interlude": "2", "EndGame": "3", "Leagues": "4"}.get(p[4], "5") + " " + p[5]
    return "6 Player" if len(p) > 3 and p[3] == "Characters" else "7 Other"


def context(t, d, r):
    i = d.get(r, 0) if d.cols[0]["type"] == "string" and not d.cols[0]["array"] else str(r)
    if t == "CurrencyItems":
        return ref(d, r, "BaseItemType", "BaseItemTypes")
    if t == "ActiveSkills":
        return d.get(r, "DisplayedName")
    if t == "GemEffects":
        return gem_names().get(r) or i
    if t == "QuestStates":
        return ref(d, r, "Quest", "Quest")
    if t == "NPCTalk":
        return ref(d, r, "NPCKey", "NPCs")
    if t == "KeywordPopups":
        return f"{i} ({d.get(r, 'Term')})"
    if t == "BuffDefinitions":
        return d.get(r, "Name") or i
    if t in ("NPCTextAudio", "NPCTalkDialogueTextAudio", "CharacterTextAudio"):
        a = audio(d, r)
        who = speaker(a) if "/4.0/" in a or REUSED_POE1.search(a) else ""
        if not who:
            nc = "NPC1" if d.has("NPC1") else "NPCs" if d.has("NPCs") else None
            who = (ref(d, r, nc, "NPCs") if nc else "") or re.split(r"[_ ]|(?<=[a-z])(?=[A-Z])", i)[0]
        return f"{who}|{i}|{act(a)}"
    if t == "FlavourText":
        return flav_owner().get(r, i)
    if t in ("ClientStrings", "ClientStrings2"):
        return i
    name = d.get(r, "Name") if d.has("Name") and d.cols[d.col("Name")]["type"] == "string" else i
    return f"{t}: {name}"


@lru_cache(None)
def flav_owner():
    out = {}
    b = table("BaseItemTypes")
    for r in range(b.rows):
        f = b.get(r, "FlavourText")
        if f is not None:
            out.setdefault(f, b.get(r, "Name"))
    k = table("KeywordPopupItemReference")
    for r in range(k.rows):
        f = k.get(r, "FlavourText")
        if f is not None:
            out.setdefault(f, ref(k, r, "UniqueName", "Words", "Text") or ref(k, r, "BaseItemType", "BaseItemTypes"))
    return out


def row_ok(group, t, d, r, s):
    if t in ("ClientStrings", "ClientStrings2"):
        i = d.get(r, 0)
        return not SKIP_UI.match(i) and not LEGACY_UI.match(i)
    if t == "CurrencyItems":
        b = table("BaseItemTypes")
        k = d.get(r, 0)
        return not (LEGACY_CUR.search(b.get(k, 4)) or LEGACY_CUR_PATH.search(b.get(k, 0)))
    if t == "ActiveSkills":
        return not DNT.search(d.get(r, 1))
    if t == "KeywordPopups":
        return d.get(r, 0) != "Test" and not DNT.search(d.get(r, 1))
    if t == "BuffDefinitions":
        return not d.get(r, "Invisible") and not DNT.search(d.get(r, 4))
    if t == "MonsterVarieties":
        return not d.get(r, "BossHealthBar") and "," not in s
    if t in ("NPCTextAudio", "NPCTalkDialogueTextAudio", "CharacterTextAudio"):
        i = d.get(r, 0)
        return "UNUSED" not in i and dialogue_group(t, i, audio(d, r)) == group
    if t == "GrantedEffectLabels":
        return bool(d.get(r, "Show"))
    if t == "FlavourText":
        return r in flav_owner() or not LEGACY_FLAV.match(d.get(r, 0))
    return True


def rows(group, t, cols):
    """Yield (row, col, pointer, text) for every translatable cell."""
    d = table(t)
    for c in cols:
        c = d.col(c)
        for r, _, p, s in d.strings(c):
            if s and clean(s) and row_ok(group, t, d, r, s):
                yield r, c, p, s


def csd_files(patterns):
    files = all_csd()
    return [f for pat in patterns for f in files if fnmatch.fnmatch(f, f"data/statdescriptions/{pat}.csd")]


@lru_cache(None)
def live_stats():
    s, p = table("Stats"), table("PassiveSkills")
    return {s.get(x, 0) for r in range(p.rows) for x in p.get(r, "Stats")}


LEGACY_DOMAINS = {12, 13, 15, 18, 19, 20, 21, 23, 24, 25, 34}
LEGACY_TABLES = re.compile(r"^(Blight|Heist|Delve|Bestiary|Betrayal|Harvest|PassiveSkillMastery|Affinities|ModType|Synthesis|Legion|Sentinel|Hellscape|Pantheon|Labyrinth)")


@lru_cache(None)
def stat_usage():
    """stat id -> True if used by PoE2 content, False if only used by PoE1 leftovers."""
    s = table("Stats")
    sid = [s.get(r, 0) for r in range(s.rows)]
    use = {}
    m = table("Mods")
    for r in range(m.rows):
        ok = m.get(r, "Domain") not in LEGACY_DOMAINS
        for n in range(1, 9):
            x = m.get(r, f"Stat{n}")
            if x is not None:
                use[sid[x]] = use.get(sid[x], False) or ok
    for t, tb in schema().items():
        cs = [i for i, c in enumerate(tb["columns"]) if (c.get("references") or {}).get("table") == "Stats"]
        if not cs or t in ("Stats", "Mods") or not (en_root() / dat_rel(t)).exists():
            continue
        try:
            d = Dat(t)
        except ValueError:
            continue
        ok = not LEGACY_TABLES.match(t)
        for r in range(d.rows):
            for c in cs:
                v = d.get(r, c)
                for x in v if isinstance(v, list) else [v]:
                    if x is not None and x < len(sid):
                        use[sid[x]] = use.get(sid[x], False) or ok
    return use


def csd_ok(rel, b, q):
    if not clean(q):
        return False
    if rel.endswith(("/stat_descriptions.csd", "/atlas_stat_descriptions.csd")):
        u = [stat_usage().get(i) for i in b.ids]
        if True not in u and (False in u or "Turkish" in b.langs):
            return False
    if rel.endswith(("/stat_descriptions.csd", "/atlas_stat_descriptions.csd")) and "Turkish" in b.langs \
            and LEGACY_STAT.search(q) and not any(i in live_stats() for i in b.ids):
        return False
    return True


def main(only=()):
    cfg = load(VI / "columns.json")
    seen_csd = set()
    report = Counter()
    for g, spec in cfg["groups"].items():
        if only and g not in only:
            continue
        out = {}
        for t, cols in spec["tables"].items():
            if not (en_root() / dat_rel(t)).exists():
                continue
            try:
                d = table(t)
            except ValueError as e:
                print("SKIP", e)
                continue
            for r, c, _, s in rows(g, t, cols):
                if s not in out:
                    out[s] = context(t, d, r)
        if g in ("story", "barks"):
            # group by act, then keep each speaker together, preserving order inside
            home = {}
            for v in out.values():
                who, _, a = v.split("|")
                who = who.split("_")[0]
                home[who] = min(home.get(who, a), a)
            out = dict(sorted(out.items(), key=lambda kv: (home[kv[1].split("|")[0].split("_")[0]],
                                                           kv[1].split("|")[0].split("_")[0])))
        save(WORK / "src" / f"{g}.json", out)
        print(f"{g:12} {len(out):6} {sum(map(len, out)):8}")
    for g, spec in ({} if only else cfg["csd"]).items():
        out = {}
        for rel in csd_files(spec["files"]):
            stem = rel.rsplit("/", 1)[1][:-4].replace("_stat_descriptions", "").replace("stat_descriptions", "stat")
            for b in Csd(rel).blocks:
                if not b.ids:
                    continue
                fr = b.quotes("French") or b.quotes("German")
                for n, q in enumerate(b.quotes()):
                    if q in out or q in seen_csd:
                        continue
                    if not csd_ok(rel, b, q):
                        report[g] += 1
                        continue
                    out[q] = f"{stem}:{b.ids[0]}" + (f" || {fr[n]}" if n < len(fr) else "")
        seen_csd |= set(out)
        save(WORK / "src" / f"{g}.json", out)
        print(f"{g:12} {len(out):6} {sum(map(len, out)):8}  skipped {report[g]}")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
