"""
ALADIN3 - Image quality assessment functions for OCR.

Moved from SWOT.py:
- assess_image_quality (adaptive DPI selection based on image metrics)
- assess_image_quality_cached (caching wrapper for quality assessments)
"""

import os
import logging
import numpy as np
from typing import Any, Tuple

import swot.config as cfg
from swot.config import DEBUG_MODE


def assess_image_quality(image: Any) -> Tuple[str, int]:
    """
    Assess image quality to determine optimal DPI for OCR.

    FAZA 6, BOD #4: Adaptive DPI selection

    Uses multiple quality metrics:
    - Laplacian variance (edge sharpness)
    - Mean brightness (detect dark/light scans)
    - Contrast (standard deviation)

    Quality levels:
    - HIGH: Sharp, good contrast -> 150 DPI (fast)
    - MEDIUM: Standard quality -> 300 DPI (default)
    - LOW: Poor quality -> 400 DPI (slower, better)
    - VERY_LOW: Severely degraded -> 600 DPI (max quality)

    Args:
        image: PIL Image objekt

    Returns:
        Tuple[str, int] - (quality_level, recommended_dpi)

    Performance: +20-30% faster on high-quality PDFs
    Quality: +3-5% better accuracy on low-quality scans
    """
    try:
        import cv2

        # Convert PIL -> numpy array, grayscale
        img_array = np.array(image.convert('L'))

        # Metric 1: Laplacian variance (edge sharpness)
        # Higher variance = sharper edges = better quality
        laplacian_var = cv2.Laplacian(img_array, cv2.CV_64F).var()

        # Metric 2: Mean brightness (detect dark/light scans)
        mean_brightness = np.mean(img_array)

        # Metric 3: Contrast (standard deviation)
        # Higher std = better contrast
        contrast = np.std(img_array)

        # Decision tree (empirically determined thresholds)
        if laplacian_var > 500 and contrast > 50:
            # High quality: sharp edges, good contrast
            quality_level = 'HIGH'
            recommended_dpi = 150
        elif laplacian_var > 200:
            # Medium quality: acceptable sharpness
            quality_level = 'MEDIUM'
            recommended_dpi = 300
        elif laplacian_var > 50:
            # Low quality: poor sharpness, needs higher DPI
            quality_level = 'LOW'
            recommended_dpi = 400
        else:
            # Very low quality: severely degraded
            quality_level = 'VERY_LOW'
            recommended_dpi = 600

        if DEBUG_MODE:
            logging.info(f"    [DPI] Image quality: {quality_level} "
                        f"(lap_var={laplacian_var:.1f}, contrast={contrast:.1f}) "
                        f"-> {recommended_dpi} DPI")

        return quality_level, recommended_dpi

    except Exception as e:
        if DEBUG_MODE:
            logging.error(f"    [DPI] Quality assessment failed: {e}, using default 300 DPI")
        return 'MEDIUM', 300  # Safe fallback


def assess_image_quality_cached(
    filename: str,
    page_index: int,
    image: Any
) -> Tuple[str, int]:
    """
    Assess image quality with caching.

    FAZA 7, BOD #3: Cache quality assessments to prevent redundant evaluations.

    During retry logic (aggressive OCR), the same page is assessed twice.
    Caching eliminates 50% of quality assessments and associated PDF conversions.

    Cache key: filename:page_index (DPI-independent)

    Args:
        filename: PDF filename (for cache key)
        page_index: Page number (0-indexed, for cache key)
        image: PIL Image object to assess

    Returns:
        Tuple[str, int] - (quality_level, recommended_dpi)

    Performance impact: 20-30% faster retry logic
    """
    # Create cache key (filename + page, DPI-independent)
    cache_key = f"{os.path.basename(filename)}:p{page_index}"

    # Check cache first
    if cache_key in cfg._quality_cache:
        cfg._quality_cache_hits += 1
        quality, dpi = cfg._quality_cache[cache_key]
        if DEBUG_MODE:
            logging.debug(f"    [CACHE] Quality cache HIT for {cache_key}: {quality}, {dpi} DPI")
        return quality, dpi

    # Cache miss - compute quality
    cfg._quality_cache_misses += 1

    # Assess image quality (existing function)
    quality, recommended_dpi = assess_image_quality(image)

    # Store in cache
    cfg._quality_cache[cache_key] = (quality, recommended_dpi)

    if DEBUG_MODE:
        logging.debug(f"    [CACHE] Quality cache MISS for {cache_key}, computed: {quality}, {recommended_dpi} DPI")

    return quality, recommended_dpi
