"""
ALADIN3 - Student Map Building

Functions for building student-to-group mappings from attendance sheets
or CSV files, and determining group assignment for a given name.

Moved from SWOT.py:
- build_student_map          (line ~1967)
- build_student_map_from_csv (line ~1988)
- determine_group            (line ~2055)
"""

import os
import logging
from typing import Dict, Tuple, Optional

from swot.config import DEBUG_MODE
from swot.matching.names import remove_diacritics
from swot.matching.fuzzy import multi_level_fuzzy_match
from swot.students.attendance import extract_names_from_attendance
from swot.pdf.discovery import find_attendance_sheets, find_combined_attendance_sheets


def build_student_map() -> Dict[str, str]:
    """
    Vytvorí mapu študentov na skupiny z prezenčných listín.
    Vracia slovník: {normalize(meno): číslo_skupiny}
    """
    attendance_sheets = find_attendance_sheets()
    student_map = {}

    logging.info("\nNacitavam prezenčne listiny:")
    for group, filenames in attendance_sheets.items():
        logging.info(f"Skupina {group}: {len(filenames)} modul(ov)")
        for filename in filenames:
            logging.info(f"  Citam modul: {filename}")
            names = extract_names_from_attendance(filename)
            for name in names:
                # Normalizujeme meno (lowercase) pre porovnávanie
                student_map[name.lower()] = group

    logging.info(f"\nCelkovy počet studentov v prezenčkach: {len(student_map)}")
    return student_map


def build_student_map_from_csv(csv_file: str = "student_groups.csv") -> Dict[str, str]:
    """
    Načíta mapu študentov zo CSV súboru namiesto prezenčných listín.

    CSV formát:
    meno,skupina
    novak jan,27
    horvath peter,28

    Parametre:
        csv_file: cesta k CSV súboru

    Vracia:
        Dict[str, str]: mapa {meno_študenta: číslo_skupiny}
    """
    import csv

    # Auto-detekcia cesty ak CSV nie je v aktuálnom priečinku
    if not os.path.isabs(csv_file) and not os.path.exists(csv_file):
        csv_file = os.path.join(os.path.dirname(__file__), csv_file)

    if not os.path.exists(csv_file):
        logging.warning(f"[!] CSV súbor {csv_file} nenájdený, použijem prezenčné listiny")
        return build_student_map()  # Fallback na pôvodný spôsob

    student_map = {}

    try:
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            # OPRAVA 7: Validate CSV headers
            required_columns = {'meno', 'skupina'}
            if not reader.fieldnames or not required_columns.issubset(set(reader.fieldnames)):
                raise ValueError(
                    f"CSV missing required columns. "
                    f"Expected: {required_columns}, Got: {reader.fieldnames}"
                )

            # OPRAVA 7: Load with validation
            for row_num, row in enumerate(reader, start=2):
                name = row.get('meno', '').strip().lower()
                group = row.get('skupina', '').strip()

                # Skip empty rows
                if not name or not group:
                    logging.warning(f"CSV row {row_num}: Empty name or group, skipping")
                    continue

                # Detect duplicates
                if name in student_map:
                    logging.warning(f"CSV row {row_num}: Duplicate student '{name}', overwriting")

                student_map[name] = group

        # OPRAVA 7: Validate result
        if not student_map:
            raise ValueError(f"No valid students loaded from {csv_file}")

        logging.info(f"\n[OK] Načítaných {len(student_map)} študentov z {csv_file}")
        return student_map

    except Exception as e:
        logging.warning(f"[!] Chyba pri načítaní CSV: {e}")
        logging.warning(f"[!] Použijem prezenčné listiny")
        return build_student_map()  # Fallback pri chybe


def determine_group(name: str, fallback_group: str, student_map: Dict[str, str]) -> Tuple[str, bool, str]:
    """
    Určí skupinu pre dané meno s podporou multi-level fuzzy matchingu.
    4-úrovňový fallback: exact match -> fuzzy L1 -> fuzzy L2 -> fuzzy L3 -> fallback skupina

    Parametre:
        name: meno študenta (normalizované, bez diakritiky)
        fallback_group: číslo skupiny z názvu súboru (ak je dostupné)
        student_map: mapa študent -> skupina z prezenčných listín
    Vracia: tuple (číslo_skupiny, found_in_attendance, match_level)
        - found_in_attendance = True: študent nájdený v prezenčkách
        - found_in_attendance = False: použitý fallback alebo "Neznama"
        - match_level: "EXACT" | "STANDARD" | "RELAXED" | "LENIENT" | "FALLBACK" | "UNKNOWN"
    """
    # Normalizujeme meno pre porovnávanie
    name_normalized = name.lower()

    # 1. EXACT MATCH - najrýchlejšie
    if name_normalized in student_map:
        return student_map[name_normalized], True, "EXACT"

    # 2. MULTI-LEVEL FUZZY MATCH (0.80 -> 0.75 -> 0.70)
    group, similarity, level = multi_level_fuzzy_match(name_normalized, student_map)
    if group:
        logging.info(f"    [FUZZY MATCH - {level}] {name} -> podobnost: {similarity:.2%}")
        return group, True, level

    # 3. FALLBACK - ak máme fallback skupinu z názvu súboru
    if fallback_group:
        return str(fallback_group), False, "FALLBACK"

    # 4. NEZNÁMA - žiadne riešenie
    return "Neznama", False, "UNKNOWN"
