"""
ALADIN3 - OCR engine functions (Tesseract + EasyOCR fallback).

Moved from SWOT.py:
- _ocr_with_timeout (Tesseract with timeout protection)
- enhanced_ocr (multi-PSM OCR with adaptive ordering and preprocessing)
- easyocr_fallback (EasyOCR fallback for failed Tesseract attempts)
"""

import os
import logging
import numpy as np
import pytesseract
from typing import Any, List

import swot.config as cfg
from swot.config import (
    DEBUG_MODE,
    TIMEOUT_OCR_PER_PSM,
    ENABLE_EASYOCR_FALLBACK,
    EASYOCR_LANG,
    EASYOCR_GPU,
    EASYOCR_CONFIDENCE_THRESHOLD,
    _learning_stats,
)
from swot.retry import timeout_retry
from swot.ocr.preprocessing import deskew_image, detect_form_layout, advanced_preprocessing


# FAZA 7, BOD #4: OCR Timeout Wrapper (prevent indefinite hangs on Tesseract)
@timeout_retry(max_attempts=2, timeout_seconds=TIMEOUT_OCR_PER_PSM, backoff_factor=1.5)
def _ocr_with_timeout(img, psm: int, lang: str = 'slk') -> str:
    """
    OCR with timeout protection.

    FAZA 7, BOD #4: Wraps pytesseract.image_to_string() with timeout.
    Prevents indefinite hangs on corrupt images or Tesseract crashes.

    Args:
        img: Preprocessed image (PIL or numpy array)
        psm: Page Segmentation Mode (1-13)
        lang: Language code (default: 'slk' for Slovak)

    Returns:
        Extracted text string

    Raises:
        TimeoutError: If OCR exceeds TIMEOUT_OCR_PER_PSM seconds
    """
    custom_config = f'--psm {psm} --oem 3'
    return pytesseract.image_to_string(img, lang=lang, config=custom_config)


def enhanced_ocr(image: Any, retry_count: int = 0, aggressive: bool = False) -> str:
    """
    Vylepseny OCR s preprocessing a multi-level retry logikou.

    VYLEPSENIA (KROK 4):
    - Brightness enhancement (20% zvysenie jasu)
    - Morphological smoothing (redukcia sumu)
    - Progressive PSM fallback (PSM 4 -> PSM 3 -> PSM 11)

    FAZA 6, BOD #2: Adaptive PSM selection
    - Detekuje typ layoutu (FORM vs. TEXT)
    - FORM: PSM 1 (OSD+auto) -> PSM 6 (uniform block) -> PSM 4
    - TEXT: PSM 4 -> PSM 3 -> PSM 11 (original fallback)

    FAZA 6, BOD #3: Advanced preprocessing (OpenCV-based)
    - CLAHE (adaptive histogram equalization)
    - Bilateral filter (noise reduction with edge preservation)
    - Adaptive binarization (local thresholding)
    - Aggressive mode: Otsu + morphological cleanup
    - Performance: +30-40% faster, +5-10% better on poor scans

    Zvysuje presnost OCR pomocou:
    - Deskew (automatic image straightening)
    - Advanced preprocessing (CLAHE, bilateral filter, adaptive threshold)
    - Adaptive PSM strategie podla typu dokumentu
    - Aggressive fallback (Otsu binarization + morphology)
    """
    # NOVE: Deskew pred akymkolvek preprocessing
    # FAZA 7, BOD #7: Graceful degradation on timeout
    try:
        image = deskew_image(image)
    except (TimeoutError, Exception) as e:
        logging.debug(f"    [DESKEW] Timeout/error, pokracujem bez deskew: {e}")

    # FAZA 6, BOD #3: Advanced Preprocessing (NOVE!)
    # Replaces old PIL-based preprocessing with OpenCV pipeline
    # CLAHE + bilateral filter + adaptive binarization
    # +30-40% faster, +5-10% better on poor scans
    img = advanced_preprocessing(image, aggressive=False)

    # FAZA 6, BOD #2: Adaptive PSM Selection (NOVE!)
    # Detekuj typ layoutu pre optimalnu PSM strategiu
    layout = detect_form_layout(image)

    # FAZA 7, BOD #6: Adaptive PSM ordering based on learning stats
    def _get_psm_order(base_modes: List[int]) -> List[int]:
        """Sort PSM modes by historical success rate (highest first)."""
        stats = _learning_stats['psm_mode_success']
        def success_rate(psm):
            s = stats.get(psm, {'attempts': 0, 'success': 0})
            return s['success'] / max(s['attempts'], 1)
        # Len ak mame dostatocne dat (min 20 pokusov)
        if all(stats.get(psm, {}).get('attempts', 0) >= 20 for psm in base_modes):
            return sorted(base_modes, key=success_rate, reverse=True)
        return base_modes

    # Vyber PSM modes podla layoutu
    if layout == 'FORM':
        psm_modes = _get_psm_order([1, 6, 4])
    else:
        psm_modes = _get_psm_order([4, 3, 11])

    # KROK 4.1: Progressive PSM Fallback (VYLEPSENE!)
    # Try PSM modes v poradi
    text = ""
    for psm in psm_modes:
        # FAZA 7, BOD #6: Track PSM attempts
        _learning_stats['psm_mode_success'][psm]['attempts'] += 1

        try:
            # FAZA 7, BOD #4: Use timeout-protected OCR wrapper
            text = _ocr_with_timeout(img, psm, lang='slk')
            if text.strip() and len(text.strip()) >= 20:
                # FAZA 7, BOD #6: Track PSM success
                _learning_stats['psm_mode_success'][psm]['success'] += 1
                if DEBUG_MODE:
                    logging.info(f"    [PSM] Uspech s PSM {psm} ({layout} layout)")
                break  # Success, stop trying
        except (TimeoutError, Exception) as e:
            if DEBUG_MODE:
                logging.warning(f"    [PSM] PSM {psm} zlyhalo: {e}")
            continue

    # Fallback: If all PSM modes failed but we got some text, use it
    if not text.strip():
        if DEBUG_MODE:
            logging.warning(f"    [PSM] Vsetky PSM modes zlyhali pre {layout} layout")

    # Phase 3: Aggressive retry s Otsu binarization + morphological cleanup
    if (not text.strip() or len(text.strip()) < 10) and aggressive:
        # FAZA 6, BOD #3: Aggressive preprocessing (Otsu + morphology)
        img_aggressive = advanced_preprocessing(image, aggressive=True)

        # Sparse text mode (PSM 11) pre tazke pripady
        # FAZA 7, BOD #4: Use timeout-protected OCR wrapper
        try:
            text = _ocr_with_timeout(img_aggressive, psm=11, lang='slk')
        except TimeoutError:
            logging.warning("    [OCR TIMEOUT] Aggressive OCR timeout, returning empty")
            text = ""

    # FAZA 7, BOD #5: EasyOCR fallback (Multi-OCR Ensemble)
    # Activate iba ak vsetky Tesseract attempts zlyhali
    if (not text.strip() or len(text.strip()) < 10) and ENABLE_EASYOCR_FALLBACK:
        if DEBUG_MODE:
            logging.info("[OCR ENSEMBLE] All Tesseract attempts failed, trying EasyOCR fallback...")

        text_easyocr = easyocr_fallback(image, lang=EASYOCR_LANG)

        if text_easyocr and len(text_easyocr) >= 10:
            if DEBUG_MODE:
                logging.info(f"[OCR ENSEMBLE] EasyOCR success: {len(text_easyocr)} chars extracted")
            text = text_easyocr
        else:
            if DEBUG_MODE:
                logging.warning("[OCR ENSEMBLE] EasyOCR also failed, no text extracted")

    return text


def easyocr_fallback(image, lang: str = 'sk') -> str:
    """
    FAZA 7, BOD #5: EasyOCR fallback pre pripady, ked Tesseract zlyha.

    Multi-OCR Ensemble strategia: Tesseract first, EasyOCR fallback
    - Tesseract: Rychlejsi, lepsi pre slovencinu s traindata
    - EasyOCR: Pomalsi, ale robustnejsi na velmi zlej kvalite
    - Fallback approach: Minimalny performance overhead (iba pri failure)

    Args:
        image: PIL Image objekt
        lang: jazyk (default: 'sk' pre Slovak)

    Returns:
        Extracted text string (empty string on failure)

    Performance:
        - Lazy initialization: ~5-10s first call, cached thereafter
        - OCR execution: ~2-5s per page (CPU mode)
        - Activates only on Tesseract failure (~10% of documents)
        - Overall impact: +5-8% time, +5-15% accuracy on poor quality
    """
    if not ENABLE_EASYOCR_FALLBACK:
        return ""

    # Skip if previous initialization failed (avoid repeated download attempts)
    if cfg._easyocr_init_failed:
        return ""

    try:
        # Lazy initialization (EasyOCR je pomale na init, ~5-10s)
        if cfg._easyocr_reader is None:
            import easyocr
            import io as _io, sys as _sys
            logging.info("[EASYOCR] Initializing EasyOCR reader (first use, ~5-10s)...")
            # Redirect stdout/stderr during init to avoid Windows cp1252 encoding
            # errors from EasyOCR's progress bar using Unicode block char U+2588
            _old_stdout, _old_stderr = _sys.stdout, _sys.stderr
            try:
                _sys.stdout = _io.TextIOWrapper(_io.BytesIO(), encoding='utf-8')
                _sys.stderr = _io.TextIOWrapper(_io.BytesIO(), encoding='utf-8')
                cfg._easyocr_reader = easyocr.Reader([lang], gpu=EASYOCR_GPU)
            finally:
                _sys.stdout, _sys.stderr = _old_stdout, _old_stderr
            logging.info("[EASYOCR] Reader initialized and cached for future use")

        # Convert PIL Image to numpy array (EasyOCR requires numpy)
        img_array = np.array(image)

        # EasyOCR extraction with confidence scores
        # detail=1: returns (bbox, text, confidence) tuples
        results = cfg._easyocr_reader.readtext(img_array, detail=1)

        # Filter by confidence threshold and merge text parts
        text_parts = []
        for (bbox, text, confidence) in results:
            if confidence >= EASYOCR_CONFIDENCE_THRESHOLD:
                text_parts.append(text)

        merged_text = ' '.join(text_parts)

        if DEBUG_MODE:
            logging.debug(f"[EASYOCR] Extracted {len(merged_text)} chars from {len(results)} detections "
                         f"(confidence >= {EASYOCR_CONFIDENCE_THRESHOLD:.1%})")

        return merged_text

    except Exception as e:
        logging.error(f"[EASYOCR] Fallback failed: {e}")
        if cfg._easyocr_reader is None:
            cfg._easyocr_init_failed = True
            logging.warning("[EASYOCR] Initialization failed, disabling EasyOCR for this run")
        return ""
