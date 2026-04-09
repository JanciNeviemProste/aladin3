"""
ALADIN3 - Attendance Sheet Processing

Functions for splitting combined attendance sheets and extracting
student names from attendance PDFs via OCR.

Moved from SWOT.py:
- split_attendance_sheet        (line ~1844)
- extract_names_from_attendance (line ~1910)
- extract_group_number          (line ~2147)
"""

import os
import re
import logging
from typing import Any, Dict, List, Tuple, Optional

from PyPDF2 import PdfReader, PdfWriter

from swot.config import POPPLER_PATH, OCR_DPI, OUTPUT_ROOT_FOLDER, DEBUG_MODE
from swot.pdf.reader import managed_pdf_images
from swot.ocr.engine import enhanced_ocr
from swot.matching.names import remove_diacritics


def extract_group_number(filename: str) -> str:
    """
    Extrahuje číslo skupiny z názvu PDF súboru.
    """
    match = re.search(r'(\d+)', filename)
    if match:
        return match.group(1)
    return "Unknown"


def split_attendance_sheet(filename: str, group_num: str) -> bool:
    """
    Rozdelí kombinovanú prezenčnú listinu na jednotlivé moduly.
    Detekuje číslo modulu pomocou OCR namiesto predpokladu o poradí.

    Parametre:
        filename: názov kombinovaného PDF súboru
        group_num: číslo skupiny

    Vytvorí súbory: {group_num} - 1.pdf, {group_num} - 2.pdf, ..., {group_num} - 5.pdf
    Vracia: True pri úspechu (aspoň 1 modul rozdelený), False pri chybe
    """
    from swot.pdf.page_analysis import detect_module_number

    try:
        logging.info(f"  Rozdelujem: {filename} (Skupina {group_num})")

        reader = PdfReader(filename)
        total_pages = len(reader.pages)

        logging.info(f"    Najdenych {total_pages} stran, detegovanie modulov...")

        # Štatistika spracovania
        processed_count = 0
        skipped_count = 0

        # Vytvoríme priečinok skupiny ak neexistuje
        group_folder = os.path.join(OUTPUT_ROOT_FOLDER, f"Skupina {group_num}")
        os.makedirs(group_folder, exist_ok=True)

        # Iterujeme cez všetky strany a detekujeme moduly
        for page_index in range(total_pages):
            # Detekujeme číslo modulu pomocou OCR
            module_num = detect_module_number(filename, page_index)

            if module_num is None:
                logging.warning(f"    VAROVANIE: Strana {page_index + 1} - nepodarilo sa detekovat modul, preskakujem")
                skipped_count += 1
                continue

            # Názov výstupného súboru v priečinku skupiny
            output_filename = os.path.join(group_folder, f"{group_num} - {module_num}.pdf")

            # Kontrola, či súbor už existuje
            if os.path.exists(output_filename):
                logging.info(f"    Preskakujem modul {module_num} (strana {page_index + 1}): {output_filename} už existuje")
                continue

            # Vytvoríme nový PDF s jednou stranou
            writer = PdfWriter()
            writer.add_page(reader.pages[page_index])

            with open(output_filename, "wb") as out_file:
                writer.write(out_file)

            logging.info(f"    Vytvorene: {output_filename} (detekovaný modul {module_num} zo strany {page_index + 1})")
            processed_count += 1

        # Sumár spracovania
        logging.info(f"    Sumár: {processed_count} modulov vytvorených, {skipped_count} strán preskočených")

        # Úspech, ak sme vytvorili aspoň 1 modul
        return processed_count > 0

    except Exception as e:
        logging.error(f"    CHYBA pri rozdelovani {filename}: {e}")
        return False


def extract_names_from_attendance(filename: str) -> List[str]:
    """
    Extrahuje mená študentov z prezenčnej listiny pomocou OCR.
    Hľadá text za "Meno a priezvisko" v tabuľke.
    Vracia zoznam mien vo formáte "Priezvisko Meno" (bez diakritiky).
    """
    logging.info(f"  Citam prezenčnu listinu: {filename}")

    try:
        # OPRAVA 5: Use context manager for memory safety
        # Konvertujeme PDF na obrázok a spustíme OCR
        with managed_pdf_images(
            filename,
            first_page=1,
            last_page=1,
            poppler_path=POPPLER_PATH,
            dpi=OCR_DPI  # Vyššie DPI pre lepšiu kvalitu OCR
        ) as pages_image:
            if not pages_image:
                return []

            text = enhanced_ocr(pages_image[0])  # Použitie vylepšeného OCR

        names = []
        lines = text.splitlines()

        # Hľadáme riadky s menami - zvyčajne začínajú číslom (ID) a obsahujú Meno Priezvisko
        for line in lines:
            line = line.strip()

            # Pattern: číslo na začiatku, potom identifikátor, potom Meno Priezvisko
            # Príklad: "1 V3H5C9 Kristína Dulajová Petrichivika 7 / 8, 03601 Martin"
            match = re.search(r'^\d+\s+[A-Z0-9]+\s+([A-ZÁČĎÉÍĽŇÓŔŠŤÚÝŽ][a-záčďéíľňóŕšťúýž]+(?:\s+[A-ZÁČĎÉÍĽŇÓŔŠŤÚÝŽ][a-záčďéíľňóŕšťúýž]+)*)', line, re.UNICODE)

            if match:
                full_name = match.group(1).strip()

                # Odstránime tituly a čiarky
                from swot.matching.names import remove_titles
                full_name = remove_titles(full_name)

                words = full_name.split()
                if len(words) >= 2:
                    # V prezenčke je "Meno Priezvisko", chceme "Priezvisko Meno"
                    name_formatted = f"{words[-1]} {words[0]}"
                    # Odstránime diakritiku pre ľahšie porovnávanie
                    name_normalized = remove_diacritics(name_formatted)
                    names.append(name_normalized)
                    logging.info(f"    Najdene: {name_normalized}")

        return names

    except Exception as e:
        logging.error(f"  Chyba pri citani prezenčky {filename}: {e}")
        return []
