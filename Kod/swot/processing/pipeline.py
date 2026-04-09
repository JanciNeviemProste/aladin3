"""
ALADIN3 - Document Processing Pipeline

Core functions for extracting text/names from PDF pages and processing
individual document pairs (GDPR/PP) into output files.

Moved from SWOT.py:
- _extract_and_process_page (line ~2385)
- process_document_pair     (line ~2501)
- process_hybrid_pair       (line ~2726)
"""

import os
import logging
from typing import Any, Dict, List, Tuple, Optional

from PyPDF2 import PdfReader, PdfWriter

from swot.config import (
    POPPLER_PATH, OCR_DPI, OCR_DPI_AGGRESSIVE, OUTPUT_ROOT_FOLDER,
    DEBUG_MODE, ENABLE_EASYOCR_FALLBACK, EASYOCR_LANG,
    _quality_cache, _learning_stats, MAX_FILE_COUNTER,
)
from swot.pdf.reader import managed_pdf_images
from swot.pdf.page_analysis import (
    detect_document_type, detect_page_type,
    validate_page_pair, validate_and_adjust_page_pair_with_retry,
)
from swot.ocr.engine import _ocr_with_timeout, easyocr_fallback
from swot.ocr.quality import assess_image_quality_cached
from swot.ocr.cache import cached_enhanced_ocr, get_page_hash
from swot.matching.names import extract_full_name, sanitize_filename
from swot.students.student_map import determine_group
from swot.security import validate_output_path, log_processing_error
from swot.processing.stats import ProcessingResult, init_group_stats, merge_result_into_stats


def _extract_and_process_page(
    reader: Any,
    page_index: int,
    filename: str,
    student_map: Dict[str, str],
    fallback_group: str,
    doc_type: Optional[str] = None
) -> Tuple[str, str, str, str]:
    """
    Helper function: Extract text, name, doc_type, and group from a PDF page.

    Shared logic for process_document_pair and process_hybrid_pair.
    Eliminates 79.5% code duplication (FÁZA 5, BOD #2).

    Args:
        reader: PyPDF2 PdfReader object
        page_index: Page index (0-based)
        filename: PDF filename for OCR caching
        student_map: Student name -> group mapping
        fallback_group: Group to use if not found in student_map
        doc_type: Document type (GDPR/PP) or None for auto-detection

    Returns:
        (text, full_name, doc_type, assigned_group)
    """
    # 1. Extract text with OCR fallback
    text = reader.pages[page_index].extract_text() or ""
    if not text.strip():
        # FÁZA 6, BOD #4: Adaptive DPI selection based on image quality
        try:
            # Quick quality check on thumbnail (fast, low-res preview)
            # FÁZA 7, BOD #3: Cache quality assessment to avoid redundant checks in retry logic
            with managed_pdf_images(
                filename,
                first_page=page_index+1,
                last_page=page_index+1,
                poppler_path=POPPLER_PATH,
                dpi=72  # Thumbnail for quality assessment
            ) as thumbnail:
                if thumbnail:
                    quality, recommended_dpi = assess_image_quality_cached(filename, page_index, thumbnail[0])
                else:
                    quality, recommended_dpi = 'MEDIUM', OCR_DPI

            # OCR fallback - IMPROVEMENT 1: with caching + adaptive DPI
            # OPRAVA 5: Use context manager for memory safety
            page_hash = get_page_hash(filename, page_index, recommended_dpi)
            with managed_pdf_images(
                filename,
                first_page=page_index+1,
                last_page=page_index+1,
                poppler_path=POPPLER_PATH,
                dpi=recommended_dpi  # Adaptive DPI based on quality
            ) as pages_image:
                if pages_image:
                    text = cached_enhanced_ocr(pages_image[0], page_hash, aggressive=False)
        except Exception as e:
            logging.error(f"  OCR zlyhalo na strane {page_index+1}: {e}")
            text = ""

    # 2. Detect document type (if not provided)
    if doc_type is None:
        doc_type = detect_document_type(text)

    # 3. Extract name
    full_name = extract_full_name(text)

    # 4. FÁZA 6, BOD #4: AGGRESSIVE OCR RETRY with adaptive DPI
    if full_name == "Unknown Unknown":
        try:
            # FÁZA 7, BOD #3: Reuse cached quality assessment (no need for 2nd thumbnail conversion!)
            # Previously: Assessed quality again -> redundant PDF conversion + assessment
            # Now: Retrieve from cache (50% cache hit rate on retry paths)
            if f"{os.path.basename(filename)}:p{page_index}" in _quality_cache:
                quality, base_dpi = _quality_cache[f"{os.path.basename(filename)}:p{page_index}"]
                aggressive_dpi = max(400, base_dpi)
            else:
                # Fallback: if cache miss (shouldn't happen), assess now
                with managed_pdf_images(
                    filename,
                    first_page=page_index+1,
                    last_page=page_index+1,
                    poppler_path=POPPLER_PATH,
                    dpi=72  # Thumbnail for quality check
                ) as thumbnail:
                    if thumbnail:
                        quality, base_dpi = assess_image_quality_cached(filename, page_index, thumbnail[0])
                        # Aggressive mode: use at least 400 DPI, up to 600 for VERY_LOW
                        aggressive_dpi = max(400, base_dpi)
                    else:
                        aggressive_dpi = OCR_DPI_AGGRESSIVE

            # OPRAVA 5: Use context manager for memory safety
            page_hash_hq = get_page_hash(filename, page_index, aggressive_dpi)
            with managed_pdf_images(
                filename,
                first_page=page_index+1,
                last_page=page_index+1,
                poppler_path=POPPLER_PATH,
                dpi=aggressive_dpi  # Adaptive aggressive DPI
            ) as pages_image_hq:
                if pages_image_hq:
                    text_retry = cached_enhanced_ocr(pages_image_hq[0], page_hash_hq, aggressive=True)
                    full_name_retry = extract_full_name(text_retry)
                    if full_name_retry != "Unknown Unknown":
                        full_name = full_name_retry
                        text = text_retry  # Update text pre OCR sample
                        logging.info(f"    [OCR RETRY SUCCESS] Extracted: {full_name} (DPI: {aggressive_dpi})")
                    # FÁZA 7, BOD #5: EasyOCR fallback v aggressive retry
                    elif ENABLE_EASYOCR_FALLBACK:
                        text_easy = easyocr_fallback(pages_image_hq[0], lang=EASYOCR_LANG)
                        if text_easy and len(text_easy) >= 10:
                            full_name_easy = extract_full_name(text_easy)
                            if full_name_easy != "Unknown Unknown":
                                full_name = full_name_easy
                                text = text_easy
                                logging.info(f"    [EASYOCR RETRY SUCCESS] Extracted: {full_name}")
        except Exception as e:
            logging.error(f"  High-DPI OCR retry failed: {e}")

    # 4b. FÁZA 7: ROI cropping - OCR na výreze stránky kde býva meno
    if full_name == "Unknown Unknown":
        try:
            roi_dpi = max(400, OCR_DPI_AGGRESSIVE)
            with managed_pdf_images(
                filename,
                first_page=page_index+1,
                last_page=page_index+1,
                poppler_path=POPPLER_PATH,
                dpi=roi_dpi
            ) as roi_pages:
                if roi_pages:
                    roi_img = roi_pages[0]
                    width, height = roi_img.size
                    # Výrez: 25-60% výšky, 0-75% šírky (oblast kde býva "Meno a priezvisko:")
                    roi_crop = roi_img.crop((0, int(height * 0.25), int(width * 0.75), int(height * 0.60)))
                    roi_text = _ocr_with_timeout(roi_crop, psm=6, lang='slk')
                    if roi_text and roi_text.strip():
                        full_name_roi = extract_full_name(roi_text)
                        if full_name_roi != "Unknown Unknown":
                            full_name = full_name_roi
                            logging.info(f"    [ROI CROP SUCCESS] Extracted: {full_name} (DPI: {roi_dpi})")
        except Exception as e:
            logging.debug(f"  ROI cropping OCR failed: {e}")

    # 4c. FÁZA 7, BOD #6: Track OCR success by image quality for learning
    try:
        cache_key = f"{os.path.basename(filename)}:p{page_index}"
        if cache_key in _quality_cache:
            quality_level = _quality_cache[cache_key][0]
            if quality_level in _learning_stats['ocr_success_by_quality']:
                _learning_stats['ocr_success_by_quality'][quality_level]['attempts'] += 1
                if full_name != "Unknown Unknown":
                    _learning_stats['ocr_success_by_quality'][quality_level]['success'] += 1
    except Exception:
        pass  # Non-critical tracking, don't fail on errors

    # 5. Determine group
    assigned_group, found_in_attendance, match_level = determine_group(full_name, fallback_group, student_map)

    return text, full_name, doc_type, assigned_group


def process_document_pair(reader: Any, page_index: int, pair_num: int, total_pairs: int,
                          doc_type: str, group: str, student_map: Dict[str, str], input_filename: str) -> Tuple[Any, Optional[str], Optional[str], int, int]:
    """
    Spracuje jeden document pair (2 strany) z input súboru.
    Returns: (ProcessingResult, full_name, assigned_group, pair_num, total_pairs)
    """
    result = ProcessingResult()

    try:
        # 0. VALIDÁCIA PÁRU - OPRAVA 9: použitie extrahovanej funkcie
        # Overenie, že strany tvoria správny pár pred spracovaním
        page_index, is_valid, reason = validate_and_adjust_page_pair_with_retry(
            reader, page_index, input_filename
        )

        if not is_valid:
            # Validation zlyhala, vrátime chybu
            result.failed = 1
            result.errors.append(f"{input_filename} pages {page_index}-{page_index+1}: {reason}")
            if doc_type == 'GDPR':
                result.gdpr_failed = 1
            elif doc_type == 'PP':
                result.pp_failed = 1
            return result, None, None, pair_num, total_pairs

        # 1-3. Extract text, name, and determine group - FÁZA 5, BOD #2: Use helper to eliminate duplication
        text, full_name, _, assigned_group = _extract_and_process_page(
            reader, page_index, input_filename, student_map, group, doc_type=doc_type
        )

        # Determine if student was found in attendance (for missing student tracking)
        _, found_in_attendance, match_level = determine_group(full_name, group, student_map)

        # 4. Record missing student
        if not found_in_attendance:
            # Získaj OCR text sample pre Unknown Unknown
            ocr_debug = ""
            if full_name == "Unknown Unknown" and text:
                ocr_debug = text[:300].replace('\n', ' ')

            result.missing_students.append({
                'name': full_name,
                'doc_type': doc_type,
                'assigned_group': assigned_group,
                'source_file': input_filename,
                'match_level': match_level,
                'ocr_sample': ocr_debug if ocr_debug else None
            })

        # 5. Create folder structure (FIX B: Path traversal protection)
        # OPRAVA: Nepridávaj "Skupina" prefix ak grupa už začína "GDPR" alebo "Skupina"
        group_name = assigned_group if assigned_group.startswith(("GDPR", "Skupina")) else f"Skupina {assigned_group}"
        group_folder = validate_output_path(OUTPUT_ROOT_FOLDER, group_name)
        type_folder = validate_output_path(str(group_folder), doc_type)
        os.makedirs(type_folder, exist_ok=True)

        # 6. Create 2-page PDF
        writer = PdfWriter()

        # Bounds check pre nepárne strany
        if page_index + 1 >= len(reader.pages):
            logging.warning(f"    [!] VAROVANIE: Nepárny počet strán, preskakujem poslednú stranu")
            result.failed = 1
            result.errors.append(f"{input_filename}: Odd number of pages, skipping page {page_index+1}")
            return result, None, None, pair_num, total_pairs

        writer.add_page(reader.pages[page_index])
        writer.add_page(reader.pages[page_index + 1])

        # 7. Generate unique filename (with sanitization)
        safe_name = sanitize_filename(full_name)
        base_filename = f"{doc_type} - {safe_name}.pdf"
        output_path = os.path.join(type_folder, base_filename)
        counter = 1
        # OPRAVA 4: Add MAX_FILE_COUNTER limit to prevent infinite loop
        while os.path.exists(output_path):
            if counter > MAX_FILE_COUNTER:
                raise RuntimeError(
                    f"Exceeded max file counter {MAX_FILE_COUNTER} for {base_filename}. "
                    f"Possible disk full or too many duplicates."
                )
            output_path = os.path.join(type_folder, f"{doc_type} - {safe_name}_{counter}.pdf")
            counter += 1

        # 8. Write PDF
        with open(output_path, "wb") as out_file:
            writer.write(out_file)

        # 9. Record success
        result.success = 1
        result.files.append(output_path)

        if doc_type == 'GDPR':
            result.gdpr_success = 1
        elif doc_type == 'PP':
            result.pp_success = 1

        # 10. Update group stats
        if assigned_group not in result.by_group:
            result.by_group[assigned_group] = {'gdpr': False, 'pp': False, 'errors': []}
        result.by_group[assigned_group][doc_type.lower()] = True

        return result, full_name, assigned_group, pair_num, total_pairs

    except Exception as e:
        # Record error
        result.failed = 1
        error_msg = f"{input_filename} page {page_index+1}: {str(e)}"
        result.errors.append(error_msg)

        if doc_type == 'GDPR':
            result.gdpr_failed = 1
        elif doc_type == 'PP':
            result.pp_failed = 1

        return result, None, None, pair_num, total_pairs


def process_hybrid_pair(reader: Any, page_index: int, pair_num: int, total_pairs: int,
                        filename: str, student_map: Dict[str, str], fallback_group: Optional[str]) -> Tuple[Any, Optional[str], Optional[str], Optional[str], int, int]:
    """
    Spracuje jeden document pair z hybrid súboru.
    Detekuje typ (GDPR/PP) automaticky.
    Returns: (ProcessingResult, full_name, assigned_group, doc_type, pair_num, total_pairs)
    """
    result = ProcessingResult()
    total_pages = len(reader.pages)

    try:
        # 0. VALIDÁCIA PÁRU - OPRAVA 9: použitie extrahovanej funkcie
        # Overenie, že strany tvoria správny pár pred spracovaním
        page_index, is_valid, reason = validate_and_adjust_page_pair_with_retry(
            reader, page_index, filename
        )

        if not is_valid:
            # Validation zlyhala, vrátime chybu
            result.failed = 1
            result.errors.append(f"{filename} pages {page_index}-{page_index+1}: {reason}")
            return result, None, None, None, pair_num, total_pairs

        # 1-3. Extract text, name, detect doc_type, and determine group - FÁZA 5, BOD #2: Use helper to eliminate duplication
        group = fallback_group if fallback_group else "X"
        text, full_name, doc_type, assigned_group = _extract_and_process_page(
            reader, page_index, filename, student_map, group, doc_type=None  # Auto-detect doc_type
        )

        if doc_type == "NEZNAMY":
            result.failed = 1
            result.errors.append(f"{filename} page {page_index+1}: Neznamy typ dokumentu")
            return result, None, None, None, pair_num, total_pairs

        # Determine if student was found in attendance (for missing student tracking)
        _, found_in_attendance, match_level = determine_group(full_name, group, student_map)

        # 4. Record missing student
        if not found_in_attendance:
            # Získaj OCR text sample pre Unknown Unknown
            ocr_debug = ""
            if full_name == "Unknown Unknown" and text:
                ocr_debug = text[:300].replace('\n', ' ')

            result.missing_students.append({
                'name': full_name,
                'doc_type': doc_type,
                'assigned_group': assigned_group,
                'source_file': filename,
                'match_level': match_level,
                'ocr_sample': ocr_debug if ocr_debug else None
            })

        # 5. Create folder structure (FIX B: Path traversal protection)
        # OPRAVA: Nepridávaj "Skupina" prefix ak grupa už začína "GDPR" alebo "Skupina"
        group_name = assigned_group if assigned_group.startswith(("GDPR", "Skupina")) else f"Skupina {assigned_group}"
        group_folder = validate_output_path(OUTPUT_ROOT_FOLDER, group_name)
        type_folder = validate_output_path(str(group_folder), doc_type)
        os.makedirs(type_folder, exist_ok=True)

        # 6. Create 2-page PDF
        writer = PdfWriter()
        writer.add_page(reader.pages[page_index])
        if page_index + 1 < total_pages:
            writer.add_page(reader.pages[page_index + 1])

        # 7. Generate unique filename (with sanitization)
        safe_name = sanitize_filename(full_name)
        base_filename = f"{doc_type} - {safe_name}.pdf"
        output_path = os.path.join(type_folder, base_filename)
        counter = 1
        # OPRAVA 4: Add MAX_FILE_COUNTER limit to prevent infinite loop
        while os.path.exists(output_path):
            if counter > MAX_FILE_COUNTER:
                raise RuntimeError(
                    f"Exceeded max file counter {MAX_FILE_COUNTER} for {base_filename}. "
                    f"Possible disk full or too many duplicates."
                )
            output_path = os.path.join(type_folder, f"{doc_type} - {safe_name}_{counter}.pdf")
            counter += 1

        # 8. Write PDF
        with open(output_path, "wb") as out_file:
            writer.write(out_file)

        # 9. Record success
        result.success = 1
        result.files.append(output_path)

        if doc_type == 'GDPR':
            result.gdpr_success = 1
        elif doc_type == 'PP':
            result.pp_success = 1

        # 10. Update group stats
        if assigned_group not in result.by_group:
            result.by_group[assigned_group] = {'gdpr': False, 'pp': False, 'errors': []}
        result.by_group[assigned_group][doc_type.lower()] = True

        return result, full_name, assigned_group, doc_type, pair_num, total_pairs

    except Exception as e:
        # Record error
        result.failed = 1
        error_msg = f"{filename} page {page_index+1}: {str(e)}"
        result.errors.append(error_msg)

        return result, None, None, None, pair_num, total_pairs
