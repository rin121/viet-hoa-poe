import json, re
from pathlib import Path
B = Path(r"c:\Program Files (x86)\Grinding Gear Games\Path of Exile 2 - poe2_production\PoE2-VietHoa\data\vi-work\batches")
items = json.load(open(B/"lore-001.json",encoding="utf-8"))
out = json.load(open(B/"lore-001_vi.json",encoding="utf-8"))
FILLER = [" thì ", " đã ", " được ", " một ", " những ", " các ", " thật sự ", " rất ", " cũng ", " như ", " để ", " trong ", " trên ", " của ", " với ", " cho ", " từ ", " và ", " là ", " có "]
le = sum(len(e) for e in items)

def soften(vi, cap):
    vi = re.sub(r"  +"," ",vi).strip()
    for _ in range(40):
        if len(vi) <= cap: break
        old=vi
        for f in FILLER:
            if f in vi:
                vi=vi.replace(f," ",1)
                vi=re.sub(r"  +"," ",vi).strip()
                break
        else: break
        if vi==old: break
    return vi

for i,(en,vi) in enumerate(zip(items,out)):
    if len(vi)>len(en):
        out[i]=soften(vi,len(en))

lv=sum(len(v) for v in out)
print('ratio',lv/le)
if lv>le:
    for i,(en,vi) in enumerate(zip(items,out)):
        if lv<=le: break
        if len(vi)>len(en):
            out[i]=soften(vi,len(en)-1)
    lv=sum(len(v) for v in out)
    print('after2',lv/le)
open(B/"lore-001_vi.json","w",encoding="utf-8").write(json.dumps(out,ensure_ascii=False))
