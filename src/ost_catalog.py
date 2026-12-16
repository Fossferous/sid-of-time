"""
Complete 82-Track Official Ocarina of Time Original Sound Track (OST) Catalog
mapped 1-to-1 to N64 ROM Sequence MIDIs (`ost_midi/`) and V2 Flagship Remixes (`ref_midi/`).
"""

OST_82_CATALOG: list[dict] = [
    # 01 - 10
    {
        "ost_num": 1, "slug": "title_theme", "title": "Title Theme",
        "category": "Overworld", "profile": "v2_flagship", "flagship_id": "title_theme",
        "model": "6581", "sources": [],
    },
    {
        "ost_num": 2, "slug": "enter_ganondorf", "title": "Enter Ganondorf",
        "category": "Cutscenes", "profile": "pipe_organ_cathedral_6581", "model": "6581",
        "sources": [("seq_035_0x23_Ganondorf.mid", 0.0, 12.0)],
        "subtitle": "MOS 6581 Nightmare Brass, Timpani & Dark Sawtooth Chords",
    },
    {
        "ost_num": 3, "slug": "deku_tree", "title": "Deku Tree",
        "category": "Cutscenes", "profile": "sacred_warp_duet_8580", "model": "6581",
        "sources": [("seq_075_0x4B_Deku Tree_s Words.mid", 0.0, 26.5)],
        "subtitle": "Ancient Forest Sage Pad, Slow 6581 Filter Sweep & Sub-Pedal",
    },
    {
        "ost_num": 4, "slug": "fairy_flying", "title": "Fairy Flying",
        "category": "Cutscenes", "profile": "pastoral_woodwind_8580", "model": "8580",
        "sources": [("seq_074_0x4A_Navi_s Flying Around.mid", 0.0, 16.5)],
        "subtitle": "MOS 8580 Sparkling Fairy Bell Arpeggios & Fluttering Flute",
    },
    {
        "ost_num": 5, "slug": "house", "title": "House",
        "category": "Towns", "profile": "pastoral_woodwind_8580", "model": "8580",
        "sources": [("seq_031_0x1F_Inside My Home.mid", 0.0, 28.0)], "repeat_count": 2,
        "subtitle": "Cozy Kokiri Recorder Lead, Plucked Harp & Warm Pulse Bass",
    },
    {
        "ost_num": 6, "slug": "kokiri_forest", "title": "Kokiri Forest",
        "category": "Towns", "profile": "pastoral_woodwind_8580", "model": "8580",
        "sources": [("seq_060_0x3C_Kokiri Forest.mid", 0.0, 58.5)],
        "subtitle": "Playful Woodwind Whistle, Marimba Arps & Bouncy Pizzicato Bass",
    },
    {
        "ost_num": 7, "slug": "open_treasure_box", "title": "Open Treasure Box",
        "category": "Fanfares", "profile": "fanfare_jingle", "model": "6581",
        "sources": [("seq_043_0x2B_Opening the Chest.mid", 0.0, 7.5)],
        "subtitle": "Escalating Chromatic 50Hz Suspense Arpeggio Climb",
    },
    {
        "ost_num": 8, "slug": "item_catch", "title": "Item Catch",
        "category": "Fanfares", "profile": "fanfare_jingle", "model": "8580",
        "sources": [("seq_034_0x22_I Have Found It_.mid", 0.0, 3.0)],
        "subtitle": "Iconic 4-Note Treasure Discovery Brass & Bell Fanfare",
    },
    {
        "ost_num": 9, "slug": "small_item_catch", "title": "Small Item Catch",
        "category": "Fanfares", "profile": "fanfare_jingle", "model": "8580",
        "sources": [("seq_057_0x39_Congratulations_.mid", 0.0, 3.0)],
        "subtitle": "Crisp 8580 Rupee & Recovery Item Pickup Chime",
    },
    {
        "ost_num": 10, "slug": "shop", "title": "Shop",
        "category": "Towns", "profile": "rustic_folk_6581", "model": "6581",
        "sources": [("seq_085_0x55_Shop _Til You Drop.mid", 0.0, 59.8)],
        "subtitle": "Jaunty Bazaar Ragtime PWM Lead, Banjo Strums & Walking Bass",
    },

    # 11 - 20
    {
        "ost_num": 11, "slug": "battle", "title": "Battle",
        "category": "Battles", "profile": "battle_overdrive_6581", "model": "6581",
        "sources": [("seq_026_0x1A_An Enemy Is Near.mid", 0.0, 57.6)],
        "subtitle": "Driving 6581 Combat Ostinato, Snappy Snare & Aggressive Brass",
    },
    {
        "ost_num": 12, "slug": "inside_the_deku_tree", "title": "Inside the Deku Tree",
        "category": "Dungeons", "profile": "mystic_dungeon_6581", "model": "6581",
        "sources": [("seq_028_0x1C_Inside_the_Deku_Tree.mid", 2.5, 58.0)],
        "subtitle": "Hollow-Pulse Ambient Choir, Resonant 6581 Filter & Deep F#2 Drone",
    },
    {
        "ost_num": 13, "slug": "boss_battle", "title": "Boss Battle",
        "category": "Battles", "profile": "battle_overdrive_6581", "model": "6581",
        "sources": [("seq_027_0x1B_The Boss.mid", 0.0, 58.0)],
        "subtitle": "Fierce Dungeon Boss Brass, Diminished 50Hz Arps & War Timpani",
    },
    {
        "ost_num": 14, "slug": "boss_clear", "title": "Boss Clear",
        "category": "Fanfares", "profile": "heroic_brass_6581", "model": "6581",
        "sources": [("seq_033_0x21_The Boss Is Defeated.mid", 0.0, 11.2)],
        "subtitle": "Triumphant Dungeon Victory Brass & Shimmering Major Chord Roll",
    },
    {
        "ost_num": 15, "slug": "heart_container_get", "title": "Heart Container Get",
        "category": "Fanfares", "profile": "fanfare_jingle", "model": "8580",
        "sources": [("seq_036_0x24_Power Up.mid", 0.0, 3.2)],
        "subtitle": "Radiant Crystal 8580 Heart Container Chime",
    },
    {
        "ost_num": 16, "slug": "legend_of_hyrule", "title": "Legend of Hyrule",
        "category": "Cutscenes", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [("seq_077_0x4D_Flight of the Goddesses.mid", 0.0, 62.0)],
        "subtitle": "Creation of Hyrule Choral Lead & Cascading Golden Goddess Harp",
    },
    {
        "ost_num": 17, "slug": "spiritual_stone_get", "title": "Spiritual Stone Get",
        "category": "Fanfares", "profile": "fanfare_jingle", "model": "8580",
        "sources": [("seq_050_0x32_Got the Stone.mid", 0.0, 14.5)],
        "subtitle": "Majestic Sacred Stone Brass & Celestial Bell Arpeggios",
    },
    {
        "ost_num": 18, "slug": "fairy_ocarina_get", "title": "Fairy Ocarina Get",
        "category": "Fanfares", "profile": "fanfare_jingle", "model": "8580",
        "sources": [("seq_061_0x3D_Learned a Song.mid", 0.0, 8.8)],
        "subtitle": "Warm Saria Keepsake Fanfare & Gentle Harp Cadence",
    },
    {
        "ost_num": 19, "slug": "hyrule_field_main_theme", "title": "Hyrule Field Main Theme",
        "category": "Overworld", "profile": "heroic_brass_6581", "model": "6581",
        "sources": [
            ("seq_003_0x03_Overworld.mid", 0.0, 13.2),
            ("seq_004_0x04_Overworld.mid", 0.0, 12.8),
            ("seq_005_0x05_Overworld.mid", 0.0, 12.8),
            ("seq_006_0x06_Overworld.mid", 0.0, 12.8),
            ("seq_009_0x09_Overworld.mid", 0.0, 12.8),
            ("seq_010_0x0A_Overworld.mid", 0.0, 12.8),
        ],
        "loop_sec": 13.2,
        "subtitle": "Full N64 Overworld Suite: Sunrise Horn Intro -> Heroic March -> Lyrical Flute",
    },
    {
        "ost_num": 20, "slug": "kaepora_gaeboras_theme", "title": "Kaepora Gaebora's Theme",
        "category": "Overworld", "profile": "pastoral_woodwind_8580", "model": "8580",
        "sources": [("seq_090_0x5A_The Owl Speaks.mid", 0.0, 52.5)],
        "subtitle": "Noble Woodwind & Baroque Harpsichord-SID Counterpoint",
    },

    # 21 - 30
    {
        "ost_num": 21, "slug": "market", "title": "Market",
        "category": "Towns", "profile": "pastoral_woodwind_8580", "model": "8580",
        "sources": [("seq_029_0x1D_Market.mid", 0.0, 40.3)],
        "subtitle": "Festive Castle Town Renaissance Flute, Lute Arps & Tambourine",
    },
    {
        "ost_num": 22, "slug": "shooting_gallery", "title": "Shooting Gallery",
        "category": "Towns", "profile": "rustic_folk_6581", "model": "6581",
        "sources": [("seq_078_0x4E_Games _n_ Fun.mid", 0.0, 32.1)], "repeat_count": 2,
        "subtitle": "Upbeat Carnival Calliope Lead, Ragtime Chords & Oom-Pah Bass",
    },
    {
        "ost_num": 23, "slug": "hyrule_castle_courtyard", "title": "Hyrule Castle Courtyard",
        "category": "Towns", "profile": "rustic_folk_6581", "model": "8580",
        "sources": [("seq_045_0x2D_Sneaking Through the Castle.mid", 0.0, 22.9)], "repeat_count": 2,
        "subtitle": "Tiptoe Pizzicato Stealth Ostinato & Playful Woodwind Motif",
    },
    {
        "ost_num": 24, "slug": "enter_zelda", "title": "Enter Zelda",
        "category": "Fanfares", "profile": "fanfare_jingle", "model": "8580",
        "sources": [("seq_081_0x51_And It_s___.mid", 0.0, 4.0)],
        "subtitle": "Princess Zelda's Royal Courtyard Reveal Flourish",
    },
    {
        "ost_num": 25, "slug": "ocarina_zeldas_lullaby", "title": 'Ocarina "Zelda\'s Lullaby"',
        "category": "Ocarina", "profile": "ocarina_pedestal_8580", "model": "8580",
        "sources": [("seq_070_0x46_Zelda_s Lullaby.mid", 0.0, 9.2)],
        "subtitle": "Pure Breathy 8580 Solo Ocarina + 180ms Filtered Canyon Echo",
    },
    {
        "ost_num": 26, "slug": "zeldas_theme", "title": "Zelda's Theme",
        "category": "Towns", "profile": "v2_flagship", "flagship_id": "zeldas_lullaby",
        "model": "8580", "sources": [],
    },
    {
        "ost_num": 27, "slug": "ocarina_eponas_song", "title": 'Ocarina "Epona\'s Song"',
        "category": "Ocarina", "profile": "ocarina_pedestal_8580", "model": "8580",
        "sources": [("seq_069_0x45_Epona_s Song.mid", 0.0, 6.8)],
        "subtitle": "Pure Breathy 8580 Solo Ocarina + 180ms Filtered Ranch Echo",
    },
    {
        "ost_num": 28, "slug": "lon_lon_ranch", "title": "Lon Lon Ranch",
        "category": "Overworld", "profile": "v2_flagship", "flagship_id": "lon_lon_ranch",
        "model": "8580", "sources": [],
    },
    {
        "ost_num": 29, "slug": "mini_game", "title": "Mini Game",
        "category": "Towns", "profile": "rustic_folk_6581", "model": "6581",
        "sources": [("seq_108_0x6C_Gotta Catch _Em All.mid", 0.0, 25.9)], "repeat_count": 2,
        "subtitle": "Frantic Timed-Challenge Arcade Lead, Driving Snare & Gallop Bass",
    },
    {
        "ost_num": 30, "slug": "kakariko_village", "title": "Kakariko Village",
        "category": "Towns", "profile": "rustic_folk_6581", "model": "6581",
        "sources": [("seq_039_0x27_Kakariko Village (Guitar).mid", 0.0, 63.5)],
        "subtitle": "Warm 6581 Harmonica Lead, Plucked Acoustic-SID Guitar & Gentle Bass",
    },

    # 31 - 40
    {
        "ost_num": 31, "slug": "ocarina_suns_song", "title": 'Ocarina "Sun\'s Song"',
        "category": "Ocarina", "profile": "ocarina_pedestal_8580", "model": "8580",
        "sources": [("seq_071_0x47_Sun Song.mid", 0.0, 4.5)],
        "subtitle": "Radiant Dawn Ocarina Call + Shimmering Filtered Echo",
    },
    {
        "ost_num": 32, "slug": "hyrule_field_morning_theme", "title": "Hyrule Field Morning Theme",
        "category": "Overworld", "profile": "heroic_brass_6581", "model": "6581",
        "sources": [("seq_049_0x31_Hyrule Field.mid", 0.0, 30.1)],
        "subtitle": "Golden Sunrise French-Horn PWM Swell & Awakening Strings",
    },
    {
        "ost_num": 33, "slug": "goron_city", "title": "Goron City",
        "category": "Towns", "profile": "rustic_folk_6581", "model": "6581",
        "sources": [("seq_048_0x30_Goron City.mid", 0.0, 56.0)],
        "subtitle": "Quirky Marimba/Woodblock Percussive Groove & Deep Tuba Bass",
    },
    {
        "ost_num": 34, "slug": "ocarina_sarias_song", "title": 'Ocarina "Saria\'s Song"',
        "category": "Ocarina", "profile": "ocarina_pedestal_8580", "model": "8580",
        "sources": [("seq_068_0x44_Saria_s Song.mid", 0.0, 5.5)],
        "subtitle": "Lively Forest Ocarina Call + 180ms Filtered Woods Echo",
    },
    {
        "ost_num": 35, "slug": "lost_woods", "title": "Lost Woods",
        "category": "Overworld", "profile": "v2_flagship", "flagship_id": "lost_woods",
        "model": "8580", "sources": [],
    },
    {
        "ost_num": 36, "slug": "dodongos_cavern", "title": "Dodongo's Cavern",
        "category": "Dungeons", "profile": "mystic_dungeon_6581", "model": "6581",
        "sources": [("seq_024_0x18_Dungeon.mid", 0.0, 60.0)],
        "subtitle": "Creeping Subterranean 6581 Bass Ostinato & Echoing Lava-Cave Chimes",
    },
    {
        "ost_num": 37, "slug": "middle_boss_battle", "title": "Middle Boss Battle",
        "category": "Battles", "profile": "battle_overdrive_6581", "model": "6581",
        "sources": [("seq_056_0x38_The Mini-Boss.mid", 0.0, 60.0)],
        "subtitle": "Relentless Lizalfos/Dark-Link 6581 Thrash Arps & Punchy Drums",
    },
    {
        "ost_num": 38, "slug": "dinosaur_boss_battle", "title": "Dinosaur Boss Battle",
        "category": "Battles", "profile": "battle_overdrive_6581", "model": "6581",
        "sources": [("seq_107_0x6B_Ganondorf Attacks.mid", 0.0, 63.1)],
        "subtitle": "King Dodongo / Volvagia Heavy Brass Roar & Volcanic Percussion",
    },
    {
        "ost_num": 39, "slug": "zoras_domain", "title": "Zora's Domain",
        "category": "Towns", "profile": "pastoral_woodwind_8580", "model": "8580",
        "sources": [("seq_080_0x50_Zora Domain.mid", 0.0, 58.0)],
        "subtitle": "Tropical Steel-Drum 8580 Plucks, Waterfall Harp & Relaxed Bass",
    },
    {
        "ost_num": 40, "slug": "great_fairys_fountain", "title": "Great Fairy's Fountain",
        "category": "Overworld", "profile": "v2_flagship", "flagship_id": "fairy_fountain",
        "model": "8580", "sources": [],
    },

    # 41 - 50
    {
        "ost_num": 41, "slug": "potion_shop", "title": "Potion Shop",
        "category": "Towns", "profile": "mystic_dungeon_6581", "model": "6581",
        "sources": [("seq_096_0x60_The Hag_s Shop.mid", 0.0, 43.4)],
        "subtitle": "Mysterious Apothecary Modal Melody, Resonant Filter & Bubbling Bass",
    },
    {
        "ost_num": 42, "slug": "inside_jabu_jabus_belly", "title": "Inside Jabu-Jabu's Belly",
        "category": "Dungeons", "profile": "mystic_dungeon_6581", "model": "6581",
        "sources": [("seq_038_0x26_Jabu-Jabu_s Belly.mid", 0.0, 50.5)],
        "subtitle": "Organic Leviathan Low-Pass Squelch, Bubbling Arps & Sub-Pulse",
    },
    {
        "ost_num": 43, "slug": "ocarina_song_of_time", "title": 'Ocarina "Song of Time"',
        "category": "Ocarina", "profile": "ocarina_pedestal_8580", "model": "8580",
        "sources": [("seq_072_0x48_Song of Time.mid", 0.0, 9.6)],
        "subtitle": "Sacred Dorian Solo Ocarina + 180ms Cathedral Stone Echo",
    },
    {
        "ost_num": 44, "slug": "temple_of_time", "title": "Temple of Time",
        "category": "Dungeons", "profile": "v2_flagship", "flagship_id": "temple_of_time",
        "model": "6581", "sources": [],
    },
    {
        "ost_num": 45, "slug": "open_door_of_temple_of_time", "title": "Open Door of Temple of Time",
        "category": "Fanfares", "profile": "pipe_organ_cathedral_6581", "model": "6581",
        "sources": [("seq_089_0x59_The Door of Time.mid", 0.0, 13.2)],
        "subtitle": "Stone Altar Rumble, Ascending Sacred Brass & Cathedral Chimes",
    },
    {
        "ost_num": 46, "slug": "master_sword", "title": "Master Sword",
        "category": "Fanfares", "profile": "heroic_brass_6581", "model": "6581",
        "sources": [("seq_083_0x53_Time Travel.mid", 0.0, 10.8)],
        "subtitle": "Classic Triforce / Blade of Evil's Bane Heroic Brass Fanfare",
    },
    {
        "ost_num": 47, "slug": "ganondorfs_theme", "title": "Ganondorf's Theme",
        "category": "Cutscenes", "profile": "pipe_organ_cathedral_6581", "model": "6581",
        "sources": [("seq_084_0x54_Ganondorf_.mid", 0.0, 31.2)],
        "subtitle": "Ominous King of Thieves Chromatic Sawtooth Choir & Sub-Bass",
    },
    {
        "ost_num": 48, "slug": "chamber_of_the_sages", "title": "Chamber of the Sages",
        "category": "Cutscenes", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [("seq_086_0x56_Temple of Light.mid", 0.0, 58.0)],
        "subtitle": "Sacred Realm Ethereal Choir Lead & Shimmering 8580 Harp",
    },
    {
        "ost_num": 49, "slug": "medal_get_fanfare", "title": "Medal Get Fanfare",
        "category": "Fanfares", "profile": "fanfare_jingle", "model": "8580",
        "sources": [("seq_067_0x43_Gain a Medallion.mid", 0.0, 11.2)],
        "subtitle": "Sage Medallion Awakening Brass & Sparkling Harp Glissando",
    },
    {
        "ost_num": 50, "slug": "sheiks_theme", "title": "Sheik's Theme",
        "category": "Cutscenes", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [("seq_079_0x4F_Sheik_s Harp.mid", 0.0, 24.8)], "repeat_count": 2,
        "subtitle": "Mystic Sheikah Lyre Arpeggios & Noble Modal PWM Melody",
    },

    # 51 - 60
    {
        "ost_num": 51, "slug": "horse_race", "title": "Horse Race",
        "category": "Overworld", "profile": "rustic_folk_6581", "model": "6581",
        "sources": [("seq_064_0x40_The Race Is On_.mid", 0.0, 40.9)],
        "subtitle": "High-Speed Bluegrass Fiddle Lead, Banjo Rolls & Galloping Bass",
    },
    {
        "ost_num": 52, "slug": "horse_race_goal", "title": "Horse Race Goal",
        "category": "Fanfares", "profile": "fanfare_jingle", "model": "6581",
        "sources": [("seq_065_0x41_Across the Finish Line.mid", 0.0, 3.5)],
        "subtitle": "Photo-Finish Country Fiddle & Brass Victory Flourish",
    },
    {
        "ost_num": 53, "slug": "ingos_theme", "title": "Ingo's Theme",
        "category": "Towns", "profile": "rustic_folk_6581", "model": "6581",
        "sources": [("seq_066_0x42_Ingo Loses.mid", 0.0, 53.9)],
        "subtitle": "Grumpy Minor-Key Ranch Fiddle, Plodding Guitar & Tuba Bass",
    },
    {
        "ost_num": 54, "slug": "escape_from_lon_lon_ranch", "title": "Escape From Lon Lon Ranch",
        "category": "Fanfares", "profile": "heroic_brass_6581", "model": "6581",
        "sources": [("seq_059_0x3B_Got Epona_.mid", 0.0, 7.0)],
        "subtitle": "Epona's Fence-Jump Liberation Brass Fanfare",
    },
    {
        "ost_num": 55, "slug": "kakariko_village_orchestra", "title": "Kakariko Village (Orchestra)",
        "category": "Towns", "profile": "pastoral_woodwind_8580", "model": "8580",
        "sources": [("seq_025_0x19_Kakariko Village (Strings).mid", 0.0, 63.5)],
        "subtitle": "Adult-Era Silky 8580 Strings, Expressive Flute & Rolling Harp",
    },
    {
        "ost_num": 56, "slug": "ocarina_song_of_storms", "title": 'Ocarina "Song of Storms"',
        "category": "Ocarina", "profile": "ocarina_pedestal_8580", "model": "8580",
        "sources": [("seq_073_0x49_Song of Storms.mid", 0.0, 4.5)],
        "subtitle": "Swirling Windmill Solo Ocarina + 180ms Rainstorm Echo",
    },
    {
        "ost_num": 57, "slug": "windmill_hut", "title": "Windmill Hut",
        "category": "Towns", "profile": "v2_flagship", "flagship_id": "song_of_storms",
        "model": "6581", "sources": [],
    },
    {
        "ost_num": 58, "slug": "minuet_of_woods", "title": "Minuet of Woods",
        "category": "Ocarina", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [("seq_052_0x34_Minuet of Forest.mid", 0.0, 15.6)],
        "subtitle": "Sacred Forest Meadow Harp & Ocarina 3/4 Warp Duet",
    },
    {
        "ost_num": 59, "slug": "forest_temple", "title": "Forest Temple",
        "category": "Dungeons", "profile": "mystic_dungeon_6581", "model": "8580",
        "sources": [("seq_044_0x2C_Forest Temple.mid", 0.0, 60.0)],
        "subtitle": "Hypnotic Polyrhythmic Crystal Arps & Haunting Phantom Flute",
    },
    {
        "ost_num": 60, "slug": "bolero_of_fire", "title": "Bolero of Fire",
        "category": "Ocarina", "profile": "v2_flagship", "flagship_id": "bolero_of_fire",
        "model": "6581", "sources": [],
    },

    # 61 - 70
    {
        "ost_num": 61, "slug": "fire_temple", "title": "Fire Temple",
        "category": "Dungeons", "profile": "mystic_dungeon_6581", "model": "6581",
        "sources": [("seq_042_0x2A_Fire Temple.mid", 0.0, 60.0)],
        "subtitle": "Volcanic Ritual Percussion, Deep Prayer Chant & 6581 Filter Glow",
    },
    {
        "ost_num": 62, "slug": "ice_cavern", "title": "Ice Cavern",
        "category": "Dungeons", "profile": "pastoral_woodwind_8580", "model": "8580",
        "sources": [("seq_088_0x58_Ice Cavern.mid", 0.0, 35.7)], "repeat_count": 2,
        "subtitle": "Glacial 8580 $51 Bell Chimes & Frozen Crystal Counterpoint",
    },
    {
        "ost_num": 63, "slug": "serenade_of_water", "title": "Serenade of Water",
        "category": "Ocarina", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [("seq_053_0x35_Serenade of Water.mid", 0.0, 17.2)],
        "subtitle": "Lake Hylia Rippling Harp & Ocarina Duet",
    },
    {
        "ost_num": 64, "slug": "water_temple", "title": "Water Temple",
        "category": "Dungeons", "profile": "mystic_dungeon_6581", "model": "8580",
        "sources": [("seq_092_0x5C_Water Temple.mid", 0.0, 62.0)],
        "subtitle": "Submerged 8580 Bamboo Flute, Koto Plucks & Liquid Filter Waves",
    },
    {
        "ost_num": 65, "slug": "nocturne_of_shadow", "title": "Nocturne of Shadow",
        "category": "Ocarina", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [("seq_055_0x37_Nocturne of Shadow.mid", 0.0, 20.2)],
        "subtitle": "Melancholic Graveyard Harp & Ocarina Duet",
    },
    {
        "ost_num": 66, "slug": "prelude_of_light", "title": "Prelude of Light",
        "category": "Ocarina", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [("seq_037_0x25_Minuet of Forest.mid", 0.0, 16.4)],
        "subtitle": "Radiant Temple of Time Harp, Shimmering Bells & Ocarina Duet",
    },
    {
        "ost_num": 67, "slug": "shadow_temple", "title": "Shadow Temple",
        "category": "Dungeons", "profile": "mystic_dungeon_6581", "model": "6581",
        "sources": [("seq_091_0x5B_Shadow Temple.mid", 0.0, 60.0)],
        "subtitle": "Eerie Underworld Sub-Bass, Hollow Moans & Ritual Drum Echoes",
    },
    {
        "ost_num": 68, "slug": "gerudo_valley", "title": "Gerudo Valley",
        "category": "Overworld", "profile": "v2_flagship", "flagship_id": "gerudo_valley",
        "model": "6581", "sources": [],
    },
    {
        "ost_num": 69, "slug": "spirit_temple", "title": "Spirit Temple",
        "category": "Dungeons", "profile": "mystic_dungeon_6581", "model": "6581",
        "sources": [("seq_063_0x3F_Spirit Temple.mid", 0.0, 64.0)],
        "subtitle": "Desert Colossus Phrygian Duduk Glide, Oud Arps & Frame Drums",
    },
    {
        "ost_num": 70, "slug": "requiem_of_spirit", "title": "Requiem of Spirit",
        "category": "Ocarina", "profile": "sacred_warp_duet_8580", "model": "6581",
        "sources": [("seq_054_0x36_Requiem of Spirit.mid", 0.0, 21.8)],
        "subtitle": "Solemn Desert Wasteland Choir, Harp & Ocarina Duet",
    },

    # 71 - 82
    {
        "ost_num": 71, "slug": "kotake_and_koumes_theme", "title": "Kotake & Koume's Theme",
        "category": "Cutscenes", "profile": "mystic_dungeon_6581", "model": "6581",
        "sources": [("seq_097_0x61_Kotake and Koume.mid", 0.0, 47.4)],
        "subtitle": "Twinrova Sorceress Hichiriki Glide & Mischievous Tom Groove",
    },
    {
        "ost_num": 72, "slug": "meet_again_zelda", "title": "Meet Again Zelda",
        "category": "Cutscenes", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [("seq_082_0x52_Zelda in the Sky.mid", 0.0, 41.3)],
        "subtitle": "Tender Temple Reunion Flute, Shimmering Harp & Strings",
    },
    {
        "ost_num": 73, "slug": "game_over", "title": "Game Over",
        "category": "Fanfares", "profile": "sacred_warp_duet_8580", "model": "6581",
        "sources": [("seq_032_0x20_Link Falls.mid", 0.0, 9.2)],
        "subtitle": "Somber Hero's Fall Harp & Fading Warm Low-Pass Cadence",
    },
    {
        "ost_num": 74, "slug": "ganons_castle_bridge", "title": "Ganon's Castle Bridge",
        "category": "Fanfares", "profile": "heroic_brass_6581", "model": "8580",
        "sources": [("seq_093_0x5D_The Goddesses Depart.mid", 0.0, 20.0)],
        "subtitle": "Six Sages Rainbow Bridge Brass & Cascading Crystal Harp",
    },
    {
        "ost_num": 75, "slug": "ganons_castle_underground", "title": "Ganon's Castle Underground",
        "category": "Dungeons", "profile": "mystic_dungeon_6581", "model": "6581",
        "sources": [("seq_099_0x63_Ganon_s Castle.mid", 0.0, 58.0)],
        "subtitle": "Dark Fortress Subterranean Drone, Menacing Brass & Filter Crawl",
    },
    {
        "ost_num": 76, "slug": "inside_ganons_castle", "title": "Inside Ganon's Castle",
        "category": "Dungeons", "profile": "pipe_organ_cathedral_6581", "model": "6581",
        "sources": [("seq_046_0x2E_Ganon_s Organ.mid", 0.0, 64.0)],
        "subtitle": "Ganondorf's Towering 6581 Sawtooth Pipe Organ & Ascending Tension",
    },
    {
        "ost_num": 77, "slug": "ganondorf_battle", "title": "Ganondorf Battle",
        "category": "Battles", "profile": "battle_overdrive_6581", "model": "6581",
        "sources": [("seq_100_0x64_Ganon Attacks.mid", 0.0, 67.0)],
        "subtitle": "Furious Throne-Room Brass, Rapid Chromatic 50Hz Arps & Timpani",
    },
    {
        "ost_num": 78, "slug": "escape_from_ganons_castle", "title": "Escape From Ganon's Castle",
        "category": "Battles", "profile": "battle_overdrive_6581", "model": "6581",
        "sources": [("seq_098_0x62_The Castle is Falling_.mid", 0.0, 48.5)],
        "subtitle": "Collapsing Tower Panic Ostinato, Racing Snare & Brass Stabs",
    },
    {
        "ost_num": 79, "slug": "last_battle", "title": "Last Battle",
        "category": "Battles", "profile": "battle_overdrive_6581", "model": "6581",
        "sources": [("seq_101_0x65_Ganon_s Transformation.mid", 0.0, 68.0)],
        "subtitle": "Dark Beast Ganon Apocalypse Choir, Thunderous Bass & War Drums",
    },
    {
        "ost_num": 80, "slug": "seal_of_six_sages", "title": "Seal of Six Sages",
        "category": "Cutscenes", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [("seq_094_0x5E_The Sages Unite.mid", 0.0, 26.8)],
        "subtitle": "Sacred Realm Vortex Chord Cluster & Celestial High-G5 Light Beam",
    },
    {
        "ost_num": 81, "slug": "ocarina_of_time", "title": "Ocarina of Time",
        "category": "Cutscenes", "profile": "ocarina_pedestal_8580", "model": "8580",
        "sources": [("seq_102_0x66_Zelda Plays Her Song.mid", 0.0, 30.0)],
        "subtitle": "Zelda's Farewell Lullaby on the Ocarina of Time & Warm Strings",
    },
    {
        "ost_num": 82, "slug": "end_credits", "title": "End Credits",
        "category": "Cutscenes", "profile": "sacred_warp_duet_8580", "model": "8580",
        "sources": [
            ("seq_103_0x67_The End.mid", 0.0, 44.0),
            ("seq_104_0x68_The End.mid", 0.0, 44.0),
            ("seq_106_0x6A_The End.mid", 0.0, 49.4),
        ],
        "subtitle": "3-Movement Grand Finale Suite: Twilight Hymn -> Lon Lon Festival -> Courtyard Bells",
    },
]

assert len(OST_82_CATALOG) == 82, f"Expected 82 OST entries, got {len(OST_82_CATALOG)}"
assert [e["ost_num"] for e in OST_82_CATALOG] == list(range(1, 83)), "OST numbers must be 1..82!"
