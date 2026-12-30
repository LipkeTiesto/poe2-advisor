"""Shared fixtures and helpers for PoE2 Advisor unit tests."""
from __future__ import annotations

import base64
import zlib

from poe2advisor import analysis, pob

SAMPLE_XML = """<PathOfBuilding2>
<Build level="42" className="Warrior" ascendClassName="Titan" mainSocketGroup="1">
  <PlayerStat stat="Life" value="420"/>
  <PlayerStat stat="EnergyShield" value="20"/>
  <PlayerStat stat="Mana" value="210"/>
  <PlayerStat stat="Spirit" value="60"/>
  <PlayerStat stat="SpiritUnreserved" value="60"/>
  <PlayerStat stat="CombinedDPS" value="3450"/>
  <PlayerStat stat="TotalEHP" value="2500"/>
  <PlayerStat stat="FireResist" value="45"/>
  <PlayerStat stat="ColdResist" value="75"/>
  <PlayerStat stat="LightningResist" value="30"/>
  <PlayerStat stat="ChaosResist" value="-10"/>
  <PlayerStat stat="Armour" value="1200"/>
  <PlayerStat stat="Str" value="80"/>
  <PlayerStat stat="ReqStr" value="100"/>
  <PlayerStat stat="Dex" value="40"/>
  <PlayerStat stat="Int" value="30"/>
</Build>
<Tree activeSpec="1"><Spec treeVersion="1_0" nodes="4,11578"/></Tree>
<Skills activeSkillSet="1"><SkillSet id="1">
  <Skill enabled="true" slot="">
    <Gem nameSpec="Rolling Slam" skillId="RollingSlamPlayer" gemId="Metadata/Items/Gems/SkillGemRollingSlam" level="11" quality="5" enabled="true"/>
    <Gem nameSpec="Brutality" skillId="SupportBrutalityPlayer" gemId="Metadata/Items/Gems/SupportGemBrutality" level="1" quality="0" enabled="true"/>
  </Skill>
  <Skill enabled="true" slot="">
    <Gem nameSpec="Leap Slam" skillId="LeapSlamPlayer" gemId="Metadata/Items/Gems/SkillGemLeapSlam" level="8" quality="0" enabled="true"/>
  </Skill>
</SkillSet></Skills>
<Items activeItemSet="1">
  <Item id="1">Rarity: RARE
Doom Visor
Iron Helmet
Armour: 120
Item Level: 40
Implicits: 0
+42 to maximum Life
+18% to Fire Resistance</Item>
  <Item id="2">Rarity: MAGIC
Stout Boots
Rawhide Boots
Item Level: 35
Implicits: 0
10% increased Movement Speed</Item>
  <Item id="3">Rarity: RARE
Strong Band
Ruby Ring
Item Level: 40
Implicits: 1
+25% to Fire Resistance
+65 to maximum Life
+30% to Cold Resistance</Item>
  <Item id="4">Rarity: RARE
Weak Band
Iron Ring
Item Level: 20
Implicits: 1
Adds 1 to 4 Physical Damage to Attacks
+15 to maximum Life</Item>
  <ItemSet id="1">
    <Slot name="Helmet" itemId="1"/>
    <Slot name="Boots" itemId="2"/>
    <Slot name="Ring 1" itemId="3"/>
    <Slot name="Ring 2" itemId="4"/>
  </ItemSet>
</Items>
<Notes>Test build notes</Notes>
</PathOfBuilding2>"""

HELM_TEXT = """Item Class: Helmets
Rarity: Rare
Brimstone Crown
Iron Helmet
--------
Armour: 185 (augmented)
--------
Requirements:
Level: 40
Str: 72
--------
Item Level: 42
--------
+12% to Cold Resistance (implicit)
--------
+10% to Fire Resistance (rune)
--------
{ Prefix Modifier "Vigorous" (Tier: 2) }
+68(60-69) to maximum Life
+28% to Fire Resistance
+24% to Lightning Resistance
+12 to Strength
"""

RING1_TEXT = """Item Class: Rings
Rarity: Rare
Ruby Band
Ruby Ring
--------
+20% to Fire Resistance (implicit)
--------
+50 to maximum Life
"""

RING2_TEXT = """Item Class: Rings
Rarity: Rare
Sapphire Band
Sapphire Ring
--------
+20% to Cold Resistance (implicit)
--------
+45 to maximum Life
"""

SKILL_GEM_TEXT = """Item Class: Skill Gems
Rarity: Gem
Rolling Slam
--------
Level: 11
"""

SUPPORT_GEM_TEXT = """Item Class: Support Gems
Rarity: Gem
Brutality
--------
Level: 1
"""

def _encode_pob(xml_text: str) -> str:
    return base64.urlsafe_b64encode(zlib.compress(xml_text.encode("utf-8"))).decode("ascii")

def _sample_analysis_no_tree() -> analysis.Analysis:
    b = pob.parse(SAMPLE_XML)
    b.nodes = []
    return analysis.analyze(b)

THIEFS_TORMENT_TEXT = """Item Class: Rings
Rarity: Unique
Thief's Torment
Emerald Ring
--------
+140 to Accuracy Rating (implicit)
--------
35% increased Rarity of Items found
+14% to all Elemental Resistances
Gain 25 Life per Enemy Hit with Attacks
Gain 15 Mana per Enemy Hit with Attacks
Can't use other Rings
50% reduced Duration of Curses on you
"""

BRINGER_OF_RAIN_TEXT = """Item Class: Helmets
Rarity: Unique
The Bringer of Rain
Iron Helmet
--------
Armour: 420
--------
Can't use Body Armour
You can wield Two-Handed Axes, Maces and Swords in one hand
"""

QUARTERSTAFF_TEXT = """Item Class: Quarterstaves
Rarity: Rare
Storm Stick
Quarterstaff
--------
Physical Damage: 50-90
"""

BOW_TEXT = """Item Class: Bows
Rarity: Rare
Wind Bow
Shortbow
--------
Physical Damage: 30-55
"""

TWO_HAND_MACE_TEXT = """Item Class: Two Hand Maces
Rarity: Rare
Crusher
Great Maul
--------
Physical Damage: 80-120
"""

AGNAR_TEXT = """Item Class: Two Hand Swords
Rarity: Unique
Agnar
Vampiric Longsword
--------
Physical Damage: 15-25
Critical Hit Chance: 10.01%
Attacks per Second: 1.25
--------
Requirements:
Level: 9
Str: 14
Dex: 11
--------
Item Level: 60
--------
Grants Skill: Level 19 Fangs of Agnar
--------
Leeches 8.08% of Physical Damage as Life
Hits with this Weapon have 3 to 5 Added Cold Damage per Player Level
+5.01% to Critical Hit Chance
+10% to Critical Damage Bonus
Hits with this Weapon Penetrate 50% Cold Resistance against Frozen Enemies
62% increased Immobilisation Buildup
Life Leech recovers based on your Cold damage as well as Physical damage
--------
"By Agnar's runes, we will rend man's Corruption from the very earth!"
"""
