"""Generates data/vi/columns.json: the only DAT columns and CSD files that may be translated."""
from dat import VI, save

# group -> (phase, {table: [columns]})
GROUPS = {
    "keywords": (1, {"KeywordPopups": ["Term", "Definition", 4]}),
    "ui": (1, {
        "ClientStrings": ["Text", "XBoxText", "XBoxText2", "PlaystationText", 6],
        "ClientStrings2": ["Text", "XBoxText", "XBoxText2", "PlaystationText", 6],
        "ItemClasses": ["Name"], "ItemClassCategories": ["Text"], "GemTags": ["Name"],
        "CostTypes": ["FormatText"], "CombatUIPrompts": ["Description"],
    }),
    "currency": (1, {
        "CurrencyItems": ["Description", "Directions", "XBoxDirections", "DescriptionHardmode"],
        "EssenceMods": ["Text"], "EssenceTargetItemCategories": ["Text"],
        "SoulCoreStatCategories": ["Display"], "SoulCoreTypes": ["Name"], "SoulCoreLimits": ["Text"],
        "AlternateQualityTypes": ["Description"],
    }),
    "skills": (1, {
        "ActiveSkills": ["Description", "ShortDescription"], "GemEffects": ["SupportText"],
        "GrantedEffectLabels": ["Text"], "SkillCraftingData": ["Name"],
    }),
    "quests": (1, {
        "Quest": ["Name"], "QuestStates": ["Text", "Message", "MapPinsText"],
        "QuestRewardType": ["Name", "Description"], "Acts": ["UI_Title", "Description"],
        "PassiveSkillQuestStaticRewards": [2, 4], "PassiveSkills": [75],
        "NPCTalk": ["DialogueOption", "DialogueOption2"],
    }),
    "buffs": (2, {
        "BuffDefinitions": ["Name", "Description"], "BuffVisuals": ["BuffName", "BuffDescription"],
        "ArchnemesisMods": ["Name"], "CharacterPanelStats": ["Text"], "CharacterPanelTabs": ["Text"],
        "DamageCalculationTypes": ["Text"], "PassiveSkillStatCategories": ["Name"],
        "FilterSearchCategory": ["Name"], "FilterSearchOptions": ["Name"], "Tags": ["DisplayString", "UiHints"],
        "ShapeShiftForms": ["Name"], "MonsterCategories": ["Name"],
    }),
    "world": (2, {
        "Tips": ["Text", "TextXBox"], "Characters": ["Description", "TraitDescription"],
        "CharacterCreationIcons": ["Name", "Description"], "Chests": ["Name"], "MinimapIcons": ["Name"],
        "WorldMapLegends": ["Name"], "WorldAreas": ["Description"], "MonsterVarieties": ["Name"],
        "GenericItemContainer": ["Name"], "Notifications": ["Message", 4], "BackendErrors": ["Text"],
        "GamepadButtonBindAction": ["Name", "Description"], "AwardDisplay": ["Text"],
        "CompletionNotifications": ["Title", "Description"], "Commands": ["Description"],
    }),
    "endgame": (2, {
        "EndgameMapBiomes": ["Name"], "EndgameMapContent": ["Name", "Description"],
        "EndgameMapObjectives": ["ObjectiveText", "CompletionText"], "EndgameMaps": ["SpecialMapHelpText"],
        "EndgamePlayerHideoutApplyMods": ["Description"], "AtlasPassiveSkillSubTrees": ["Description"],
        "AzmeriWoodsDustType": ["Name", "Text"], "BrequelEncounterSkills": ["Description"],
        "BrequelFruitRewardTypes": ["Name", "Description", "PCPrompt", "ConsolePrompt"],
        "Expedition2Recipes": ["Description"], "Expedition2ShipNames": ["Description"],
        "ExpeditionCategory": ["Name"], "ExpeditionDeals": ["Description"], "ExpeditionRelics": ["Name"],
        "Incursion2Crafting": ["Name", "Description"], "Incursion2Medallions": ["Description"],
        "Incursion2RoomPerLevel": ["Name", "Description", "Description2"], "Incursion2Rooms": ["Name"],
        "RitualRuneTypes": ["Description"], "SanctumDefenceIcons": ["Description"],
        "SanctumFloors": ["Description"], "SanctumPersistentEffectCategories": ["Name"],
        "SanctumPersistentEffects": ["Name", "BoonDesc", "CurseDesc"], "SanctumRoomTypes": ["Description", 9],
        "SanctumSelectionDisplayOverride": ["Reward"], "RelicInventoryLayout": ["Requirement"],
        "UltimatumEncounterTypes": ["Name"], "UltimatumModifiers": ["Name", "Description"],
        "UltimatumWagerTypes": ["DisplayText"],
        "ConquerorsAtlasRecruits": ["Name", "Description"], "ConquerorsCastleUpgrades": ["Name", "Description"],
        "ConquerorsCommanders": [1, 9], "ConquerorsCurrencyTypes": ["Name", 9],
        "ConquerorsFactions": [6, "Description"], "ConquerorsMissions": ["Name", "Description"],
        "ConquerorsNotifications": [3, 4], "ConquerorsRecruits": ["Name"],
        "ConquerorsTownResources": ["Name", 6], "ConquerorsTownUpgradesLayout": [6],
        "ConquerorsTroopProperties": ["Name", "Description"], "ConquerorsTroopResistances": [2],
        "ConquerorsTroopTags": ["Name"], "ConquerorsTroopTypes": ["Name", "Description"],
    }),
    "misc": (2, {
        "Achievements": ["Description", "Objective", 18], "AchievementItems": ["Name"],
        "AchievementItemRewards": ["MessagePC", "MessageConsole"], "AchievementSetRewards": ["Message"],
        "AchievementSetsDisplay": ["Title", "Description"],
        "AdvancedCraftingBenchCustomTags": ["Tag"], "AdvancedCraftingBenchTabFilterTypes": ["Name"],
        "CraftingItemClassCategories": ["Text"], "CurrencyExchangeCategories": ["Name"],
        "BreachStashTabSubStashGroup": ["Name"], "FragmentStashTabSubStashGroup": ["Name"],
        "RelicStashTabSubGroup": ["Name"], "SocketableStashTabSubGroup": ["Name"],
        "StashAvailabilities": ["Message"], "StashTabAffinities": ["Name"], "UniqueStashTypes": ["Name"],
        "MicrotransactionCategory": ["Name", "Description"], "MicrotransactionSlot": ["Name", "SlotName"],
        "MicrotransactionSlotAdditionalDefaultOptions": [2], "MicrotransactionSkillGemEffectSlotTypes": ["Type"],
        "TieredMicrotransactionsVisuals": ["Description"], "HideoutDoodadCategory": ["Name"],
        "HideoutDoodadTags": ["Name"], "HideoutRarity": ["Text"], "MouseCursorSizeSettings": ["Description"],
        "WindowCursors": ["Description"], "MusicCategories": ["Name"], "BattlePassTracks": ["Description"],
    }),
    "story": (3, {"NPCTalkDialogueTextAudio": ["Text"], "NPCTextAudio": ["Text"]}),
    "barks": (4, {"CharacterTextAudio": ["Text"], "NPCTextAudio": ["Text"]}),
    "lore": (4, {
        "FlavourText": ["Text"], "PassiveSkills": ["FlavourText"], "AlternatePassiveSkills": ["FlavourText"],
        "Ascendancy": ["FlavourText"], "AtlasClassPassives": ["FlavourText"],
        "EndgameMaps": ["FlavourText", "SpecialMapFlavourText", 25], "Incursion2Medallions": ["FlavourText"],
        "NPCTextAudio": ["Text"],
    }),
    "cosmetics": (4, {"MtxTypes": ["Type", "Description1", "Description2", 6, 22, 24, 25]}),
}

CSD = {
    "stats": (1, ["stat_descriptions", "passive_skill_stat_descriptions", "passive_skill_aura_stat_descriptions",
                  "advanced_mod_stat_descriptions", "tablet_stat_descriptions", "map_stat_descriptions",
                  "sanctum_relic_stat_descriptions"]),
    "skillstats": (1, ["active_skill_gem_stat_descriptions", "skill_stat_descriptions", "gem_stat_descriptions",
                       "meta_gem_stat_descriptions"]),
    "stats2": (2, ["specific_skill_stat_descriptions/*", "atlas_stat_descriptions", "atlas_variant_stat_descriptions",
                   "endgame_map_stat_descriptions", "expedition_relic_stat_descriptions",
                   "expedition_relic_special_stat_descriptions", "chest_stat_descriptions",
                   "monster_stat_descriptions", "character_panel_stat_descriptions",
                   "character_panel_gamepad_stat_descriptions", "utility_flask_buff_stat_descriptions",
                   "map_temple_room_stat_descriptions"]),
}

# Columns that must never be translated (checked at pack time).
FORBIDDEN = r"^(Id|ID|Id2|Key|Script.*|Action.*|Command|EnglishCommand|Whisper|Implementation|GrantedEffect)$|File|Path|Image|Icon|Url|Link|Audio"

if __name__ == "__main__":
    save(VI / "columns.json", {
        "groups": {g: {"phase": p, "tables": t} for g, (p, t) in GROUPS.items()},
        "csd": {g: {"phase": p, "files": f} for g, (p, f) in CSD.items()},
        "forbidden": FORBIDDEN,
        "keep_english_tables": ["BaseItemTypes", "Words"],
        "skipped": {
            "schema_mismatch": ["MapPins", "ConquerorsTroopVeterancy", "DuplicantType",
                                "EndgameMapContentVisualIdentity", "EndgameQuickActionButtons",
                                "GraphicalItemExchange", "PassiveJewelArt"],
            "legacy_poe1": ["Bestiary*", "Betrayal*", "Blight*", "Delve*", "Harvest*", "Heist*", "BYOCrafting",
                            "SkillGemInfo", "AdvancedSkillsTutorial", "UITalkText", "LeagueInfo",
                            "heist_equipment/leaguestone/primordial_altar/sentinel csd"],
            "other": ["Mobile*", "KioskModeCharacterTutorials", "CreditsContent", "Realms", "Mods.Name",
                      "ShopTag", "passive_skill_variant_stat_descriptions"],
        },
    }, indent=1)
