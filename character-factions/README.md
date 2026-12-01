# Character factions from the game data

Which faction each character of the base game spawns in, worked out from Kenshi's own data files, for kenshi.wiki's character fact boxes ([mattresspad/kenshi-wiki#68](https://github.com/mattresspad/kenshi-wiki/issues/68)).

## Files

- `kenshi_character_factions.py`: the extraction script. Python 3.8 or later, nothing to install. It reads the four core data files straight from a Kenshi install, merges them in load order the way the game's loader does, and writes one entry per character: every squad template that places it, the faction that squad spawns in, and how that faction was reached, with record string IDs throughout (United Cities' string ID really is `defaultEmpireFactionSID`).
- `character-factions.json`: its output for Kenshi 1.0.68 with no mods.

Run it with `python kenshi_character_factions.py "<Kenshi folder>" --out character-factions.json`. Add `--validate "<save folder>" ...` to check the result against saves made by the game (read only).

## The data it was run on

Kenshi 1.0.68 (Steam), no mods. The script prints the SHA-256 of each file it reads:

| File | SHA-256 |
| --- | --- |
| `data/gamedata.base` | `ea6130f4b0d973862d4dd84e26f1b2fc6202212c64a61f267fc6f151f07319d4` |
| `data/Newwworld.mod` | `34bf2754933bac39870dcb09b826e1ae0ab896b23092c2ffb99918cfe4ffd211` |
| `data/Dialogue.mod` | `323e129649994c05e02cb93fa2e258baf31eada53487db790767d1ac6ea20fa1` |
| `data/rebirth.mod` | `23b4a8cc214badbb04c3e28c1a082f20e759c96510cc2a7ffd6ff2663e849689` |

The output `character-factions.json` has SHA-256 `5930b08a25ad0314b97d6ed63c41738262d060022053873028c4e1a3b0f425d1`; the same files give the same output byte for byte.

## How a faction is worked out

A character's faction is the faction of the squad it spawns in. For a squad template:

1. its own `faction`, if it names one;
2. else the faction of the town that places it (the town's `residents`, `bar squads`, `default resident` or `roaming squads`; the same lists on a faction record place it in that faction's towns). A campaign's `squads to use` take the faction that lists the campaign;
3. else, for a squad that spawns outside towns (a biome's or road's `spawns` or `homeless spawns`), the first faction in load order whose `squads` or `squad default` lists it, else Wildlife.

A housemate squad always takes its home squad's faction. Slave, prisoner and "choose from" squads with no faction of their own take the faction of the squad they belong to. A template nothing refers to never spawns. Squads in a new-game start are the player's.

A town can have world-state versions (its `override town` list), each used while its `world state` conditions hold; a squad such a version places takes that version's faction. In the tables below, a condition reads "true" or "false" from the first value on the version's `world state` reference (1 or 0). That reading matches the conditions the wiki's own pages give for those town versions (Sho-Battai/Empire Peasants, Squin/Kral's Chosen).

## Checked against saves

The `--validate` check was run on six saves made by the original game, 1.0.68, with no mods changing squads or factions (two long games from other players, re-saved with no mods; four short test games). Each saved squad (a `PLATOON` record in `quick.save`) names its template and the faction the game gave it. All 926 non-player squads from base-game templates, covering 257 different templates, were saved with a faction the rules above give. Not counted: the player's own 13 squads and one squad from a test mod. The saves are not published.

## Limitations

- None of the checked squads came from a world-state version of a town, so factions reached that way rest on the rule alone (a squad a town places takes the town's faction), which the saves confirm only for towns in their usual state.
- For nine characters, the character record names a different faction from the squad they spawn in: Lady Kana, Slave Mistress Grace and Slave Mistress Ren (record Slave Traders, squad Traders Guild), Finch and Iyo (Tech Hunters, squad Machinists), Band of Bones and Tora The Fearless (Shek Kingdom, squad Band of Bones), Noble Hunter (Traders Guild, squad United Cities), and Goat Herder (Deadcat, squad Nomads). Which one the game shows has not been checked.
- A building's own `spawns` take the faction of the town the building stands in, which the records do not name, so they are left out. It affects 7 templates; the 8 characters in them all spawn in other squads too.
- One campaign (`64607-rebirth.mod`, "FORCES- dustbandit") is listed by no faction, so its squad's faction is left unresolved (`UNRESOLVED` in the output). It affects Dust Bandit, Dust Boss and Dust Bandit Bowman, who also spawn as Dust Bandits elsewhere.
- The data is 1.0.68 only, and says nothing about characters in earlier versions.

## The pilot pages

Every squad template that places each character of the pilot pull request, with the faction reached and how. "As" is the squad template's list the character is in.

### Tinfist (`59030-Dialogue.mod`, record "Tinfist")

| Squad template | As | Faction | How it was resolved |
| --- | --- | --- | --- |
| tinfist hq (`62175-rebirth.mod`) | leader | Anti-Slavers (`58229-Dialogue.mod`) | placed by town 52160-Newwworld.mod "Spring" (residents) |

### Hamut (`10520-Dialogue (10).mod`, record "Hamut")

| Squad template | As | Faction | How it was resolved |
| --- | --- | --- | --- |
| Recruits list Empire (`13242-Escapes.mod`) | choosefrom list | Drifters (`51707-rebirth.mod`) | own faction |
| Hamut (`56022-Dialogue.mod`) | squad | Drifters (`51707-rebirth.mod`) | own faction |
| Recruits list Empire copy Catun (`98228-__March 18.mod`) | choosefrom list | Drifters (`51707-rebirth.mod`) | own faction |
| Recruits list Empire (malnourished) (`1533549-__world reactions Slavers.mod`) | choosefrom list | Drifters (`51707-rebirth.mod`) | own faction |

### Bounty Hunter (`14506-gamedata.base`, record "Bounty Hunter")

| Squad template | As | Faction | How it was resolved |
| --- | --- | --- | --- |
| Bounty hunters wandering between towns (`5337-gamedata.base`) | leader | Bounty Hunters (`14508-gamedata.base`) | own faction |
| Bounty hunters wandering between towns (`5337-gamedata.base`) | squad | Bounty Hunters (`14508-gamedata.base`) | own faction |
| Bounty hunter camp for bugmaster (`51389-rebirth.mod`) | squad | Bounty Hunters (`14508-gamedata.base`) | placed by town 51387-rebirth.mod "Bounty Hunter Camp" (roaming squads) |
| Bounty hunters  (`95749-rebirth.mod`) | leader | Bounty Hunters (`14508-gamedata.base`) | own faction |
| Bounty hunters  (`95749-rebirth.mod`) | squad | Bounty Hunters (`14508-gamedata.base`) | own faction |

### Waystation Barman (`44860-rebirth.mod`, record "Barman waystation")

| Squad template | As | Faction | How it was resolved |
| --- | --- | --- | --- |
| Adventurer Waystation Bar (`44856-rebirth.mod`) | leader | Tech Hunters (`1233-gamedata.base`) | placed by town 44854-rebirth.mod "Waystation" (residents) |
| Adventurer Waystation Bar (`44856-rebirth.mod`) | leader | Tech Hunters (`1233-gamedata.base`) | placed by town 49386-rebirth.mod "World's End" (residents) |
| Adventurer Waystation Bar (`44856-rebirth.mod`) | leader | Tech Hunters (`1233-gamedata.base`) | placed by town 55656-rebirth.mod "Black Scratch" (residents) |
| Adventurer Waystation Bar (`44856-rebirth.mod`) | leader | Tech Hunters (`1233-gamedata.base`) | placed by town 58704-rebirth.mod "Waystation Four" (residents) |
| Adventurer Waystation Bar (`44856-rebirth.mod`) | leader | Anti-Slavers (`58229-Dialogue.mod`) | placed by town 1532827-rebirth.mod "The Free City" (residents); world-state version of Free Settlement, when "Tinfist is not alive" is false, "Tengu ok" is false, "Longen is alive" is false |
| Adventurer Waystation Bar (`44856-rebirth.mod`) | leader | Anti-Slavers (`58229-Dialogue.mod`) | placed by town 52160-Newwworld.mod "Spring" (residents) |

### Baker (`56138-rebirth.mod`, record "Baker")

| Squad template | As | Faction | How it was resolved |
| --- | --- | --- | --- |
| bakery UC (`56137-rebirth.mod`) | leader | Empire Peasants (`51646-Dialogue.mod`) | placed by town 1532914-__world reactions NE.mod "Sho-Battai (override) prosperous" (residents); world-state version of Sho-Battai, when "Tengu ok" is false, "Lord Nagata is alive" is false, "Boss Simion is alive" is true |
| bakery UC (`56137-rebirth.mod`) | leader | United Cities (`defaultEmpireFactionSID`) | placed by town 1078-gamedata.base "Heft" (residents) |
| bakery UC (`56137-rebirth.mod`) | leader | United Cities (`defaultEmpireFactionSID`) | placed by town 1531889-rebirth.mod "Sho-Battai (override) half destroyed" (residents); world-state version of Sho-Battai, when "Lord Nagata is alive" is false, "Tengu is alive" is true |
| bakery UC (`56137-rebirth.mod`) | leader | United Cities (`defaultEmpireFactionSID`) | placed by town 1532929-__world reactions NE.mod "Stoat (override) half destroyed" (residents); world-state version of Stoat, when "Inaba is alive" is false, "Tengu is alive" is true |
| bakery UC (`56137-rebirth.mod`) | leader | United Cities (`defaultEmpireFactionSID`) | placed by town 1532930-__world reactions NE.mod "Stoat (override) half destroyed" (residents); world-state version of Stoat, when "Tengu is alive" is false, "Inaba is alive" is true |
| bakery UC (`56137-rebirth.mod`) | leader | United Cities (`defaultEmpireFactionSID`) | placed by town 1534434-__Fixes.mod "Blister Hill (override) takeover UC" (residents); world-state version of Blister Hill, when "holy phoenix okay" is false, "Esata is alive" is false, "Valtena is alive" is false, "Seta is alive" is false |
| bakery UC (`56137-rebirth.mod`) | leader | United Cities (`defaultEmpireFactionSID`) | placed by town 2601-gamedata.base "Stoat" (residents) |
| bakery UC (`56137-rebirth.mod`) | leader | United Cities (`defaultEmpireFactionSID`) | placed by town 55651-rebirth.mod "Sho-Battai" (residents) |

### Kang (`19498-Dialogue.mod`, record "Kang")

| Squad template | As | Faction | How it was resolved |
| --- | --- | --- | --- |
| Kang (`56037-Dialogue.mod`) | squad | Shek Kingdom (`11624-Dialogue (10).mod`) | placed by the towns of faction 11624-Dialogue (10).mod (bar squads) |
| Kang (`56037-Dialogue.mod`) | squad | Kral's Chosen (`51357-rebirth.mod`) | placed by town 1533323-__world reactions Shek.mod "Squin (override) takeover" (bar squads); world-state version of Squin, when "Esata is alive" is false, "Flying Bull is alive" is true, "Mukai is alive" is false |
