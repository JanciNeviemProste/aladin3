"""
ALADIN3 - PDF File Discovery

Functions for finding PDF files in the working directory by naming patterns.

Moved from SWOT.py:
- find_pdf_files              (line ~2089)
- find_hybrid_files           (line ~2109)
- find_group_combined_files   (line ~2125)
- find_attendance_sheets      (line ~1695)
- find_combined_attendance_sheets (line ~1736)
"""

import os
import re
import logging
from typing import List, Tuple
from collections import defaultdict


def find_pdf_files() -> List[Tuple[str, str, str]]:
    """
    Nájde všetky PDF súbory v aktuálnom priečinku s názvom "GDPR - *.pdf" alebo "PP - *.pdf".
    Vracia zoznam tuple (názov_súboru, typ_dokumentu, číslo_skupiny).
    """
    import glob

    pdf_files = []
    pattern = re.compile(r'^(GDPR|PP) - (\d+)\.pdf$')

    for filename in os.listdir('.'):
        match = pattern.match(filename)
        if match:
            doc_type = match.group(1)
            group_num = match.group(2)
            pdf_files.append((filename, doc_type, group_num))

    return sorted(pdf_files, key=lambda x: (x[2], x[1]))  # Zoradené podľa skupiny a typu


def find_hybrid_files() -> List[str]:
    """
    Nájde všetky hybridné PDF súbory (začínajú na "Hybrid").
    Vracia zoznam názvov súborov.
    """
    hybrid_files = []
    pattern = re.compile(r'^Hybrid.*\.pdf$', re.IGNORECASE)

    for filename in os.listdir('.'):
        if pattern.match(filename):
            hybrid_files.append(filename)

    return sorted(hybrid_files)


def find_group_combined_files() -> List[Tuple[str, str]]:
    """
    Nájde všetky kombinované PDF súbory pre skupiny (formát: "Skupina X.pdf").
    Vracia zoznam dvojíc (filepath, group_number).
    """
    combined_files = []
    pattern = re.compile(r'^Skupina\s+(\d+)\.pdf$', re.IGNORECASE)

    # Hľadaj vstupné PDF v parent directory (..)
    parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

    for filename in os.listdir(parent_dir):
        match = pattern.match(filename)
        if match:
            group_num = match.group(1)
            filepath = os.path.join(parent_dir, filename)
            combined_files.append((filepath, group_num))

    return sorted(combined_files, key=lambda x: int(x[1]))


def find_attendance_sheets() -> dict:
    """
    Nájde prezenčné listiny vo formáte "X - Y.pdf" aj v podpriečinkoch skupín.
    Pre každú skupinu vráti VŠETKY moduly (1-5).
    Vracia slovník: {skupina: [názov_súboru1, názov_súboru2, ...]}
    """
    attendance_files = defaultdict(list)
    pattern = re.compile(r'^(\d+) - (\d+)\.pdf$')

    # Hľadáme v aktuálnom priečinku
    for filename in os.listdir('.'):
        match = pattern.match(filename)
        if match:
            group_num = match.group(1)
            session_num = int(match.group(2))
            attendance_files[group_num].append((session_num, filename))

    # Hľadáme aj v priečinkoch skupín
    for item in os.listdir('.'):
        if os.path.isdir(item) and item.startswith('Skupina '):
            folder_path = item
            for filename in os.listdir(folder_path):
                match = pattern.match(filename)
                if match:
                    group_num = match.group(1)
                    session_num = int(match.group(2))
                    full_path = os.path.join(folder_path, filename)
                    attendance_files[group_num].append((session_num, full_path))

    # Pre každú skupinu vyberieme VŠETKY prezenčky (moduly 1-5)
    all_attendance = {}
    for group, sessions in attendance_files.items():
        # Zoradíme podľa čísla modulu (vzostupne)
        sessions.sort(key=lambda x: x[0])
        # Vrátime ZOZNAM všetkých súborov pre danú skupinu
        all_attendance[group] = [session[1] for session in sessions]

    return all_attendance


def find_combined_attendance_sheets() -> List[Tuple[str, str]]:
    """
    Nájde kombinované prezenčné listiny vo formáte "Prezencky - X.pdf" alebo "Prezenčky - X.pdf".
    Vracia zoznam tuple: (názov_súboru, číslo_skupiny)
    """
    combined_files = []
    pattern = re.compile(r'^Prezen[cč]ky - (\d+)\.pdf$')

    for filename in os.listdir('.'):
        match = pattern.match(filename)
        if match:
            group_num = match.group(1)
            combined_files.append((filename, group_num))

    return sorted(combined_files, key=lambda x: x[1])
