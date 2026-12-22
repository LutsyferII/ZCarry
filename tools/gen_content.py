#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Generate ZCarry content from a single source of truth.

Writes:
  Public/ZCarry/Stats/Generated/Data/Object.txt
  Public/ZCarry/Stats/Generated/Data/Passive.txt
  Public/ZCarry/Stats/Generated/Data/Status_BOOST.txt
  Public/ZCarry/RootTemplates/<Name>_<MapKey>.lsx
      (own packs/essences + overrides of the 15 vanilla OBJ_Backpack templates
       carrying the OnUse upgrade marker action)
  tools/loca/en.tsv, tools/loca/ru.tsv
  Mods/ZCarry/ScriptExtender/Lua/Server/ZCarry_Data.lua

GUIDs are deterministic (uuid5 of the mod UUID), so re-running is safe.
"""
import os
import uuid
import json
import shutil
from xml.sax.saxutils import quoteattr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_UUID = '14f1ac3a-72b7-4874-8030-b86f55b2f11f'
NS = uuid.UUID(MOD_UUID)

PUBLIC = os.path.join(ROOT, 'Public', 'ZCarry')
STATS_DATA = os.path.join(PUBLIC, 'Stats', 'Generated', 'Data')
RT_DIR = os.path.join(PUBLIC, 'RootTemplates')
LOCA_DIR = os.path.join(ROOT, 'tools', 'loca')
LUA_SERVER = os.path.join(ROOT, 'Mods', 'ZCarry', 'ScriptExtender', 'Lua', 'Server')
VANILLA_BACKPACKS_JSON = os.path.join(ROOT, 'tools', 'vanilla_backpacks.json')

BASE_LOOT = 'c9e45e5a-f089-480b-ab3a-7f5f76dccc3b'
ORIG_FILE_VERSION = '144115207403209032'

# Ground appearance (see DESIGN.md §11, BG3_MECHANICS.md §8-9).
# PhysicsTemplate: vanilla LOOT_GEN_Backpack_A_Posed_A (ground item capsule for backpacks).
PHYSICS_BACKPACK = 'de76c98f-f1af-fbb2-fdc0-ff122f04c99a'
# The image-to-3D meshes are ~1 unit in size; 0.5 makes a dropped pack ~0.5 m tall.
PACK_WORLD_SCALE = 0.5
# Essence drops share one small ground mesh (Drop.dae). Its real world size is
# baked into the GR2 (DROP_MESH_HEIGHT = 0.14 m in tools/build_models.py), so no
# RT Scale is written for drops: RT Scale turned out unreliable for dropped
# items (old item instances keep the scale they were created with, so 0.14 and
# 0.03 both rendered full-size). Same tested physics template.
PHYSICS_DROP = PHYSICS_BACKPACK


def guid(key):
    return str(uuid.uuid5(NS, 'ZCarry:' + key))


def hform(g):
    return 'h' + g.replace('-', 'g')


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------
# bonus percentages: mult - 1 in percent, rounded
PACKS = [
    dict(
        key='T1', stats='OBJ_ZC_Pack_T1', rt='ZC_Pack_T1', passive='ZC_PACK_T1',
        mult=1.15, icon='Item_ZCarry_T1', rarity='Uncommon', weight='0.5', value='80',
        name_en='Patched Haversack', name_ru='Латаная котомка',
        desc_en=(
            "A patched haversack stitched from scrap leather and thick cloth, with a single "
            "spider-silk seam that never tears.<br><br>"
            "Carrying capacity increased by 15% while this pack is carried. Only the strongest "
            "pack you carry applies.<br><br>"
            "Obtained: right-click Use an empty Backpack while carrying Rope and a Spider "
            "Gland.<br><br>"
            "Upgrade: right-click Use this empty pack while carrying Wood Bark and a Purple "
            "Fluorite Shard to turn it into a Crystalbound Haversack."
        ),
        desc_ru=(
            "Латаная котомка из обрезков кожи и плотной ткани, сшитая единственным швом из "
            "паучьего шелка, который не рвётся.<br><br>"
            "Грузоподъёмность увеличена на 15%, пока этот рюкзак при вас. Действует только "
            "самый сильный рюкзак из тех, что вы несёте.<br><br>"
            "Получение: ПКМ по пустому рюкзаку → «Использовать», имея при себе Верёвку и "
            "Паутинную железу.<br><br>"
            "Улучшение: ПКМ → «Использовать» эту пустую котомку, имея Древесную кору и Осколок "
            "фиолетового флюорита, чтобы превратить её в Кристальную котомку."
        ),
    ),
    dict(
        key='T2', stats='OBJ_ZC_Pack_T2', rt='ZC_Pack_T2', passive='ZC_PACK_T2',
        mult=1.28, icon='Item_ZCarry_T2', rarity='Uncommon', weight='0.5', value='160',
        name_en='Crystalbound Haversack', name_ru='Кристальная котомка',
        desc_en=(
            "A reinforced haversack whose seams are braided with bark fibre and set with a "
            "glowing purple fluorite shard.<br><br>"
            "Carrying capacity increased by 28% while this pack is carried. Only the strongest "
            "pack you carry applies.<br><br>"
            "Obtained: right-click Use an empty Patched Haversack while carrying Wood Bark and "
            "a Purple Fluorite Shard.<br><br>"
            "Upgrade: right-click Use this empty pack while carrying a Shadowroot Sac and a "
            "Divine Bone Shard to turn it into a Bonebound Haversack."
        ),
        desc_ru=(
            "Укреплённая котомка, швы которой переплетены древесным волокном и украшены "
            "светящимся осколком фиолетового флюорита.<br><br>"
            "Грузоподъёмность увеличена на 28%, пока этот рюкзак при вас. Действует только "
            "самый сильный рюкзак из тех, что вы несёте.<br><br>"
            "Получение: ПКМ по пустой Латаной котомке → «Использовать», имея Древесную кору и "
            "Осколок фиолетового флюорита.<br><br>"
            "Улучшение: ПКМ → «Использовать» эту пустую котомку, имея Мешочек тенекорня и "
            "Осколок божественной кости, чтобы превратить её в Костяную котомку."
        ),
    ),
    dict(
        key='T3', stats='OBJ_ZC_Pack_T3', rt='ZC_Pack_T3', passive='ZC_PACK_T3',
        mult=1.45, icon='Item_ZCarry_T3', rarity='Rare', weight='0.5', value='320',
        name_en='Bonebound Haversack', name_ru='Костяная котомка',
        desc_en=(
            "A grim haversack bound with shadowroot and bone, its clasps carved from a divine "
            "bone shard that lightens the load it holds.<br><br>"
            "Carrying capacity increased by 45% while this pack is carried. Only the strongest "
            "pack you carry applies.<br><br>"
            "Obtained: right-click Use an empty Crystalbound Haversack while carrying a "
            "Shadowroot Sac and a Divine Bone Shard.<br><br>"
            "Upgrade: right-click Use this empty pack with Behir Scales and a Wyvern Stinger "
            "(Scaled Haversack), or with Infernal Iron and Mithral Ore (Harness of the Scorched)."
        ),
        desc_ru=(
            "Мрачная котомка, обвитая тенекорнем и костью; её застёжки вырезаны из осколка "
            "божественной кости, облегчающей ношу.<br><br>"
            "Грузоподъёмность увеличена на 45%, пока этот рюкзак при вас. Действует только "
            "самый сильный рюкзак из тех, что вы несёте.<br><br>"
            "Получение: ПКМ по пустой Кристальной котомке → «Использовать», имея Мешочек "
            "тенекорня и Осколок божественной кости.<br><br>"
            "Улучшение: ПКМ → «Использовать» эту пустую котомку с Чешуёй бехира и Жалом "
            "виверны (Чешуйчатый вьюк) либо с Адским железом и Мифрильной рудой (Сбруя "
            "Обугленного)."
        ),
    ),
    dict(
        key='T4', stats='OBJ_ZC_Pack_T4', rt='ZC_Pack_T4', passive='ZC_PACK_T4',
        mult=1.65, icon='Item_ZCarry_T4', rarity='VeryRare', weight='0.5', value='640',
        name_en='Scaled Haversack', name_ru='Чешуйчатый вьюк',
        desc_en=(
            "A scaled haversack reinforced with behir hide and pinned with a wyvern's stinger, "
            "built to carry a hunter's kill without strain.<br><br>"
            "Carrying capacity increased by 65% while this pack is carried. Only the strongest "
            "pack you carry applies.<br><br>"
            "Obtained: right-click Use an empty Bonebound Haversack while carrying Behir Scales "
            "and a Wyvern Stinger.<br><br>"
            "Upgrade: right-click Use this empty pack while carrying Xorn Scales and a Cloud "
            "Giant Finger to turn it into Titan's Haversack."
        ),
        desc_ru=(
            "Чешуйчатый вьюк, укреплённый шкурой бехира и застёгнутый жалом виверны; он создан, "
            "чтобы нести охотничью добычу без усилий.<br><br>"
            "Грузоподъёмность увеличена на 65%, пока этот рюкзак при вас. Действует только "
            "самый сильный рюкзак из тех, что вы несёте.<br><br>"
            "Получение: ПКМ по пустой Костяной котомке → «Использовать», имея Чешую бехира и "
            "Жало виверны.<br><br>"
            "Улучшение: ПКМ → «Использовать» этот пустой вьюк, имея Чешую зорна и Палец "
            "облачного великана, чтобы превратить его во Вьюк титана."
        ),
    ),
    dict(
        key='T5', stats='OBJ_ZC_Pack_T5', rt='ZC_Pack_T5', passive='ZC_PACK_T5',
        mult=1.90, icon='Item_ZCarry_T5', rarity='Legendary', weight='0.5', value='1200',
        name_en="Titan's Haversack", name_ru='Вьюк титана',
        desc_en=(
            "A colossal pack plated with xorn scales and clasped with the finger of a cloud "
            "giant, striding the line between burden and boast.<br><br>"
            "Carrying capacity increased by 90% while this pack is carried. Only the strongest "
            "pack you carry applies.<br><br>"
            "Obtained: right-click Use an empty Scaled Haversack while carrying Xorn Scales and "
            "a Cloud Giant Finger."
        ),
        desc_ru=(
            "Исполинский вьюк, обшитый чешуёй зорна и застёгнутый пальцем облачного великана; "
            "он стирает грань между ношей и хвастовством.<br><br>"
            "Грузоподъёмность увеличена на 90%, пока этот рюкзак при вас. Действует только "
            "самый сильный рюкзак из тех, что вы несёте.<br><br>"
            "Получение: ПКМ по пустому Чешуйчатому вьюку → «Использовать», имея Чешую зорна и "
            "Палец облачного великана."
        ),
    ),
    dict(
        key='T3_I', stats='OBJ_ZC_Pack_T3_I', rt='ZC_Pack_T3_I', passive='ZC_PACK_T3_I',
        mult=2.55, icon='Item_ZCarry_T3-I', rarity='VeryRare', weight='0.5', value='900',
        name_en='Harness of the Scorched', name_ru='Сбруя Обугленного',
        desc_en=(
            "A charred burlap pack sheathed in riveted infernal iron, its seams glowing with "
            "mithral filigree and heat.<br><br>"
            "Carrying capacity increased by 155% while this pack is carried. Only the strongest "
            "pack you carry applies.<br><br>"
            "Obtained: right-click Use an empty Bonebound Haversack while carrying Infernal Iron "
            "and Mithral Ore.<br><br>"
            "Upgrade: right-click Use this empty pack while carrying Enriched Infernal Iron and "
            "a Soul Coin to turn it into an Enriched Iron Spine.<br><br>"
            "Moral cost: Infernal Iron is one of Karlach's upgrades, and Mithral Ore is limited "
            "to two per playthrough and needed at the Adamantine Forge."
        ),
        desc_ru=(
            "Обугленная котомка в клёпаных пластинах адского железа, швы которой светятся "
            "мифриловой филигранью и жаром.<br><br>"
            "Грузоподъёмность увеличена на 155%, пока этот рюкзак при вас. Действует только "
            "самый сильный рюкзак из тех, что вы несёте.<br><br>"
            "Получение: ПКМ по пустой Костяной котомке → «Использовать», имея Адское железо и "
            "Мифрильную руду.<br><br>"
            "Улучшение: ПКМ → «Использовать» эту пустую сбрую, имея Обогащенное адское железо "
            "и Монету души, чтобы превратить её в Хребет из обогащённого железа.<br><br>"
            "Цена: адское железо — одно из улучшений Карлах, а мифрильной руды за всю игру "
            "всего две, и она нужна Адамантиновой кузне."
        ),
    ),
    dict(
        key='T4_I', stats='OBJ_ZC_Pack_T4_I', rt='ZC_Pack_T4_I', passive='ZC_PACK_T4_I',
        mult=2.85, icon='Item_ZCarry_T4-I', rarity='Legendary', weight='0.5', value='1800',
        name_en='Enriched Iron Spine', name_ru='Хребет из обогащённого железа',
        desc_en=(
            "A brutal spine of blackened infernal iron and enriched-iron ribs, a bronze soul "
            "coin set into its flap with a faint green soul flame.<br><br>"
            "Carrying capacity increased by 185% while this pack is carried. Only the strongest "
            "pack you carry applies.<br><br>"
            "Obtained: right-click Use an empty Harness of the Scorched while carrying Enriched "
            "Infernal Iron and a Soul Coin.<br><br>"
            "Upgrade: right-click Use this empty pack while carrying a Hag's Hair (any ability) "
            "and a Divine Bone Shard to turn it into the Witch's Braid.<br><br>"
            "Moral cost: Enriched Infernal Iron is one of Karlach's upgrades, and Soul Coins "
            "are her fuel."
        ),
        desc_ru=(
            "Жестокий хребет из чернёного адского железа и рёбер обогащённого железа; в клапане — "
            "бронзовая монета души с призрачным зелёным пламенем.<br><br>"
            "Грузоподъёмность увеличена на 185%, пока этот рюкзак при вас. Действует только "
            "самый сильный рюкзак из тех, что вы несёте.<br><br>"
            "Получение: ПКМ по пустой Сбруе Обугленного → «Использовать», имея Обогащенное "
            "адское железо и Монету души.<br><br>"
            "Улучшение: ПКМ → «Использовать» этот пустой хребет, имея Волосы тетушки Этель "
            "(любая характеристика) и Осколок божественной кости, чтобы превратить его в "
            "Прядь ведьмы.<br><br>"
            "Цена: обогащённое адское железо — одно из улучшений Карлах, а монеты души — её топливо."
        ),
    ),
    dict(
        key='T5_I', stats='OBJ_ZC_Pack_T5_I', rt='ZC_Pack_T5_I', passive='ZC_PACK_T5_I',
        mult=3.15, icon='Item_ZCarry_T5-I', rarity='Legendary', weight='0.5', value='3600',
        name_en="Witch's Braid", name_ru='Прядь ведьмы',
        desc_en=(
            "A massive pack of overlapping infernal plates around a molten core, hung with braids "
            "of a hag's hair bound in mithral rings and spiked with divine bone.<br><br>"
            "Carrying capacity increased by 215% while this pack is carried. Only the strongest "
            "pack you carry applies.<br><br>"
            "Obtained: right-click Use an empty Enriched Iron Spine while carrying a Hag's Hair "
            "(any ability) and a Divine Bone Shard.<br><br>"
            "Moral cost: Auntie Ethel's Hair grants a permanent +1 ability score, and it can "
            "never be obtained again."
        ),
        desc_ru=(
            "Исполинский рюкзак из налегающих друг на друга пластин адского железа вокруг "
            "расплавленного ядра; с клапана свисают пряди волос ведьмы в мифриловых кольцах, а из "
            "пластин торчат шипы из божественной кости.<br><br>"
            "Грузоподъёмность увеличена на 215%, пока этот рюкзак при вас. Действует только "
            "самый сильный рюкзак из тех, что вы несёте.<br><br>"
            "Получение: ПКМ по пустому Хребту из обогащённого железа → «Использовать», имея "
            "Волосы тетушки Этель (любая характеристика) и Осколок божественной кости.<br><br>"
            "Цена: волосы тетушки Этель дают постоянный +1 к характеристике, и получить их "
            "больше негде."
        ),
    ),
]

ESSENCES = [
    dict(
        key='MURKY', stats='OBJ_ZC_Essence_Murky', rt='ZC_Essence_Murky',
        passive='ZC_ESS_MURKY', marker='ZC_MARK_MURKY', flat=1,
        icon='Item_ZCarry_E1', rarity='Common', weight='0.1', value='40',
        name_en='Murky Drop', name_ru='Мутная капля',
        desc_en=(
            "A thick grey droplet of raw essence, still warm and faintly pulsing.<br><br>"
            "Rub it into your muscles to permanently increase the user's carrying capacity by 1 kg. "
            "Stacks with other drops.<br><br>"
            "Drops occasionally from seasoned foes."
        ),
        desc_ru=(
            "Густая серая капля сырой эссенции, ещё тёплая и слабо пульсирующая.<br><br>"
            "Вотрите её в мышцы, чтобы навсегда увеличить грузоподъёмность носителя на 1 кг. "
            "Складывается с другими каплями.<br><br>"
            "Иногда выпадает из закалённых боем врагов."
        ),
    ),
    dict(
        key='DENSE', stats='OBJ_ZC_Essence_Dense', rt='ZC_Essence_Dense',
        passive='ZC_ESS_DENSE', marker='ZC_MARK_DENSE', flat=2,
        icon='Item_ZCarry_E2', rarity='Uncommon', weight='0.1', value='90',
        name_en='Dense Drop', name_ru='Плотная капля',
        desc_en=(
            "A heavy, compact bead of dark essence that leaves a tingling warmth on the skin.<br><br>"
            "Rub it into your muscles to permanently increase the user's carrying capacity by 2 kg. "
            "Stacks with other drops.<br><br>"
            "Drops occasionally from powerful foes."
        ),
        desc_ru=(
            "Тяжёлая плотная бусина тёмной эссенции, оставляющая на коже покалывающее тепло.<br><br>"
            "Вотрите её в мышцы, чтобы навсегда увеличить грузоподъёмность носителя на 2 кг. "
            "Складывается с другими каплями.<br><br>"
            "Иногда выпадает из могущественных врагов."
        ),
    ),
    dict(
        key='SPIDER', stats='OBJ_ZC_Essence_Spider', rt='ZC_Essence_Spider',
        passive='ZC_ESS_SPIDER', marker='ZC_MARK_SPIDER', flat=5,
        icon='Item_ZCarry_E3', rarity='Rare', weight='0.1', value='150',
        boss='Phase_Spider_Queen', boss_rt='6047fffd-f7d3-4956-8b7a-ef82c08f8867',
        name_en="Matriarch's Venom Drop", name_ru='Капля яда матриарха',
        desc_en=(
            "A venom-green drop of ichor sealed in amber, threaded with phase-spider silk.<br><br>"
            "Rub it into your muscles to permanently increase the user's carrying capacity by 5 kg. "
            "Stacks with other drops.<br><br>"
            "A one-time reward from the Phase Spider Matriarch."
        ),
        desc_ru=(
            "Капля ядовито-зелёного ихора в янтаре, пронизанная нитями фазового паука.<br><br>"
            "Вотрите её в мышцы, чтобы навсегда увеличить грузоподъёмность носителя на 5 кг. "
            "Складывается с другими каплями.<br><br>"
            "Разовая награда за победу над Фазовым пауком-матриархом."
        ),
    ),
    dict(
        key='GRYM', stats='OBJ_ZC_Essence_Grym', rt='ZC_Essence_Grym',
        passive='ZC_ESS_GRYM', marker='ZC_MARK_GRYM', flat=10,
        icon='Item_ZCarry_E4', rarity='VeryRare', weight='0.1', value='250',
        boss='UND_AdamantineGolem', boss_rt='fb70bad0-9438-47c3-84dc-d9c6718ca4c5',
        name_en='Drop of Mithral Blood', name_ru='Капля мифрильной крови',
        desc_en=(
            "A drop of molten mithral blood, cooling into gold-veined metal around an ember core.<br><br>"
            "Rub it into your muscles to permanently increase the user's carrying capacity by 10 kg. "
            "Stacks with other drops.<br><br>"
            "A one-time reward from Grym, guardian of the Adamantine Forge."
        ),
        desc_ru=(
            "Капля расплавленной мифрильной крови, остывающей в злато-жильный металл с тлеющим "
            "ядром.<br><br>"
            "Вотрите её в мышцы, чтобы навсегда увеличить грузоподъёмность носителя на 10 кг. "
            "Складывается с другими каплями.<br><br>"
            "Разовая награда за победу над Гримом, стражем Адамантиновой кузни."
        ),
    ),
    dict(
        key='KETHERIC', stats='OBJ_ZC_Essence_Ketheric', rt='ZC_Essence_Ketheric',
        passive='ZC_ESS_KETHERIC', marker='ZC_MARK_KETHERIC', flat=15,
        icon='Item_ZCarry_E5', rarity='VeryRare', weight='0.1', value='400',
        boss='ApostleOfMyrkul', boss_rt='760f2d17-de55-4f38-83c1-279399b22096',
        name_en='Drop of Myrkulite Blight', name_ru='Капля миркулитовой скверны',
        desc_en=(
            "A drop of Myrkulite blight, violet-black and cold, a pale skull glimmering in its "
            "depths.<br><br>"
            "Rub it into your muscles to permanently increase the user's carrying capacity by 15 kg. "
            "Stacks with other drops.<br><br>"
            "A one-time reward from Ketheric Thorm's final form."
        ),
        desc_ru=(
            "Капля миркулитовой скверны, фиолетово-чёрная и холодная; в её глубине бледным светом "
            "проступает череп.<br><br>"
            "Вотрите её в мышцы, чтобы навсегда увеличить грузоподъёмность носителя на 15 кг. "
            "Складывается с другими каплями.<br><br>"
            "Разовая награда за победу над Кетериком Тормом в его последнем облике."
        ),
    ),
    dict(
        key='RAPHAEL', stats='OBJ_ZC_Essence_Raphael', rt='ZC_Essence_Raphael',
        passive='ZC_ESS_RAPHAEL', marker='ZC_MARK_RAPHAEL', flat=25,
        icon='Item_ZCarry_E6', rarity='Legendary', weight='0.1', value='800',
        boss='LOW_Raphael_MonsterForm', boss_rt='f5e9cb22-70c4-46ba-bff8-ed9fe8dfb1c8',
        name_en='Drop of Infernal Flame', name_ru='Капля адского пламени',
        desc_en=(
            "A drop of infernal flame, crimson and impossibly hot, smouldering with soul fire.<br><br>"
            "Rub it into your muscles to permanently increase the user's carrying capacity by 25 kg. "
            "Stacks with other drops.<br><br>"
            "A one-time reward from Raphael, master of the House of Hope."
        ),
        desc_ru=(
            "Капля адского пламени, багровая и невыносимо жгучая, тлеющая огнём душ.<br><br>"
            "Вотрите её в мышцы, чтобы навсегда увеличить грузоподъёмность носителя на 25 кг. "
            "Складывается с другими каплями.<br><br>"
            "Разовая награда за победу над Рафаилом, хозяином Дома Надежды."
        ),
    ),
]

# Repeatable mass drops rolled on every non-boss enemy death (strongest rule first,
# at most one drop per kill). Keys must exist in ESSENCES without a boss binding.
# Rates confirmed by user 18.12: DENSE 5% from lvl >= 8, MURKY 10% from lvl >= 4.
# (Temporarily raised to 100% on 21.12 to verify corpse-loot placement; restored in 21.12.4.)
MASS_DROPS = [
    dict(key='DENSE', min_level=8, chance=0.05),
    dict(key='MURKY', min_level=4, chance=0.10),
]

LEVELS = [
    dict(passive='ZC_LVL_1', min_level=3, mult=1.10, icon='Item_ZCarry_T1',
         name_en='Carry Capacity I', name_ru='Грузоподъёмность I'),
    dict(passive='ZC_LVL_2', min_level=6, mult=1.20, icon='Item_ZCarry_T2',
         name_en='Carry Capacity II', name_ru='Грузоподъёмность II'),
    dict(passive='ZC_LVL_3', min_level=9, mult=1.30, icon='Item_ZCarry_T3',
         name_en='Carry Capacity III', name_ru='Грузоподъёмность III'),
    dict(passive='ZC_LVL_4', min_level=12, mult=1.40, icon='Item_ZCarry_T4',
         name_en='Carry Capacity IV', name_ru='Грузоподъёмность IV'),
]

HAG_ABILITIES = ['Strength', 'Constitution', 'Dexterity', 'Intelligence', 'Wisdom', 'Charisma']
HAG_ABILITY_RU = {
    'Strength': 'Сила', 'Constitution': 'Телосложение', 'Dexterity': 'Ловкость',
    'Intelligence': 'Интеллект', 'Wisdom': 'Мудрость', 'Charisma': 'Харизма',
}

VANILLA_BACKPACK_STATS = 'OBJ_Backpack'


def upgrade_marker(source_key):
    """Hidden marker status applied by the OnUse action on the source pack."""
    return 'ZC_MARK_UPG_' + source_key


def _mat(stats, name_en, name_ru):
    return dict(stats=list(stats), name_en=name_en, name_ru=name_ru)


# Pack upgrades: using (right-click Use, OnUsePeaceActions ActionType 7) an empty
# source pack applies its hidden marker status; Lua (ZCarry.lua) then consumes the
# source pack + one of each material via Osi.TemplateRemoveFrom and gives the result
# pack via Osi.TemplateAddTo. `VANILLA` is the base OBJ_Backpack (15 vanilla RTs
# overridden with the marker action). Routes are tried in order, first match wins:
#   * T3 has two routes (normal T4, then infernal T3_I)
#   * T4_I has six routes, one per Hag's Hair ability
UPGRADES = {
    # T1 base is vanilla OBJ_Backpack. Vanilla Rope has two crossed stats/Template
    # pairs (OBJ_Rope <-> TOOL_Rope_A / DEC_HAR_Pier_Rope_A, OBJ_Rope_Pier): accept
    # both stats ids so any Rope works.
    'VANILLA': [
        dict(result='T1', materials=[
            _mat(['OBJ_Rope', 'OBJ_Rope_Pier'], 'Rope', 'Верёвка'),
            _mat(['ALCH_Ingredient_Part_SpiderGland'], 'Spider Gland', 'Паутинная железа'),
        ]),
    ],
    'T1': [
        dict(result='T2', materials=[
            _mat(['ALCH_Ingredient_Part_WoodBark'], 'Wood Bark', 'Древесная кора'),
            _mat(['OBJ_Crystal_PurpleFluorite_Shard'], 'Purple Fluorite Shard',
                 'Осколок фиолетового флюорита'),
        ]),
    ],
    'T2': [
        dict(result='T3', materials=[
            _mat(['ALCH_Ingredient_Mushroom_ShadowrootSac'], 'Shadowroot Sac', 'Мешочек тенекорня'),
            _mat(['ALCH_Ingredient_Loot_DivineBoneShard'], 'Divine Bone Shard',
                 'Осколок божественной кости'),
        ]),
    ],
    'T3': [
        dict(result='T4', materials=[
            _mat(['ALCH_Ingredient_Loot_BehirScales'], 'Behir Scales', 'Чешуя бехира'),
            _mat(['ALCH_Ingredient_Loot_WyvernStinger'], 'Wyvern Stinger', 'Жало виверны'),
        ]),
        dict(result='T3_I', materials=[
            _mat(['OBJ_InfernalPlate'], 'Infernal Iron', 'Адское железо'),
            _mat(['UNI_PUZ_MithralOre'], 'Mithral Ore', 'Мифрильная руда'),
        ]),
    ],
    'T4': [
        dict(result='T5', materials=[
            _mat(['ALCH_Ingredient_Loot_XornScales'], 'Xorn Scales', 'Чешуя зорна'),
            _mat(['ALCH_Ingredient_Loot_CloudGiantFinger'], 'Cloud Giant Finger',
                 'Палец облачного великана'),
        ]),
    ],
    'T3_I': [
        dict(result='T4_I', materials=[
            _mat(['OBJ_InfernalPlate_B'], 'Enriched Infernal Iron', 'Обогащенное адское железо'),
            _mat(['GLO_SoulCoin'], 'Soul Coin', 'Монета души'),
        ]),
    ],
    'T4_I': [
        dict(result='T5_I', materials=[
            _mat(['QUEST_HAG_HagHair_' + _ab],
                 "Hag's Hair (%s)" % _ab,
                 'Волосы тетушки Этель (%s)' % HAG_ABILITY_RU[_ab]),
            _mat(['ALCH_Ingredient_Loot_DivineBoneShard'], 'Divine Bone Shard',
                 'Осколок божественной кости'),
        ])
        for _ab in HAG_ABILITIES
    ],
    'T5_I': [],
}
# Sources that only exist as a result are not upgrade sources.
for _sk in list(UPGRADES):
    if _sk != 'VANILLA' and not UPGRADES[_sk]:
        del UPGRADES[_sk]

# "Not enough ingredients" messages list all options for multi-route sources;
# single-route sources are built from the route material names.
UPGRADE_NEED = {
    'T3': ('Behir Scales + Wyvern Stinger, or Infernal Iron + Mithral Ore',
           'Чешуя бехира + Жало виверны или Адское железо + Мифрильная руда'),
    'T4_I': ("a Hag's Hair (any ability) + Divine Bone Shard",
             'Волосы тетушки Этель (любая характеристика) + Осколок божественной кости'),
}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def pct(mult):
    return str(int(round((mult - 1.0) * 100)))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print('  wrote', os.path.relpath(path, ROOT))


def attr_line(indent, aid, atype, value):
    return '%s<attribute id="%s" type="%s" value=%s />' % (indent, aid, atype, quoteattr(str(value)))


def fmt_float(v):
    # LSLib writes floats with a decimal comma (e.g. 1,25) and reads both forms.
    s = ('%g' % float(v))
    return s.replace('.', ',')


def onuse_lines(indent, marker, consume, include_open=False):
    """OnUsePeaceActions node (ActionType 7 = Use) applying a marker status.
    consume=True destroys the used item (essence drops); consume=False keeps it
    (pack upgrade: Lua removes the empty pack + ingredients only on success).
    include_open=True prepends ActionType 1 (Open container) so an overridden
    vanilla backpack stays openable as a container alongside the upgrade action."""
    c = 'True' if consume else 'False'
    lines = [
        indent + '<node id="OnUsePeaceActions">',
        indent + '\t<children>',
    ]
    if include_open:
        lines += [
            indent + '\t\t<node id="Action">',
            indent + '\t\t\t<attribute id="ActionType" type="int32" value="1" />',
            indent + '\t\t\t<children>',
            indent + '\t\t\t\t<node id="Attributes">',
            indent + '\t\t\t\t\t<attribute id="Animation" type="FixedString" value="" />',
            indent + '\t\t\t\t\t<attribute id="Conditions" type="LSString" value="" />',
            indent + '\t\t\t\t</node>',
            indent + '\t\t\t</children>',
            indent + '\t\t</node>',
        ]
    lines += [
        indent + '\t\t<node id="Action">',
        indent + '\t\t\t<attribute id="ActionType" type="int32" value="7" />',
        indent + '\t\t\t<children>',
        indent + '\t\t\t\t<node id="Attributes">',
        indent + '\t\t\t\t\t<attribute id="Animation" type="FixedString" value="" />',
        indent + '\t\t\t\t\t<attribute id="Conditions" type="LSString" value="" />',
        indent + '\t\t\t\t\t<attribute id="Consume" type="bool" value="%s" />' % c,
        indent + '\t\t\t\t\t<attribute id="IsHiddenStatus" type="bool" value="False" />',
        indent + '\t\t\t\t\t<attribute id="StatsId" type="FixedString" value="%s" />' % marker,
        indent + '\t\t\t\t\t<attribute id="StatusDuration" type="int32" value="-1" />',
        indent + '\t\t\t\t</node>',
        indent + '\t\t\t</children>',
        indent + '\t\t</node>',
        indent + '\t</children>',
        indent + '</node>',
    ]
    return lines


def rt_xml(name, rt_guid, stats, icon, name_h, desc_h, marker=None, consume=True,
           visual=None, physics=None, scale=None):
    """visual/physics/scale are optional ground-appearance fields (see DESIGN.md 11):
    visual  = VisualBank Resource ID GUID (custom mesh + material), else the engine
              shows a fallback cube;
    physics = PhysicsTemplate GUID (collision for a dropped item on the ground);
    scale   = uniform world scale multiplier (float)."""
    L = []
    a = L.append
    a('<?xml version="1.0" encoding="utf-8"?>')
    a('<save>')
    a('\t<version major="4" minor="0" revision="9" build="309" lslib_meta="v1,bswap_guids" />')
    a('\t<region id="Templates">')
    a('\t\t<node id="Templates">')
    a('\t\t\t<children>')
    a('\t\t\t\t<node id="GameObjects">')
    a('\t\t\t\t\t<attribute id="Description" type="TranslatedString" handle="%s" version="1" />' % desc_h)
    a('\t\t\t\t\t<attribute id="DisplayName" type="TranslatedString" handle="%s" version="1" />' % name_h)
    a('\t\t\t\t\t<attribute id="Icon" type="FixedString" value="%s" />' % icon)
    a('\t\t\t\t\t<attribute id="LevelName" type="FixedString" value="" />')
    a('\t\t\t\t\t<attribute id="MapKey" type="FixedString" value="%s" />' % rt_guid)
    a('\t\t\t\t\t<attribute id="Name" type="LSString" value="%s" />' % name)
    a('\t\t\t\t\t<attribute id="ParentTemplateId" type="FixedString" value="%s" />' % BASE_LOOT)
    if physics:
        a('\t\t\t\t\t<attribute id="PhysicsTemplate" type="FixedString" value="%s" />' % physics)
    if scale:
        a('\t\t\t\t\t<attribute id="Scale" type="float" value="%s" />' % fmt_float(scale))
    a('\t\t\t\t\t<attribute id="Stats" type="FixedString" value="%s" />' % stats)
    a('\t\t\t\t\t<attribute id="Tooltip" type="uint8" value="2" />')
    a('\t\t\t\t\t<attribute id="Type" type="FixedString" value="item" />')
    if visual:
        a('\t\t\t\t\t<attribute id="VisualTemplate" type="FixedString" value="%s" />' % visual)
    a('\t\t\t\t\t<attribute id="_OriginalFileVersion_" type="int64" value="%s" />' % ORIG_FILE_VERSION)
    if marker:
        a('\t\t\t\t\t<children>')
        L.extend(onuse_lines('\t\t\t\t\t\t', marker, consume))
        a('\t\t\t\t\t</children>')
    a('\t\t\t\t</node>')
    a('\t\t\t</children>')
    a('\t\t</node>')
    a('\t</region>')
    a('</save>')
    return '\n'.join(L) + '\n'


def vanilla_rt_xml(node_xml, marker):
    """Wrap a verbatim vanilla GameObjects template node (from
    tools/vanilla_backpacks.json) in a single-template save and inject the OnUse
    upgrade marker node (plus ActionType 1 Open so the container stays openable)
    as a direct child of GameObjects."""
    idx = node_xml.find('<children>')
    assert idx >= 0, 'vanilla backpack template has no children node'
    idx += len('<children>')
    node_xml = (node_xml[:idx] + '\n' +
                '\n'.join(onuse_lines('\t\t\t\t\t\t', marker, consume=False, include_open=True)) +
                node_xml[idx:])
    L = []
    a = L.append
    a('<?xml version="1.0" encoding="utf-8"?>')
    a('<save>')
    a('\t<version major="4" minor="0" revision="9" build="0" lslib_meta="v1,bswap_guids" />')
    a('\t<region id="Templates">')
    a('\t\t<node id="Templates">')
    a('\t\t\t<children>')
    a(node_xml)
    a('\t\t\t</children>')
    a('\t\t</node>')
    a('\t</region>')
    a('</save>')
    return '\n'.join(L) + '\n'


def lua_str(s):
    return '"%s"' % s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')


def stats_block(name, typ, using, data):
    L = ['new entry "%s"' % name, 'type "%s"' % typ, 'using "%s"' % using]
    for k, v in data:
        L.append('data "%s" "%s"' % (k, v))
    return '\n'.join(L) + '\n'


def tsv_escape(v):
    assert '\t' not in v and '\n' not in v, v
    return v


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    loca = {'en': [], 'ru': []}
    by_key = {e['key']: e for e in ESSENCES}
    for d in MASS_DROPS:
        assert d['key'] in by_key and not by_key[d['key']].get('boss_rt'), d
    assert len({e['icon'] for e in ESSENCES}) == len(ESSENCES), 'duplicate essence icons'
    assert len({e['stats'] for e in ESSENCES}) == len(ESSENCES), 'duplicate essence stats'
    assert len({e['passive'] for e in ESSENCES}) == len(ESSENCES), 'duplicate essence passives'

    def add_loc(key, en, ru):
        loca['en'].append((key, tsv_escape(en)))
        loca['ru'].append((key, tsv_escape(ru)))

    # ---- upgrade data / localized messages -------------------------------
    pack_by_key = {p['key']: p for p in PACKS}
    with open(VANILLA_BACKPACKS_JSON, encoding='utf-8') as f:
        vanilla_backpacks = json.load(f)['templates']
    assert len(vanilla_backpacks) == 15, len(vanilla_backpacks)
    assert len({v['mapkey'] for v in vanilla_backpacks}) == 15
    for skey, routes in UPGRADES.items():
        assert skey == 'VANILLA' or skey in pack_by_key, skey
        assert routes, skey
        for r in routes:
            assert r['result'] in pack_by_key, (skey, r['result'])
            assert r['materials'], (skey, r['result'])
            for m in r['materials']:
                assert m['stats'] and m['name_en'] and m['name_ru'], m

    def add_msg(tag, en, ru):
        h = hform(guid('msg:' + tag))
        add_loc(h, en, ru)
        return h

    def msg_def(tag, en, ru):
        return dict(handle=add_msg(tag, en, ru), fallback=en)

    upgrade_markers = []
    for skey in UPGRADES:
        marker = upgrade_marker(skey)
        icon = pack_by_key['T1']['icon'] if skey == 'VANILLA' else pack_by_key[skey]['icon']
        nm_g = guid('mark:' + marker + ':name')
        ds_g = guid('mark:' + marker + ':desc')
        add_loc(hform(nm_g), 'Pack Upgrade', 'Улучшение рюкзака')
        add_loc(hform(ds_g), 'Hidden marker used when upgrading a pack.',
                'Скрытый маркер улучшения рюкзака.')
        upgrade_markers.append(dict(marker=marker, source=skey, icon=icon,
                                    name_g=nm_g, desc_g=ds_g))
    upgrade_marker_by_source = {m['source']: m['marker'] for m in upgrade_markers}

    upgrade_generic = {
        'noPack': msg_def('upg:nopack', 'No matching pack found in your inventory.',
                          'Подходящий рюкзак не найден в инвентаре.'),
        'notEmpty': msg_def('upg:notempty', 'Empty the pack before upgrading it.',
                            'Рюкзак должен быть пуст перед улучшением.'),
        'ambiguous': msg_def('upg:ambig',
                             'Several identical packs found; keep only one before upgrading.',
                             'Найдено несколько одинаковых рюкзаков — оставьте один для улучшения.'),
    }
    upgrade_need = {}
    for skey, routes in UPGRADES.items():
        if skey in UPGRADE_NEED:
            need_en, need_ru = UPGRADE_NEED[skey]
        else:
            mats0 = routes[0]['materials']
            need_en = ' + '.join(m['name_en'] for m in mats0)
            need_ru = ' + '.join(m['name_ru'] for m in mats0)
        upgrade_need[skey] = msg_def(
            'upg:need:' + skey,
            'Not enough ingredients. Need %s.' % need_en,
            'Недостаточно ингредиентов. Нужно: %s.' % need_ru)
    for skey, routes in UPGRADES.items():
        result_counts = {}
        for r in routes:
            result_counts[r['result']] = result_counts.get(r['result'], 0) + 1
        for i, r in enumerate(routes):
            rp = pack_by_key[r['result']]
            r['ok'] = msg_def(
                'upg:ok:%s:%s:%d' % (skey, r['result'], i),
                'Upgraded: %s.' % rp['name_en'],
                'Улучшено: %s.' % rp['name_ru'])
            r['key'] = (r['result'] if result_counts[r['result']] == 1
                        else '%s_%d' % (r['result'], i + 1))

    # ---- ids -------------------------------------------------------------
    for p in PACKS:
        p['rt_guid'] = guid('rt:' + p['rt'])
        p['name_h'] = guid('loc:' + p['rt'] + ':name')
        p['desc_h'] = guid('loc:' + p['rt'] + ':desc')
        p['pass_name_g'] = guid('pass:' + p['passive'] + ':name')
        p['pass_desc_g'] = guid('pass:' + p['passive'] + ':desc')
        # custom ground model: VisualBank resource / material GUIDs derived from rt name;
        # the GR2 itself is built by tools/build_models.py into Generated/Public/ZCarry.
        p['visual'] = guid('visual:' + p['rt'])
        p['physics'] = PHYSICS_BACKPACK
        p['scale'] = PACK_WORLD_SCALE
        p['marker'] = upgrade_marker_by_source.get(p['key'])
    for e in ESSENCES:
        e['rt_guid'] = guid('rt:' + e['rt'])
        e['name_h'] = guid('loc:' + e['rt'] + ':name')
        e['desc_h'] = guid('loc:' + e['rt'] + ':desc')
        e['pass_name_g'] = guid('pass:' + e['passive'] + ':name')
        e['pass_desc_g'] = guid('pass:' + e['passive'] + ':desc')
        e['mark_name_g'] = guid('mark:' + e['marker'] + ':name')
        e['mark_desc_g'] = guid('mark:' + e['marker'] + ':desc')
        # custom ground model: shared Drop.dae geometry (gem-sized GR2), per-drop material/colors
        e['visual'] = guid('visual:' + e['rt'])
        e['physics'] = PHYSICS_DROP
    for lv in LEVELS:
        lv['name_g'] = guid('pass:' + lv['passive'] + ':name')
        lv['desc_g'] = guid('pass:' + lv['passive'] + ':desc')

    # ---- RootTemplates ---------------------------------------------------
    if os.path.isdir(RT_DIR):
        shutil.rmtree(RT_DIR)
    os.makedirs(RT_DIR, exist_ok=True)
    for p in PACKS:
        fn = '%s_%s.lsx' % (p['rt'], p['rt_guid'])
        write(os.path.join(RT_DIR, fn),
              rt_xml(p['rt'], p['rt_guid'], p['stats'], p['icon'], p['name_h'], p['desc_h'],
                     marker=p['marker'], consume=False,
                     visual=p.get('visual'), physics=p.get('physics'), scale=p.get('scale')))
    for e in ESSENCES:
        fn = '%s_%s.lsx' % (e['rt'], e['rt_guid'])
        write(os.path.join(RT_DIR, fn),
              rt_xml(e['rt'], e['rt_guid'], e['stats'], e['icon'], e['name_h'], e['desc_h'],
                     marker=e['marker'], consume=True,
                     visual=e.get('visual'), physics=e.get('physics'), scale=e.get('scale')))
    # Override the 15 vanilla OBJ_Backpack templates so vanilla backpacks get the
    # same OnUse upgrade marker action as our own packs (verbatim templates +
    # injected OnUsePeaceActions; Consume False so failed upgrades keep the pack).
    for v in vanilla_backpacks:
        fn = '%s_%s.lsx' % (v['name'], v['mapkey'])
        write(os.path.join(RT_DIR, fn), vanilla_rt_xml(v['xml'], upgrade_marker_by_source['VANILLA']))

    # ---- Object.txt ------------------------------------------------------
    blocks = []
    for p in PACKS:
        blocks.append(stats_block(p['stats'], 'Object', '_Loot', [
            ('RootTemplate', p['rt_guid']),
            ('Rarity', p['rarity']),
            ('Weight', p['weight']),
            ('ValueOverride', p['value']),
            ('InventoryTab', 'Misc'),
            ('MinAmount', '1'),
            ('MaxAmount', '1'),
        ]))
    for e in ESSENCES:
        blocks.append(stats_block(e['stats'], 'Object', '_Consumable', [
            ('RootTemplate', e['rt_guid']),
            ('Rarity', e['rarity']),
            ('Weight', e['weight']),
            ('ValueOverride', e['value']),
            ('InventoryTab', 'Consumable'),
            ('MinAmount', '1'),
            ('MaxAmount', '1'),
        ]))
    write(os.path.join(STATS_DATA, 'Object.txt'), '\n'.join(blocks))

    # ---- Passive.txt -----------------------------------------------------
    blocks = []
    for lv in LEVELS:
        en = 'Your carrying capacity is increased by %s%%.' % pct(lv['mult'])
        ru = 'Ваша грузоподъёмность увеличена на %s%%.' % pct(lv['mult'])
        add_loc(hform(lv['name_g']), lv['name_en'], lv['name_ru'])
        add_loc(hform(lv['desc_g']), en, ru)
        blocks.append('new entry "%s"\ntype "PassiveData"\n'
                      'data "DisplayName" "%s;1"\n'
                      'data "Description" "%s;1"\n'
                      'data "Icon" "%s"\n'
                      'data "Properties" "Highlighted"\n'
                      'data "Boosts" "CarryCapacityMultiplier(%.2f)"\n'
                      % (lv['passive'], hform(lv['name_g']), hform(lv['desc_g']), lv['icon'],
                         lv['mult']))
    for p in PACKS:
        en = 'Your carrying capacity is increased by %s%% while you carry this pack.' % pct(p['mult'])
        ru = 'Ваша грузоподъёмность увеличена на %s%%, пока этот рюкзак при вас.' % pct(p['mult'])
        add_loc(hform(p['pass_name_g']), p['name_en'], p['name_ru'])
        add_loc(hform(p['pass_desc_g']), en, ru)
        blocks.append('new entry "%s"\ntype "PassiveData"\n'
                      'data "DisplayName" "%s;1"\n'
                      'data "Description" "%s;1"\n'
                      'data "Icon" "%s"\n'
                      'data "Properties" "Highlighted"\n'
                      'data "Boosts" "CarryCapacityMultiplier(%.2f)"\n'
                      % (p['passive'], hform(p['pass_name_g']), hform(p['pass_desc_g']),
                         p['icon'], p['mult']))
    # Essence passives are display-only: flat kg is delivered by one combined dynamic
    # multiplier passive per character (the engine only applies the single highest
    # CarryCapacityMultiplier boost, so separate multiplier passives cannot stack).
    for e in ESSENCES:
        en = 'Your carrying capacity is permanently increased by %d kg.' % e['flat']
        ru = 'Ваша грузоподъёмность навсегда увеличена на %d кг.' % e['flat']
        add_loc(hform(e['pass_name_g']), e['name_en'], e['name_ru'])
        add_loc(hform(e['pass_desc_g']), en, ru)
        blocks.append('new entry "%s"\ntype "PassiveData"\n'
                      'data "DisplayName" "%s;1"\n'
                      'data "Description" "%s;1"\n'
                      'data "Icon" "%s"\n'
                      'data "Properties" "Highlighted"\n'
                      % (e['passive'], hform(e['pass_name_g']), hform(e['pass_desc_g']),
                         e['icon']))
    # Template for the hidden per-character dynamic passive created from Lua.
    dyn_name_g = guid('pass:ZC_DYN_BASE:name')
    dyn_desc_g = guid('pass:ZC_DYN_BASE:desc')
    add_loc(hform(dyn_name_g), 'Carry Capacity', 'Грузоподъёмность')
    add_loc(hform(dyn_desc_g), 'Combined carry capacity bonus.', 'Суммарный бонус к грузоподъёмности.')
    blocks.append('new entry "ZC_DYN_BASE"\ntype "PassiveData"\n'
                  'data "DisplayName" "%s;1"\n'
                  'data "Description" "%s;1"\n'
                  'data "Icon" "Item_ZCarry_T1"\n'
                  'data "Properties" "IsHidden"\n'
                  % (hform(dyn_name_g), hform(dyn_desc_g)))
    write(os.path.join(STATS_DATA, 'Passive.txt'), '\n'.join(blocks))

    # ---- Status_BOOST.txt (markers) --------------------------------------
    blocks = []
    for e in ESSENCES:
        add_loc(hform(e['mark_name_g']), e['name_en'], e['name_ru'])
        add_loc(hform(e['mark_desc_g']),
                'Permanent carry capacity bonus applied.',
                'Постоянный бонус к грузоподъёмности получен.')
        blocks.append('new entry "%s"\ntype "StatusData"\n'
                      'data "StatusType" "BOOST"\n'
                      'data "DisplayName" "%s;1"\n'
                      'data "Description" "%s;1"\n'
                      'data "Icon" "%s"\n'
                      'data "StatusPropertyFlags" '
                      '"DisableCombatlog;DisableOverhead;DisablePortraitIndicator;IgnoreResting"\n'
                      'data "StackId" "%s"\n'
                      'data "StackType" "Overwrite"\n'
                      % (e['marker'], hform(e['mark_name_g']), hform(e['mark_desc_g']),
                         e['icon'], e['marker']))
    for m in upgrade_markers:
        blocks.append('new entry "%s"\ntype "StatusData"\n'
                      'data "StatusType" "BOOST"\n'
                      'data "DisplayName" "%s;1"\n'
                      'data "Description" "%s;1"\n'
                      'data "Icon" "%s"\n'
                      'data "StatusPropertyFlags" '
                      '"DisableCombatlog;DisableOverhead;DisablePortraitIndicator;IgnoreResting"\n'
                      'data "StackId" "%s"\n'
                      'data "StackType" "Overwrite"\n'
                      % (m['marker'], hform(m['name_g']), hform(m['desc_g']),
                         m['icon'], m['marker']))
    write(os.path.join(STATS_DATA, 'Status_BOOST.txt'), '\n'.join(blocks))

    # ---- old ItemCombos.txt (Combine recipes) removed --------------------
    # Vanilla Combine is hardcoded to 2 inputs + 1 output and never showed usable
    # recipes for our 2-3 ingredient pack upgrades; crafting is now OnUse on the pack.
    # Delete any stale override file so it is not left in Public/.
    stale_combos = os.path.join(PUBLIC, 'Stats', 'Generated', 'ItemCombos.txt')
    if os.path.exists(stale_combos):
        os.remove(stale_combos)
        print('  removed', os.path.relpath(stale_combos, ROOT))

    # ---- loca (items) ----------------------------------------------------
    for p in PACKS:
        add_loc(p['name_h'], p['name_en'], p['name_ru'])
        add_loc(p['desc_h'], p['desc_en'], p['desc_ru'])
    for e in ESSENCES:
        add_loc(e['name_h'], e['name_en'], e['name_ru'])
        add_loc(e['desc_h'], e['desc_en'], e['desc_ru'])

    for lang in ('en', 'ru'):
        out = os.path.join(LOCA_DIR, lang + '.tsv')
        os.makedirs(LOCA_DIR, exist_ok=True)
        with open(out, 'w', encoding='utf-8', newline='\n') as f:
            f.write('# ZCarry localization (%s) - generated by tools/gen_content.py\n' % lang)
            for k, v in loca[lang]:
                f.write('%s\t%s\n' % (k, v))
        print('  wrote', os.path.relpath(out, ROOT), len(loca[lang]), 'entries')

    # ---- Lua data --------------------------------------------------------
    L = []
    a = L.append
    a('-- AUTO-GENERATED by tools/gen_content.py. Do not edit by hand.')
    a('local Data = {}')
    a('')
    all_passives = [lv['passive'] for lv in LEVELS] + [p['passive'] for p in PACKS] + \
                   [e['passive'] for e in ESSENCES]
    a('Data.allPassives = {')
    for x in all_passives:
        a('    "%s",' % x)
    a('}')
    a('')
    a('-- packs in priority order (best first)')
    a('Data.packs = {')
    for p in sorted(PACKS, key=lambda x: -x['mult']):
        a('    { stats = "%s", rt = "%s", passive = "%s" },' % (p['stats'], p['rt_guid'], p['passive']))
    a('}')
    a('')
    a('-- level passives, highest requirement first')
    a('Data.levelPassives = {')
    for lv in sorted(LEVELS, key=lambda x: -x['min_level']):
        a('    { level = %d, passive = "%s", mult = %.2f },' % (lv['min_level'], lv['passive'], lv['mult']))
    a('}')
    a('')
    a('-- best pack (priority order) carries its multiplier; see Data.packs above')
    a('Data.packMult = {')
    for p in sorted(PACKS, key=lambda x: -x['mult']):
        a('    %s = %.2f,' % (p['passive'], p['mult']))
    a('}')
    a('')
    a('-- hidden dynamic passive template (created from Lua with combined multiplier)')
    a('Data.dynamicTemplate = "ZC_DYN_BASE"')
    a('')
    a('-- base carry capacity = 40 + 10 * Strength kg (vanilla formula)')
    a('Data.carryBase = 40')
    a('Data.carryPerStr = 10')
    a('')
    a('Data.essences = {')
    for e in ESSENCES:
        a('    %s = { passive = "%s", marker = "%s", flat = %d, rt = "%s" },' %
          (e['key'], e['passive'], e['marker'], e['flat'], e['rt_guid']))
    a('}')
    a('')
    a('Data.markerToEssence = {')
    for e in ESSENCES:
        a('    %s = "%s",' % (e['marker'], e['key']))
    a('}')
    a('')
    a('-- boss RootTemplate GUID (lowercase) -> one-time drop (essence key + RT GUID)')
    a('Data.bossDrops = {')
    for e in ESSENCES:
        if not e.get('boss_rt'):
            continue
        a('    ["%s"] = { key = "%s", rt = "%s" }, -- %s' %
          (e['boss_rt'].lower(), e['key'], e['rt_guid'], e['boss']))
    a('}')
    a('')
    a('-- repeatable mass drops: rolled per non-boss enemy death, strongest rule first,')
    a('-- at most one drop per kill; victim level must be >= minLevel')
    a('Data.massDrops = {')
    for d in MASS_DROPS:
        a('    { key = "%s", minLevel = %d, chance = %.4f },' % (d['key'], d['min_level'], d['chance']))
    a('}')
    a('')
    a('-- pack upgrades: right-click Use on the empty source pack applies its marker')
    a('-- status; Lua consumes the source pack + required materials and gives the result.')
    a('Data.upgrades = {')
    for skey, routes in UPGRADES.items():
        if skey == 'VANILLA':
            src_stats = [VANILLA_BACKPACK_STATS]
            src_rts = [v['mapkey'] for v in vanilla_backpacks]
        else:
            src_stats = [pack_by_key[skey]['stats']]
            src_rts = [pack_by_key[skey]['rt_guid']]
        a('    %s = {' % skey)
        a('        marker = "%s",' % upgrade_marker_by_source[skey])
        a('        sourceStats = { %s },' % ', '.join('"%s"' % s for s in src_stats))
        a('        sourceRt = {')
        for r in src_rts:
            a('            "%s",' % r)
        a('        },')
        nd = upgrade_need[skey]
        a('        need = { handle = "%s", fallback = %s },' %
          (nd['handle'], lua_str(nd['fallback'])))
        a('        routes = {')
        for r in routes:
            rp = pack_by_key[r['result']]
            a('            {')
            a('                key = "%s",' % r['key'])
            a('                result = "%s",' % rp['stats'])
            a('                resultRt = "%s",' % rp['rt_guid'])
            a('                resultName = %s,' % lua_str(rp['name_en']))
            a('                ok = { handle = "%s", fallback = %s },' %
              (r['ok']['handle'], lua_str(r['ok']['fallback'])))
            a('                materials = {')
            for m in r['materials']:
                a('                    { stats = { %s } },' %
                  ', '.join('"%s"' % s for s in m['stats']))
            a('                },')
            a('            },')
        a('        },')
        a('    },')
    a('}')
    a('')
    a('Data.markerToUpgrade = {')
    for m in upgrade_markers:
        a('    %s = "%s",' % (m['marker'], m['source']))
    a('}')
    a('')
    a('Data.upgradeMessages = {')
    for k in ('noPack', 'notEmpty', 'ambiguous'):
        gd = upgrade_generic[k]
        a('    %s = { handle = "%s", fallback = %s },' %
          (k, gd['handle'], lua_str(gd['fallback'])))
    a('}')
    a('')
    a('return Data')
    a('')
    write(os.path.join(LUA_SERVER, 'ZCarry_Data.lua'), '\n'.join(L))

    # ---- summary ---------------------------------------------------------
    print('\nIDs:')
    for p in PACKS:
        print('  %-10s %-22s RT %s' % (p['key'], p['stats'], p['rt_guid']))
    for e in ESSENCES:
        print('  ESS %-8s %-24s RT %s' % (e['key'], e['stats'], e['rt_guid']))


if __name__ == '__main__':
    main()
