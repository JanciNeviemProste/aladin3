"""
ALADIN3 - PDF Page Analysis

Functions for detecting document types, page types, page ordering,
module numbers, and validating page pairs.

Moved from SWOT.py:
- detect_document_type                     (line ~2157)
- detect_page_type                         (line ~2187)
- detect_page_order                        (line ~1613)
- detect_module_number                     (line ~1754)
- validate_page_pair                       (line ~2230)
- validate_and_adjust_page_pair_with_retry (line ~2318)
"""

import os
import re
import logging
from typing import Any, Dict, Tuple, Optional

from PIL import ImageEnhance, ImageFilter
from PyPDF2 import PdfReader

from swot.config import POPPLER_PATH, OCR_DPI, DEBUG_MODE
from swot.pdf.reader import managed_pdf_images
from swot.ocr.engine import _ocr_with_timeout
from swot.ocr.cache import cached_enhanced_ocr, get_page_hash
from swot.matching.names import extract_full_name


def detect_document_type(text: str) -> str:
    """
    Určí typ dokumentu na základe obsahu textu.
    Vracia: "GDPR", "PP" alebo "NEZNAMY"
    Používa rozšírený zoznam keywords pre robustnejšiu detekciu.
    """
    text_lower = text.lower()

    # Rozšírené keywords pre PP (Preberací protokol)
    pp_keywords = [
        'preberac', 'protokol', 'dodavka', 'prevzat',
        'PP -', 'preberaci', 'dodavatel', 'objednavatel'
    ]

    # Rozšírené keywords pre GDPR
    gdpr_keywords = [
        'gdpr', 'osobne udaje', 'spracovan', 'ochrana udajov',
        'GDPR -', 'osobnych udajov', 'subor so spracovanim'
    ]

    # Kontrola PP keywords
    if any(kw in text_lower for kw in pp_keywords):
        return "PP"

    # Kontrola GDPR keywords
    if any(kw in text_lower for kw in gdpr_keywords):
        return "GDPR"

    return "NEZNAMY"


def detect_page_type(text: str) -> str:
    """
    Detekuje typ strany na základe obsahu.

    Args:
        text: OCR alebo PyPDF2 text zo strany

    Returns:
        "DATA" - obsahuje "Meno a priezvisko:" (prvá strana dokumentu)
        "PODPISY" - obsahuje "Podpis", "Dátum", ale NIE "Meno a priezvisko:"
        "HEADER" - obsahuje iba header keywords (MINISTERSTVO, LOGO, etc.)
        "UNKNOWN" - neznámy typ
    """
    text_lower = text.lower()

    # OPRAVA: Fuzzy pattern matching pre "meno a priezvisko" (toleruje OCR chyby)
    # Pattern: "meno" + optional ":" + optional whitespace + optional "a" + optional whitespace + "priezvisko" + optional ":"
    # Zachytí: "meno a priezvisko:", "Meno:a priezvisko:", "menoapriezvisko", "meno : a priezvisko", atď.
    meno_pattern = re.compile(
        r'meno\s*:?\s*a?\s*priezvisko\s*:?',
        re.IGNORECASE
    )

    if meno_pattern.search(text):
        return "DATA"

    # Detekcia PODPISY strany (druhá strana dokumentu)
    podpisy_keywords = ['podpis', 'datum', 'dátum', 'preberajuci', 'odovzdavajuci']
    if any(kw in text_lower for kw in podpisy_keywords):
        return "PODPISY"

    # Detekcia HEADER strany
    header_keywords = ['ministerstvo', 'investicii', 'regionalneho rozvoja',
                       'informatizacie', 'slovenskej republiky', 'financovany',
                       'europskou uniou', 'plan obnovy']
    header_count = sum(1 for kw in header_keywords if kw in text_lower)

    # Ak má 3+ header keywords a žiadne data keywords, je to HEADER
    if header_count >= 3:
        return "HEADER"

    return "UNKNOWN"


def detect_page_order(reader: Any, input_filename: str) -> int:
    """
    Detekuje či PDF má data-first alebo header-first štruktúru.

    PROBLÉM: Niektoré PDF majú študentské dáta na párnych stranách (0,2,4...),
    iné majú dáta na nepárnych stranách (1,3,5...).

    VYLEPŠENIE (KROK 5): Testuje viacero strán pomocou detect_page_type(),
    nie iba prvú stranu.

    Args:
        reader: PdfReader objekt
        input_filename: názov súboru (pre OCR fallback)

    Returns:
        int: 0 pre data-first, 1 pre header-first
    """
    # Import enhanced_ocr here to avoid circular import
    from swot.ocr.engine import enhanced_ocr

    total_pages = len(reader.pages)
    if total_pages == 0:
        return 0

    # Test prvej strany (pôvodná logika)
    page0_has_data = False
    try:
        text = reader.pages[0].extract_text() or ""
        if not text.strip():
            # OPRAVA 5: Use context manager for memory safety
            with managed_pdf_images(
                input_filename, first_page=1, last_page=1,
                poppler_path=POPPLER_PATH, dpi=200
            ) as pages_image:
                if pages_image:
                    text = enhanced_ocr(pages_image[0], aggressive=False)

        page_type = detect_page_type(text)
        page0_has_data = (page_type == "DATA")

    except Exception as e:
        logging.warning(f"Page order detection on page 0 failed: {e}")

    # NOVÉ: Test druhej strany pre potvrdenie
    if total_pages > 1:
        page1_has_data = False
        try:
            text = reader.pages[1].extract_text() or ""
            if not text.strip():
                # OPRAVA 5: Use context manager for memory safety
                with managed_pdf_images(
                    input_filename, first_page=2, last_page=2,
                    poppler_path=POPPLER_PATH, dpi=200
                ) as pages_image:
                    if pages_image:
                        text = enhanced_ocr(pages_image[0], aggressive=False)

            page_type = detect_page_type(text)
            page1_has_data = (page_type == "DATA")

        except Exception as e:
            logging.warning(f"Page order detection on page 1 failed: {e}")

        # Rozhodnutie na základe oboch strán
        if page0_has_data and not page1_has_data:
            logging.info(f"  Page order: DATA-FIRST (offset=0) for {input_filename}")
            return 0  # Data-first
        elif not page0_has_data and page1_has_data:
            logging.info(f"  Page order: HEADER-FIRST (offset=1) for {input_filename}")
            return 1  # Header-first
        elif page0_has_data and page1_has_data:
            # Obe strany majú dáta - pravdepodobne nepárne rozdelenie
            logging.warning(f"Both page 0 and 1 have data fields - unusual structure")
            return 0  # Default to data-first

    # Fallback na pôvodnú logiku (ak je iba 1 strana alebo detekcia zlyhala)
    if page0_has_data:
        logging.info(f"  Page order: DATA-FIRST (offset=0) for {input_filename}")
        return 0
    else:
        logging.info(f"  Page order: HEADER-FIRST (offset=1) for {input_filename}")
        return 1


def detect_module_number(filename: str, page_index: int) -> Optional[int]:
    """
    Detekuje číslo modulu z konkrétnej strany PDF pomocou OCR.

    Parametre:
        filename: názov PDF súboru
        page_index: index strany (0-based)

    Vracia:
        int (1-5): číslo detekovaného modulu
        None: ak sa modul nepodarilo detekovať
    """
    try:
        # OPRAVA 5: Use context manager for memory safety
        # Konvertujeme konkrétnu stranu na obrázok s vyšším DPI
        with managed_pdf_images(
            filename,
            first_page=page_index + 1,
            last_page=page_index + 1,
            poppler_path=POPPLER_PATH,
            dpi=OCR_DPI  # Zvýšenie kvality z default 200 na 300 DPI
        ) as pages_image:
            if not pages_image:
                return None

            # Obrežeme na vrchných 35% strany (header) - rozšírené z 25%
            img = pages_image[0].copy()  # Copy to use outside context
        width, height = img.size
        img_cropped = img.crop((0, 0, width, int(height * 0.35)))

        # Predspracovanie obrázka pre lepší OCR
        img_cropped = img_cropped.convert('L')  # Grayscale

        # Zvýšenie kontrastu
        enhancer = ImageEnhance.Contrast(img_cropped)
        img_cropped = enhancer.enhance(2.0)

        # Zaostrenie
        img_cropped = img_cropped.filter(ImageFilter.SHARPEN)

        # Spustíme OCR s optimálnou konfiguráciou
        # FÁZA 7, BOD #4: Use timeout-protected OCR wrapper instead of raw pytesseract
        text = _ocr_with_timeout(img_cropped, psm=6, lang='slk')

        # Vzor 1: Plný vzor - "Názov aktivity/modulu: X. modul"
        pattern_numbered = r'Názov\s+aktivity[/|]modulu:\s*(\d+)\.\s*modul'
        match_numbered = re.search(pattern_numbered, text, re.IGNORECASE)

        if match_numbered:
            module_num = int(match_numbered.group(1))
            if 1 <= module_num <= 4:
                return module_num

        # Vzor 2: Jednoduchší - len "X. modul"
        pattern_simple = r'(\d+)\.\s*modul'
        match_simple = re.search(pattern_simple, text, re.IGNORECASE)

        if match_simple:
            module_num = int(match_simple.group(1))
            if 1 <= module_num <= 4:
                return module_num

        # Vzor 3: Nadstavbový modul (plný vzor)
        pattern_nadstavbovy = r'Názov\s+aktivity[/|Il]modulu:\s*Nadstavbov[yý]\s*modul'
        match_nadstavbovy = re.search(pattern_nadstavbovy, text, re.IGNORECASE)

        if match_nadstavbovy:
            return 5

        # Vzor 4: Nadstavbový modul (jednoduchý)
        pattern_nadstavbovy_simple = r'Nadstavbov[yý]\s*modul'
        match_nadstavbovy_simple = re.search(pattern_nadstavbovy_simple, text, re.IGNORECASE)

        if match_nadstavbovy_simple:
            return 5

        # Debug: Vypíšeme OCR text ak detekcia zlyhala
        logging.info(f"    DEBUG: OCR text zo strany {page_index + 1}:")
        logging.info(f"    {text[:200]}...")

        # Žiadna zhoda nenájdená
        return None

    except Exception as e:
        # Tichá chyba - vrátíme None pre graceful degradation
        return None


def validate_page_pair(reader: Any, page_index1: int, page_index2: int,
                      input_filename: str) -> Tuple[bool, str]:
    """
    Validuje, že dve strany tvoria správny pár dokumentu.

    Args:
        reader: PdfReader object
        page_index1: index prvej strany
        page_index2: index druhej strany
        input_filename: názov súboru (pre OCR fallback)

    Returns:
        (is_valid, reason):
            - (True, "OK") ak pár je validný
            - (False, "reason") ak pár nie je validný
    """
    # Import enhanced_ocr here to avoid circular import
    from swot.ocr.engine import enhanced_ocr

    # Extrakcia textu z oboch strán
    text1 = reader.pages[page_index1].extract_text() or ""
    text2 = reader.pages[page_index2].extract_text() or ""

    # OCR fallback ak PyPDF2 zlyha
    if not text1.strip():
        try:
            # OPRAVA 5: Use context manager for memory safety
            with managed_pdf_images(
                input_filename,
                first_page=page_index1+1,
                last_page=page_index1+1,
                poppler_path=POPPLER_PATH,
                dpi=OCR_DPI
            ) as pages_image:
                if pages_image:
                    text1 = enhanced_ocr(pages_image[0])
        except Exception as e:
            logging.error(f"OCR fallback failed for page 1: {e}", exc_info=True)
            # Continue with empty text - graceful fallback

    if not text2.strip():
        try:
            # OPRAVA 5: Use context manager for memory safety
            with managed_pdf_images(
                input_filename,
                first_page=page_index2+1,
                last_page=page_index2+1,
                poppler_path=POPPLER_PATH,
                dpi=OCR_DPI
            ) as pages_image:
                if pages_image:
                    text2 = enhanced_ocr(pages_image[0])
        except Exception as e:
            logging.error(f"OCR fallback failed for page 2: {e}", exc_info=True)
            # Continue with empty text - graceful fallback

    # Detekcia typov strán
    type1 = detect_page_type(text1)
    type2 = detect_page_type(text2)

    # Validácia páru
    # Validný pár: DATA + PODPISY
    if type1 == "DATA" and type2 == "PODPISY":
        return True, "OK"

    # Validný pár: DATA + UNKNOWN (druhá strana sa nepodarilo rozpoznať)
    if type1 == "DATA" and type2 == "UNKNOWN":
        return True, "OK (druhá strana nerozpoznaná)"

    # Nevalidný pár: HEADER + ...
    if type1 == "HEADER":
        return False, f"Prvá strana je HEADER (nie DATA) - {page_index1}"

    # Nevalidný pár: DATA + DATA (obe strany sú DATA)
    if type1 == "DATA" and type2 == "DATA":
        return False, f"Obe strany majú pole 'Meno a priezvisko' - možno chýba HEADER strana"

    # Nevalidný pár: UNKNOWN + ... (spustí alternatívne párovanie)
    if type1 == "UNKNOWN":
        return False, f"UNKNOWN page - Prvá strana nerozpoznaná (žiadne 'Meno a priezvisko')"

    # Inak považujeme za OK (fallback)
    return True, "OK (fallback)"


def validate_and_adjust_page_pair_with_retry(
    reader: Any,
    page_index: int,
    filename: str
) -> Tuple[int, bool, str]:
    """
    OPRAVA 9: Validuje pár stran a skúša alternatívne párovanie ak je potrebné.

    Extrahovaná duplikovaná logika z process_document_pair a process_hybrid_pair.

    Parametre:
        reader: PdfReader objekt
        page_index: index prvej strany páru
        filename: cesta k PDF súboru (pre logging)

    Vracia:
        (adjusted_page_index, is_valid, reason)
        - adjusted_page_index: finálny index prvej strany (môže byť page_index+1 ak preskočíme HEADER)
        - is_valid: True ak je pár validný
        - reason: dôvod nevalidnosti alebo "OK"
    """
    total_pages = len(reader.pages)

    # Overenie, že máme dosť strán
    if page_index + 1 >= total_pages:
        return page_index, False, "Not enough pages"

    # Primárna validácia páru
    is_valid, reason = validate_page_pair(reader, page_index, page_index + 1, filename)

    if not is_valid:
        logging.warning(f"  [VAROVANIE] Pár ({page_index},{page_index+1}) nie je validný: {reason}")

        # Skúsime alternatívne párovanie ak je HEADER alebo UNKNOWN problém
        # OPRAVA: Multi-skip - skúsiť preskočiť až MAX_SKIP strán
        MAX_SKIP = 4  # Maximum strán na preskočenie

        if ("HEADER" in reason or "UNKNOWN" in reason):
            # Skúšame postupne (index+1, index+2), (index+2, index+3), atď.
            for skip in range(1, MAX_SKIP + 1):
                alt_index1 = page_index + skip
                alt_index2 = page_index + skip + 1

                # Kontrola, či máme dosť strán
                if alt_index2 >= total_pages:
                    break

                logging.info(f"    [INFO] Skúšam alternatívne párovanie (skip={skip}): ({alt_index1},{alt_index2})")
                is_valid_alt, reason_alt = validate_page_pair(
                    reader, alt_index1, alt_index2, filename
                )

                if is_valid_alt:
                    # Použijeme alternatívny pár (preskočíme HEADER/UNKNOWN strany)
                    logging.info(f"    [OK] Alternatívne párovanie úspešné po {skip} skips!")
                    return alt_index1, True, f"OK (alternative pairing, skipped {skip} pages)"
                elif "HEADER" not in reason_alt and "UNKNOWN" not in reason_alt:
                    # Ak alternatíva zlyhá z iného dôvodu než HEADER/UNKNOWN, prestaneme skúšať
                    logging.info(f"    [INFO] Alternatíva zlyhala ({reason_alt}), zastavujem multi-skip")
                    break

        # Žiadna alternatíva nefungovala, vrátime pôvodný nevalidný pár
        return page_index, False, reason

    # Pár je validný
    return page_index, True, "OK"
