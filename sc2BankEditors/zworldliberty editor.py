import math

def sc2_string_sub(s, start, end):
    """Simulates SC2's 1-indexed, inclusive StringSub function."""
    try:
        return float(s[start - 1 : end])
    except ValueError:
        return 0.0

def generate_bank_xml(player_handle, total_kills, best_solo, dust, purchased_hero_ids, heroes_data, souls_stats):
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
        xml.append(f'        <Key name="Soul{soul_idx}"><Value int="15"/></Key>')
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
    with open("DirectStrike.SC2Bank", "w", encoding="utf-8") as f:
        f.write(final_xml)
    print("\n[SUCCESS] Bank file 'DirectStrike.SC2Bank' generated and saved in the current folder!")

# Example Usage using your exact values
my_handle = "1-S2-1-691911" 
my_heroes = {}
for i in range(1, 13):
    my_heroes[i] = {'kills': 100000, 'level': 20, 'prestige': 20, 'ascension': "11111111"}

# Only include stats 1-7 for souls you possess
my_souls = [
    [200.0, 200.0, 200.0, 200.0, 200.0, 0.0, 0.0]
]

generate_bank_xml(
    player_handle=my_handle, 
    total_kills=120000, 
    best_solo=15, 
    dust=5, 
    purchased_hero_ids=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], 
    heroes_data=my_heroes, 
    souls_stats=my_souls
)