"""
ALADIN3 - Name extraction and normalization functions.

Moved from SWOT.py:
- sanitize_filename
- remove_diacritics
- normalize_ocr_errors
- remove_titles
- extract_full_name (with OCR-tolerant patterns, PP patterns, multi-line scanning)
"""

import re
import unicodedata
import logging
from difflib import SequenceMatcher
from typing import Optional

from swot.config import DEBUG_MODE, FUZZY_THRESHOLD_FALLBACK


def sanitize_filename(name: str) -> str:
    r"""
    Remove invalid filesystem characters from filename.
    Windows invalid chars: < > : " / \ | ? *
    """
    invalid_chars = r'[<>:"/\\|?*]'
    return re.sub(invalid_chars, '_', name)


def remove_diacritics(input_str: str) -> str:
    """
    Odstrani diakritiku zo zadaneho retazca.
    Pouziva Unicode normalizaciu (NFD) a vynechava kombinovane znaky.
    """
    nfkd_form = unicodedata.normalize('NFD', input_str)
    return "".join([c for c in nfkd_form if not unicodedata.combining(c)])


def normalize_ocr_errors(text: str) -> str:
    """
    Normalize common Slovak OCR errors before fuzzy matching.

    FAZA 6, BOD #1: OCR error-aware matching

    Maps common OCR mistakes to canonical characters:
    - Diacritics: i->i, l->l, c->c, s->s, z->z, y->y, a->a, e->e, u->u, n->n, o->o, r->r
    - Visual similarities: 0->o, 1->l, 5->s (context-dependent), 8->b
    - Case normalization: all lowercase

    Args:
        text: Input text (name) potentially with OCR errors

    Returns:
        Normalized text suitable for fuzzy matching

    Example:
        >>> normalize_ocr_errors("Jan Novak")
        'jan novak'
        >>> normalize_ocr_errors("N0vak")  # 0->o
        'novak'
        >>> normalize_ocr_errors("H0rvath Jan")  # 0->o, 1 stays 1 (not between letters)
        'horvath jan'
    """
    # Remove diacritics (reuse existing function)
    text = remove_diacritics(text)

    # Convert to lowercase
    text = text.lower()

    # Additional OCR error patterns (digit->letter when surrounded by letters)
    ocr_error_map = {
        '0': 'o',   # Zero -> O (most common OCR error)
        '1': 'l',   # One -> L (in names, e.g., "Jan" -> "1an")
        '5': 's',   # Five -> S (less common but occurs)
        '8': 'b',   # Eight -> B (rare but possible)
    }

    for ocr_char, real_char in ocr_error_map.items():
        # Replace digit when adjacent to letters (avoid replacing actual numbers):
        # 1. At word start followed by letter: \b{digit}(?=[a-z])
        # 2. Between letters: (?<=[a-z]){digit}(?=[a-z])
        # 3. At word end preceded by letter: (?<=[a-z]){digit}\b
        pattern = f'\\b{ocr_char}(?=[a-z])|(?<=[a-z]){ocr_char}(?=[a-z])|(?<=[a-z]){ocr_char}\\b'
        text = re.sub(pattern, real_char, text)

    return text.strip()


def remove_titles(name: str) -> str:
    """
    Odstrani akademicke tituly z mena (case-insensitive).
    """
    # Odstranime ciarky a nadbytocne medzery
    name = name.replace(',', '').strip()

    # Zoznam titulov (case-insensitive)
    titles = ['Ing', 'Mgr', 'Dr', 'PhD', 'RNDr', 'JUDr', 'MUDr',
              'PhDr', 'PaedDr', 'ThDr', 'Bc', 'DiS', 'MBA',
              'CSc', 'DrSc', 'doc', 'prof', 'Assoc', 'Prof']

    # Odstranime tituly (aj s bodkou, aj bez)
    words = name.split()
    filtered_words = []
    for word in words:
        # Odstranime bodku z konca slova pre porovnanie
        word_clean = word.rstrip('.')
        # Ak slovo nie je v zozname titulov (case-insensitive), ponechame ho
        if word_clean.lower() not in [t.lower() for t in titles]:
            filtered_words.append(word)

    return ' '.join(filtered_words)


def extract_full_name(text: str) -> str:
    """
    Extrahuje cele meno z textu.
    Hlada riadok s "Meno a priezvisko:" a extrahuje meno.
    Vystup: "Priezvisko Meno" (bez diakritiky a titulov).
    """
    # Zoznam neplatnych slov, ktore nie su mena (z hlaviciek dokumentov)
    invalid_words = ['MINISTERSTVO', 'INVESTICII', 'REGIONALNEHO', 'INFORMATIZACIE',
                     'Financovany', 'Financovan', 'A', 'S', 'M', 'm', 'r', 'jo', 'E', 'J',
                     'ROZVOJA', 'FINANCOVANY', 'EUROPSKEJ', 'UNIE',
                     'PROJEKT', 'PROGRAM', 'OPERACNY', 'INTEGROVANY',
                     'INFORMATIZACIE', 'Europskou', 'TAN', 'SLOVENSKEJ', 'REPUBLIKY',
                     'IVIIINISTELNO', 'Unfe', 'Preberajuci',
                     # Rozsirene - PP varianty
                     'Preberajucer', 'Preberacie', 'Prevzatie',
                     # Funding varianty
                     'FINANCOVANE', 'FINANCOVANIE',
                     # EU varianty
                     'EUROPSKOU', 'EUROPSKEJ', 'EUROPSKY',
                     # Education
                     'VYSOKE', 'VZDELAVANIE', 'VZDELAVACI',
                     # National
                     'NARODNY', 'NARODNA', 'NARODNE',
                     # Republic
                     'REPUBLIKA', 'REPUBLIKY', 'REPUBLIKOU',
                     # Slovakia
                     'SLOVENSKO', 'SLOVENSKA', 'SLOVENSKE',
                     # Contract parties
                     'DODAVATEL', 'ODBERAVATEL', 'OBJEDNAVATEL']

    # Pre case-insensitive porovnavanie
    invalid_words_lower = [word.lower() for word in invalid_words]

    # FAZA 7: Rozsirene OCR-tolerantne patterny pre "Meno a priezvisko"
    meno_patterns = [
        re.compile(r'[Mm][e3][n\u0148][o0]\s+[a\u00e1]\s+[Pp]ri[e3]zvisk[o0]\s*:', re.IGNORECASE),
        re.compile(r'[Mm]et[il1][o0]\s+[a\u00e1]\s+[Pp]ri[e3]zvisk[o0]\s*:', re.IGNORECASE),
        re.compile(r'[Mm]en[o0]\s*:?\s*[a\u00e1]\s*:?\s*priezvisk[o0]\s*:', re.IGNORECASE),
    ]
    # PP-specificke patterny
    pp_patterns = [
        re.compile(r'Prebera[j\u00fa]c[i\u00ed]\s*:', re.IGNORECASE),
        re.compile(r'Preberajuc[e\u00ed]\s*:', re.IGNORECASE),
    ]

    def _try_extract_name(name_part: str) -> Optional[str]:
        """Helper: validate and extract name from text after colon."""
        if not name_part or len(name_part) < 5:
            return None
        name_part = remove_titles(name_part)
        name_part = ' '.join(name_part.split())
        words_temp = name_part.split()
        if len(words_temp) == 3 and len(words_temp[1]) == 1:
            name_part = f"{words_temp[0]} {words_temp[2]}"
        words = name_part.split()
        if len(words) >= 2:
            if any(word.lower() in invalid_words_lower for word in words):
                return None
            if not all(3 <= len(word) <= 12 for word in words[:2]):
                return None
            if not any(len(word) > 2 for word in words):
                return None
            full_name = f"{words[-1]} {words[0]}"
            return remove_diacritics(full_name)
        return None

    lines = text.splitlines()
    for line in lines:
        # Hladame riadok, ktory obsahuje "Meno a priezvisko:" (vratane OCR variant)
        line_matches = "Meno a priezvisko:" in line or "meno a priezvisko:" in line.lower()
        if not line_matches:
            for pat in meno_patterns:
                if pat.search(line):
                    line_matches = True
                    break
        if line_matches:
            # Extrahujeme text za dvojbodkou
            parts = line.split(":")
            if len(parts) >= 2:
                name_part = parts[1].strip()
                result = _try_extract_name(name_part)
                if result:
                    return result

    # FALLBACK 1: Fuzzy match na "Meno a priezvisko" (pre OCR chyby)
    for line in lines:
        line_lower = line.lower()
        if SequenceMatcher(None, "meno a priezvisko", line_lower).ratio() > FUZZY_THRESHOLD_FALLBACK:
            parts = line.split(":")
            if len(parts) >= 2:
                result = _try_extract_name(parts[1].strip())
                if result:
                    return result

    # FALLBACK 2: PP-specificke patterny (Preberajuci:)
    for line in lines:
        for pat in pp_patterns:
            if pat.search(line):
                parts = line.split(":")
                if len(parts) >= 2:
                    result = _try_extract_name(parts[1].strip())
                    if result:
                        return result
                break

    # FALLBACK 3: Multi-line scanning - spojit text a hladat cez cely blok
    full_text = ' '.join(lines)
    for pat in meno_patterns:
        match = pat.search(full_text)
        if match:
            # Extrahujeme text po matchi az po dalsiu dvojbodku alebo koniec
            rest = full_text[match.end():].strip()
            # Najdeme text pred dalsim klucovym slovom alebo vzdialenost 80 znakov
            cutoff = min(80, len(rest))
            for delimiter in ['Datum', 'Podpis', 'Adresa', 'Telefon', 'E-mail', '\n']:
                pos = rest.find(delimiter)
                if pos > 0:
                    cutoff = min(cutoff, pos)
            name_candidate = rest[:cutoff].strip()
            # Vycistime od zvyskov
            name_candidate = name_candidate.split('\n')[0].strip()
            result = _try_extract_name(name_candidate)
            if result:
                return result

    # Debug logging pre zlyhane extrakcie
    if DEBUG_MODE:
        logging.warning(f"FAILED EXTRACTION - OCR Text sample: {text[:500]}")
        logging.info(f"    [DEBUG] Extraction failed. First 200 chars: {text[:200]}")

    return "Unknown Unknown"
