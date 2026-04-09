"""
ALADIN3 - PDF Reading & Conversion Utilities

Provides timeout-protected PDF-to-image conversion and a context manager
for safe PIL image handling (memory leak prevention).

Moved from SWOT.py:
- _convert_pdf_with_timeout  (line ~524)
- managed_pdf_images         (line ~555)
"""

import os
import logging
from contextlib import contextmanager
from typing import Optional

from pdf2image import convert_from_path

from swot.config import TIMEOUT_PDF_CONVERSION
from swot.retry import timeout_retry


# FÁZA 7, BOD #4: PDF Conversion Timeout Wrapper (prevent indefinite hangs)
@timeout_retry(max_attempts=3, timeout_seconds=TIMEOUT_PDF_CONVERSION, backoff_factor=2.0)
def _convert_pdf_with_timeout(filepath: str, dpi: int, poppler_path: Optional[str],
                               first_page: Optional[int], last_page: Optional[int]):
    """
    PDF conversion with timeout protection.

    FÁZA 7, BOD #4: Wraps convert_from_path() with timeout.
    Prevents indefinite hangs on corrupt PDFs or poppler crashes.

    Args:
        filepath: Path to PDF file
        dpi: DPI for conversion
        poppler_path: Path to poppler binaries
        first_page: First page (1-indexed)
        last_page: Last page (1-indexed)

    Returns:
        List of PIL Image objects

    Raises:
        TimeoutError: If conversion exceeds TIMEOUT_PDF_CONVERSION seconds
    """
    return convert_from_path(
        filepath,
        dpi=dpi,
        poppler_path=poppler_path,
        first_page=first_page,
        last_page=last_page
    )


# OPRAVA 5: Context manager for safe PIL image handling (memory leak prevention)
@contextmanager
def managed_pdf_images(
    filepath: str,
    dpi: int,
    poppler_path: Optional[str] = None,
    first_page: Optional[int] = None,
    last_page: Optional[int] = None
):
    """
    Context manager for safe PIL image handling to prevent memory leaks.

    Automatically closes and deletes PIL Image objects after use, freeing memory.

    Args:
        filepath: Path to PDF file
        dpi: DPI for PDF to image conversion
        poppler_path: Path to poppler binaries (optional)
        first_page: First page to convert (optional, 1-indexed)
        last_page: Last page to convert (optional, 1-indexed)

    Yields:
        List of PIL Image objects

    Example:
        with managed_pdf_images("doc.pdf", 300) as images:
            for img in images:
                text = pytesseract.image_to_string(img)
    """
    images = None
    try:
        # FÁZA 7, BOD #4: Use timeout-protected PDF conversion
        try:
            images = _convert_pdf_with_timeout(
                filepath, dpi, poppler_path, first_page, last_page
            )
        except TimeoutError as e:
            logging.error(f"[PDF TIMEOUT] Conversion timeout at {dpi} DPI: {e}")
            # Fallback: try lower DPI if current DPI is high
            if dpi > 150:
                fallback_dpi = dpi // 2
                logging.info(f"[FALLBACK] Retrying at lower DPI: {fallback_dpi}")
                images = _convert_pdf_with_timeout(
                    filepath, fallback_dpi, poppler_path, first_page, last_page
                )
            else:
                raise  # Re-raise if already at low DPI
        yield images
    finally:
        # Explicitly free memory
        if images:
            for img in images:
                try:
                    img.close()
                except Exception:
                    pass  # Ignore non-critical errors during cleanup (FIX A)
            del images
