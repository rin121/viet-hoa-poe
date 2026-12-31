"""Build data/vi/glossary.json and data/vi/keep_en.json."""
import re

from dat import VI, WORK, Dat, load, save


def names(t, col, pred=lambda d, r: True):
    d = Dat(t)
    return {d.get(r, col).strip() for r in range(d.rows) if pred(d, r)}


def main():
    src = WORK / "glossary.txt"
    if src.exists():
        raw = src.read_bytes()
        txt = raw.decode("utf-16le" if raw[1:2] == b"\0" else "utf-8")
        g = dict(l.split("=", 1) for l in txt.splitlines() if "=" in l and not l.startswith("#"))
        save(VI / "glossary.json", g, indent=1)
    g = load(VI / "glossary.json")
    low = {k.lower() for k in g} | {k.lower() + "s" for k in g}

    items = names("BaseItemTypes", "Name")
    w = Dat("Words")
    u = Dat("UniqueStashLayout")
    uniques = {w.get(u.get(r, 0), 1) for r in range(u.rows) if u.get(r, 0) is not None}
    skills = names("ActiveSkills", "DisplayedName") | names("SupportGemFamily", "Text")
    passives = names("PassiveSkills", "Name", lambda d, r: d.get(r, "IsNotable") or d.get(r, "IsKeystone"))
    classes = names("Characters", "Name") | names("Ascendancy", "Name")
    npcs = names("NPCs", "Name") | names("NPCs", "ShortName")
    bosses = names("MonsterVarieties", "Name", lambda d, r: d.get(r, "BossHealthBar"))
    areas = names("WorldAreas", "Name")
    extra = {"Wraeclast", "Oriath", "Karui", "Vaal", "Maraketh", "Ezomyte", "Ezomytes", "Azmeri", "Kalguur",
             "Kalguuran", "Ogham", "Verisium", "Path of Exile", "Path of Exile 2", "Hardcore", "Solo Self-Found",
             "Steam", "Xbox", "PlayStation", "Sekhema", "Sekhemas", "The Beast"}

    def ok(s):
        return (len(s) >= 3 and not re.search(r"[\[\]{}<>@|]", s) and s.lower() not in low
                and not re.search(r"\b(Test|Playtest|Default|NULL|Coming Soon|Random)\b", s))

    groups = {"items": items, "uniques": uniques, "skills": skills, "passives": passives, "classes": classes,
              "characters": npcs | bosses, "places": areas, "other": extra}
    save(VI / "keep_en.json", {k: sorted(s for s in v if ok(s)) for k, v in groups.items()})
    print(len(g), {k: len(v) for k, v in groups.items()})


if __name__ == "__main__":
    main()
