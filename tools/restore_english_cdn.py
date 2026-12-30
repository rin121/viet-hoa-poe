# -*- coding: utf-8 -*-
from __future__ import annotations
import os, shutil, subprocess, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CDN = ROOT / 'data' / 'cdn-en'
BUNDLES = CDN / 'Bundles2'
BACKUP = ROOT / 'backup-ggpk'
SOURCE = ROOT / 'data' / 'source-dat'
EXE = ROOT / 'tools' / 'CdnExtract' / 'bin' / 'Release' / 'net8.0' / 'CdnExtract.exe'
PATCH = '1.0.1.2.2'
BASE = f'https://patch-poe2.poecdn.com/{PATCH}/Bundles2/'

FILES = [
    'Data/Balance/ClientStrings.datc64',
    'Data/Balance/BaseItemTypes.datc64',
    'Data/Balance/CurrencyItems.datc64',
    'Data/Balance/ItemClasses.datc64',
    'Data/Balance/Words.datc64',
    'Data/Balance/FlavourText.datc64',
    'Data/Balance/NPCTextAudio.datc64',
    'Data/Balance/NPCTalkDialogueTextAudio.datc64',
    'Data/Balance/CharacterTextAudio.datc64',
    'Data/Balance/Quest.datc64',
    'Data/Balance/QuestStates.datc64',
    'Data/Balance/NPCTalk.datc64',
    'Data/Balance/UITalkText.datc64',
    'Data/Balance/ActiveSkills.datc64',
    'Data/StatDescriptions/stat_descriptions.csd',
    'Data/StatDescriptions/gem_stat_descriptions.csd',
    'Data/StatDescriptions/skill_stat_descriptions.csd',
    'Data/StatDescriptions/active_skill_gem_stat_descriptions.csd',
    'Data/StatDescriptions/passive_skill_stat_descriptions.csd',
    'Data/StatDescriptions/atlas_stat_descriptions.csd',
    'Data/StatDescriptions/map_stat_descriptions.csd',
    'Data/StatDescriptions/chest_stat_descriptions.csd',
    'Data/StatDescriptions/monster_stat_descriptions.csd',
]

def download(rel: str) -> Path:
    dest = BUNDLES.joinpath(*rel.split('/'))
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    print('download', rel, flush=True)
    urllib.request.urlretrieve(BASE + rel, dest)
    return dest

def main() -> int:
    BUNDLES.mkdir(parents=True, exist_ok=True)
    idx = BUNDLES / '_.index.bin'
    if not idx.exists():
        download('_.index.bin')
    probe = subprocess.run([str(EXE), str(BUNDLES), str(CDN), *FILES], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(probe.stdout)
    needed = []
    for line in (probe.stdout or '').splitlines():
        if line.startswith('HIT') and 'bundle=' in line:
            bundle = line.split('bundle=',1)[1].split()[0]
            needed.append(bundle)
        if line.startswith('NEED_BUNDLE'):
            needed.append(line.split()[1])
    for b in sorted(set(needed)):
        download(b)
    run = subprocess.run([str(EXE), str(BUNDLES), str(CDN), *FILES], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(run.stdout)
    if run.returncode != 0:
        print(run.stderr)
        return run.returncode
    SOURCE.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    for rel in FILES:
        name = rel.replace('/', '_')
        src = CDN / name
        if not src.exists():
            print('missing extracted', name)
            return 1
        shutil.copy2(src, SOURCE / name)
        shutil.copy2(src, BACKUP / name)
        print('restored', name, src.stat().st_size)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
