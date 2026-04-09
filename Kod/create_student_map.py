#!/usr/bin/env python3
"""
Pomocný skript pre ALADIN3 - Vytvorenie student_map zo spracovaných PDF.

Tento skript:
1. Prehľadá priečinok "../Skupiny/"
2. Extrahuje mená študentov z názvov PDF súborov
3. Vytvorí CSV súbor "student_groups.csv" s mapovaním meno -> skupina

Použitie:
    python create_student_map.py

Výstup:
    student_groups.csv (formát: meno,skupina)
"""

import os
import re
import csv
from collections import defaultdict


def extract_names_from_processed_pdfs(root_folder="../Skupiny"):
    """Extrahuje mená študentov z názvov PDF súborov v ../Skupiny/."""
    student_map = defaultdict(list)

    # Pattern na extrakciu mena z názvu súboru: "GDPR - Meno Priezvisko.pdf"
    pattern = re.compile(r'^(GDPR|PP) - (.+)\.pdf$')

    print(f"\n[SCAN] Prehladavam priecinok: {root_folder}/")

    for group_folder in os.listdir(root_folder):
        if not group_folder.startswith("Skupina "):
            continue

        # Extrahuj číslo skupiny
        group_num = group_folder.replace("Skupina ", "")
        print(f"\n[GROUP] Skupina {group_num}:")

        # Prehľadaj GDPR a PP priečinky
        for doc_type in ["GDPR", "PP"]:
            folder_path = os.path.join(root_folder, group_folder, doc_type)

            if not os.path.exists(folder_path):
                continue

            for filename in os.listdir(folder_path):
                match = pattern.match(filename)
                if match:
                    name = match.group(2).strip()

                    # Preskočiť "Unknown Unknown"
                    if name == "Unknown Unknown":
                        print(f"  [SKIP] {name} ({doc_type})")
                        continue

                    # Pridaj do mapy (lowercase pre konzistenciu)
                    student_map[group_num].append(name.lower())
                    print(f"  [OK] {name} ({doc_type})")

    return student_map


def create_student_csv(student_map, output_file="student_groups.csv"):
    """Vytvorí CSV súbor s mapovaním študent -> skupina."""
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['meno', 'skupina'])  # Header

        total_students = 0
        for group, names in sorted(student_map.items(), key=lambda x: int(x[0])):
            # Odstráň duplikáty
            unique_names = list(set(names))
            total_students += len(unique_names)

            for name in sorted(unique_names):
                writer.writerow([name, group])

    print(f"\n{'='*70}")
    print(f"[OK] Vytvoreny subor: {output_file}")
    print(f"[STATS] Celkovy pocet studentov: {total_students}")
    print(f"[STATS] Pocet skupin: {len(student_map)}")
    print(f"{'='*70}\n")


def main():
    print("="*70)
    print("VYTVORENIE STUDENT_MAP ZO SPRACOVANYCH PDF")
    print("="*70)

    # Skontroluj, či existuje priečinok "../Skupiny/"
    if not os.path.exists("../Skupiny"):
        print("\n[ERROR] CHYBA: Priecinok 'roztriedene/' neexistuje!")
        print("   Najprv spustite SWOT.py na spracovanie PDF suborov.")
        return

    # Extrahuj mená
    student_map = extract_names_from_processed_pdfs()

    if not student_map:
        print("\n[ERROR] CHYBA: Nenasli sa ziadni studenti v 'roztriedene/'!")
        print("   Skontrolujte, ci SWOT.py uspesne spracoval PDF subory.")
        return

    # Vytvor CSV
    create_student_csv(student_map)

    print("\n[SUCCESS] Hotovo! Teraz mozete spustit SWOT.py znova.")
    print("   Program automaticky pouzije student_groups.csv.")


if __name__ == "__main__":
    main()
