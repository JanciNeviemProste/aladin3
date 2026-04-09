"""
ALADIN3 - Fuzzy matching functions for name matching.

Moved from SWOT.py:
- fuzzy_match_name (optimized with rapidfuzz, OCR error normalization)
- multi_level_fuzzy_match (3-level fallback with adaptive thresholds)
"""

import logging
from typing import Dict, Tuple, Optional
from rapidfuzz import fuzz

from swot.config import (
    FUZZY_THRESHOLD_STRICT,
    FUZZY_THRESHOLD_STANDARD,
    FUZZY_THRESHOLD_RELAXED,
    FUZZY_THRESHOLD_LENIENT,
    _learning_stats,
)
from swot.matching.names import normalize_ocr_errors
from swot.learning import get_adaptive_threshold


def fuzzy_match_name(
    target_name: str,
    student_map: Dict[str, str],
    threshold: float = FUZZY_THRESHOLD_STRICT
) -> Tuple[Optional[str], float]:
    """
    IMPROVEMENT 2: Optimalizovany fuzzy matching s early termination a length filtering.
    FAZA 6, BOD #1: OCR error-aware matching - normalize OCR errors before matching.
    FAZA 7, BOD #1: Replace SequenceMatcher with rapidfuzz (10-50x faster C++ implementation).

    Najde najblizsiie meno v student_map pomocou fuzzy matchingu.
    Optimalizacie:
    - OCR error normalization: 'i'->'i', '0'->'o', '1'->'l' (FAZA 6)
    - rapidfuzz C++ backend: 10-50x faster than difflib.SequenceMatcher (FAZA 7)
    - Length filtering: preskoci mena s >30% rozdielom v dlzke
    - Early termination: ukonci hladanie pri 95%+ matchi
    - Sorted candidates: prioritizuje mena s podobnou dlzkou

    Parametre:
        target_name: hladane meno (normalizovane, lowercase)
        student_map: mapa {meno: skupina}
        threshold: minimalna podobnost (0.0-1.0), default 0.85

    Vracia:
        (skupina, podobnost) alebo (None, 0) ak nenajdene
    """
    # FAZA 6, BOD #1: Normalize OCR errors in target name
    target_clean = normalize_ocr_errors(target_name)
    target_len = len(target_clean)

    best_match = None
    best_ratio = 0.0

    # IMPROVEMENT 2: Pre-filter by length difference (quick rejection)
    candidates = []
    for student_name in student_map.keys():
        name_len = len(student_name)
        # If length diff > 30%, skip (impossible to match above 70% threshold)
        if target_len > 0 and name_len > 0:
            length_diff_ratio = abs(target_len - name_len) / max(target_len, name_len)
            if length_diff_ratio > 0.3:
                continue
        candidates.append(student_name)

    # IMPROVEMENT 2: Sort candidates by length similarity (best matches likely first)
    candidates.sort(key=lambda x: abs(len(x) - target_len))

    for student_name in candidates:
        # FAZA 7, BOD #1: Use rapidfuzz.fuzz.ratio (C++ implementation)
        # Same algorithm as SequenceMatcher.ratio() but 10-50x faster
        # rapidfuzz returns 0-100 scale, convert to 0.0-1.0
        ratio = fuzz.ratio(target_clean, student_name) / 100.0

        if ratio > best_ratio:
            best_ratio = ratio
            best_match = student_name

            # IMPROVEMENT 2: Early termination if excellent match found
            if ratio >= 0.95:
                break

    if best_ratio >= threshold:
        return student_map[best_match], best_ratio

    return None, 0.0


def multi_level_fuzzy_match(
    target_name: str,
    student_map: Dict[str, str]
) -> Tuple[Optional[str], float, str]:
    """
    Multi-level fuzzy matching s 3-urovnovym fallbackom.

    Parametre:
        target_name: hladane meno (normalizovane, lowercase)
        student_map: mapa {meno: skupina}

    Vracia:
        (skupina, podobnost, uroven) alebo (None, 0.0, "") ak nenajdene
        uroven: "STANDARD" | "RELAXED" | "LENIENT"
    """
    # FAZA 7, BOD #6: Adaptive thresholds based on learning stats
    # Level 1: STANDARD (adaptivne z learning systemu)
    threshold_std = get_adaptive_threshold('STANDARD')
    _learning_stats['fuzzy_threshold_success'][FUZZY_THRESHOLD_STANDARD]['attempts'] += 1
    group, similarity = fuzzy_match_name(target_name, student_map, threshold=threshold_std)
    if group:
        _learning_stats['fuzzy_threshold_success'][FUZZY_THRESHOLD_STANDARD]['success'] += 1
        return group, similarity, "STANDARD"

    # Level 2: RELAXED (adaptivne) - zachyti OCR chyby
    threshold_rel = get_adaptive_threshold('RELAXED')
    _learning_stats['fuzzy_threshold_success'][FUZZY_THRESHOLD_RELAXED]['attempts'] += 1
    group, similarity = fuzzy_match_name(target_name, student_map, threshold=threshold_rel)
    if group:
        _learning_stats['fuzzy_threshold_success'][FUZZY_THRESHOLD_RELAXED]['success'] += 1
        return group, similarity, "RELAXED"

    # Level 3: LENIENT (adaptivne) - zachyti vacsie preklepy
    threshold_len = get_adaptive_threshold('LENIENT')
    _learning_stats['fuzzy_threshold_success'][FUZZY_THRESHOLD_LENIENT]['attempts'] += 1
    group, similarity = fuzzy_match_name(target_name, student_map, threshold=threshold_len)
    if group:
        _learning_stats['fuzzy_threshold_success'][FUZZY_THRESHOLD_LENIENT]['success'] += 1
        return group, similarity, "LENIENT"

    return None, 0.0, ""
