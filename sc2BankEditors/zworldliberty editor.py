import math

# ==========================================
# GLOBAL CONFIGURATION / CONSTANTS
# ==========================================
OUTPUT_FILE = "QueenJ-New.SC2Bank"
DEFAULT_SOUL_TYPE = 15  # In-game jewel types range 1 to 15 (15 = Unique Jewel)

# Player Profile & Bank Data
PLAYER_HANDLE = "1-S2-1-691911"
TOTAL_KILLS = 120000
BEST_SOLO = 15
DUST = 5
PURCHASED_HERO_IDS = list(range(1, 13))

# Default Hero Stats (Heroes 1 to 12)
HERO_COUNT = 12
DEFAULT_HERO_KILLS = 100000
DEFAULT_HERO_LEVEL = 20
DEFAULT_HERO_PRESTIGE = 20
DEFAULT_HERO_ASCENSION = "11111111"

# Soul Stats (Only include stats 1-7 for souls you possess)
SOULS_STATS = [
    [200.0, 200.0, 200.0, 200.0, 200.0, 0.0, 0.0]
]

# Generate hero dictionary from default settings
HEROES_DATA = {
    i: {
        'kills': DEFAULT_HERO_KILLS,
        'level': DEFAULT_HERO_LEVEL,
        'prestige': DEFAULT_HERO_PRESTIGE,
        'ascension': DEFAULT_HERO_ASCENSION,
    }
    for i in range(1, HERO_COUNT + 1)
}


def sc2_string_sub(s, start, end):
    """Simulates SC2's 1-indexed, inclusive StringSub function."""
    try:
        return float(s[start - 1 : end])
    except ValueError:
        return 0.0

def generate_bank_xml(
    player_handle=PLAYER_HANDLE,
    total_kills=TOTAL_KILLS,
    best_solo=BEST_SOLO,
    dust=DUST,
    purchased_hero_ids=PURCHASED_HERO_IDS,
    heroes_data=HEROES_DATA,
    souls_stats=SOULS_STATS,
    output_file=OUTPUT_FILE,
    soul_type=DEFAULT_SOUL_TYPE,
):
    """
    Calculates checksums and generates the full XML for the ZWL SC2 Bank file.
    """
    
    # Extract Handle Substrings
    h8_11  = sc2_string_sub(player_handle, 8, 11)
    h10_11 = sc2_string_sub(player_handle, 10, 11)
    h8_10  = sc2_string_sub(player_handle, 8, 10)
    h9_11  = sc2_string_sub(player_handle, 9, 11)

    # 1. Best Solo Checksum (BC)
    bc_hash = (best_solo ** 2) / (h10_11 + 1.0)

    # 2. Total Kills Checksum (Version)
    version_hash = math.sqrt(total_kills) / (h8_11 + 1.0)

    # 3. Heroes Purchased Checksum (Upcoming)
    h_combined = sum([h * (h + 1) for h in purchased_hero_ids])
    upcoming_hash = math.sqrt(h_combined) / (h8_10 + 3.25)

    # 4. Prestige / Levels / Kills Checksum (Previous)
    prestige_combined = 0
    for h_id, data in heroes_data.items():
        prestige_combined += data.get('kills', 0)
        prestige_combined += (data.get('level', 1) - 1)
        prestige_combined += data.get('prestige', 0)
        
        ascension_str = data.get('ascension', "00000000")
        for char in ascension_str:
            prestige_combined += int(char) * 100
            
    previous_hash = math.sqrt(prestige_combined) / (h8_11 + 2.0)

    # 5. Dust & Souls Checksum (Time)
    key_number = dust * 10
    for soul_stats in souls_stats:
        key_number += sum(soul_stats)
        
    time_hash = math.sqrt(key_number) / (h9_11 + math.sqrt(key_number) + 1.0)

    # ==========================================
    # GENERATE XML STRUCTURE
    # ==========================================
    xml = []
    xml.append('<?xml version="1.0" encoding="utf-8"?>')
    xml.append('<Bank version="1">')
    
    # --- Primary Section ---
    xml.append('    <Section name="Primary">')
    xml.append(f'        <Key name="Primary"><Value int="{total_kills}"/></Key>')
    xml.append(f'        <Key name="BS"><Value int="{best_solo}"/></Key>')
    xml.append(f'        <Key name="BC"><Value fixed="{bc_hash:.4f}"/></Key>')
    for h_id, data in heroes_data.items():
        xml.append(f'        <Key name="H{h_id}K"><Value int="{data["kills"]}"/></Key>')
        xml.append(f'        <Key name="H{h_id}L"><Value int="{data["level"]}"/></Key>')
        xml.append(f'        <Key name="H{h_id}P"><Value int="{data["prestige"]}"/></Key>')
        xml.append(f'        <Key name="H{h_id}A"><Value string="{data["ascension"]}"/></Key>')
    xml.append('    </Section>')
    
    # --- Version Section ---
    xml.append('    <Section name="Version">')
    xml.append(f'        <Key name="Version"><Value fixed="{version_hash:.4f}"/></Key>')
    xml.append(f'        <Key name="Upcoming"><Value fixed="{upcoming_hash:.4f}"/></Key>')
    xml.append(f'        <Key name="Previous"><Value fixed="{previous_hash:.4f}"/></Key>')
    xml.append('    </Section>')
    
    # --- Purchases Section ---
    xml.append('    <Section name="Purchases">')
    for h_id in purchased_hero_ids:
        xml.append(f'        <Key name="H{h_id}"><Value int="1"/></Key>')
    xml.append('    </Section>')
    
    # --- TimePlayed Section ---
    xml.append('    <Section name="TimePlayed">')
    xml.append(f'        <Key name="Time"><Value fixed="{time_hash:.4f}"/></Key>')
    xml.append('    </Section>')
    
    # --- Settings Section ---
    xml.append('    <Section name="Settings">')
    xml.append(f'        <Key name="Ratio"><Value int="{dust * 13}"/></Key>')
    xml.append('    </Section>')
    
    # --- SoulType Section ---
    # In-game jewel types range from 1 to 15. We will default this generated jewel to 15 (Unique Jewel).
    xml.append('    <Section name="SoulType">')
    for i, soul in enumerate(souls_stats):
        soul_idx = i + 1
        xml.append(f'        <Key name="Soul{soul_idx}"><Value int="{soul_type}"/></Key>')
    xml.append('    </Section>')

    # --- SoulStat Section ---
    xml.append('    <Section name="SoulStat">')
    for i, soul in enumerate(souls_stats):
        soul_idx = i + 1
        for j, stat_val in enumerate(soul):
            stat_idx = j + 1
            xml.append(f'        <Key name="Soul{soul_idx}Stat{stat_idx}"><Value fixed="{stat_val:.1f}"/></Key>')
    xml.append('    </Section>')

    xml.append('</Bank>')
    
    # Output the result
    final_xml = "\n".join(xml)
    print(final_xml)

    # Automatically save it to a file
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(final_xml)
    print(f"\n[SUCCESS] Bank file '{output_file}' generated and saved in the current folder!")

if __name__ == "__main__":
    generate_bank_xml()