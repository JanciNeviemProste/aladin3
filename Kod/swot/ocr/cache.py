"""
ALADIN3 - OCR result caching functions.

Moved from SWOT.py:
- get_page_hash (create hash for cache key)
- cached_enhanced_ocr (OCR with result caching)
"""

import hashlib
import logging
from typing import Any

import swot.config as cfg
from swot.ocr.engine import enhanced_ocr


def get_page_hash(filename: str, page: int, dpi: int) -> str:
    """
    Vytvori hash pre cache key.

    Kombinuje filename, page number a DPI do jedinecneho hash.
    Rovnake strany s rovnakym DPI budu mat rovnaky hash.
    """
    return hashlib.md5(f"{filename}:{page}:{dpi}".encode()).hexdigest()


def cached_enhanced_ocr(image, page_hash: str, aggressive: bool = False) -> str:
    """
    Enhanced OCR s cachingom vysledkov.

    Parametre:
        image: PIL Image objekt
        page_hash: Hash identifikator strany (z get_page_hash)
        aggressive: Pouzit aggressive OCR mode

    Returns:
        str: OCR text (z cache alebo fresh OCR)
    """
    cache_key = f"{page_hash}:{aggressive}"

    if cache_key in cfg._ocr_cache:
        cfg._ocr_cache_hits += 1
        logging.debug(f"[CACHE HIT] {cache_key[:8]}... (total hits: {cfg._ocr_cache_hits})")
        return cfg._ocr_cache[cache_key]

    # Cache miss - perform OCR
    cfg._ocr_cache_misses += 1
    logging.debug(f"[CACHE MISS] {cache_key[:8]}... (total misses: {cfg._ocr_cache_misses})")

    result = enhanced_ocr(image, aggressive)
    cfg._ocr_cache[cache_key] = result

    return result
