"""
ALADIN3 - Security & Error Logging Utilities

Provides path validation and structured error logging.
Migrated from SWOT.py lines 612-705.
"""

import os
import logging
from pathlib import Path
from typing import Dict, Optional, Any


def validate_output_path(base_folder: str, subpath: str) -> Path:
    """
    FIX B: Validuje že výstupná cesta je vnútri base_folder.
    Zabráni path traversal útokom.

    Parametre:
        base_folder: Základný priečinok (napr. OUTPUT_ROOT_FOLDER)
        subpath: Podpriečinok alebo súbor (napr. "Skupina 27", "GDPR")

    Returns:
        Path: Validovaná absolútna cesta

    Raises:
        ValueError: Ak subpath obsahuje path traversal (.., atď.)

    Example:
        >>> validate_output_path("C:\\\\Output", "Skupina 27")
        Path("C:\\\\Output\\\\Skupina 27")
        >>> validate_output_path("C:\\\\Output", "../../../Windows")
        ValueError: Security: Path traversal detected
    """
    base = Path(base_folder).resolve()
    full_path = (base / subpath).resolve()

    # Overenie že je vnútri base_folder
    try:
        full_path.relative_to(base)
        return full_path
    except ValueError:
        raise ValueError(
            f"Security: Path traversal detected. '{subpath}' escapes base folder '{base_folder}'."
        )


def log_processing_error(
    error_type: str,
    filename: str,
    page_range: str,
    doc_type: Optional[str] = None,
    group: Optional[str] = None,
    reason: str = "",
    exception: Optional[Exception] = None
) -> Dict[str, Any]:
    """
    Structured error logging with full context.

    FÁZA 5, BOD #5: Improved error messages & diagnostics

    Args:
        error_type: Error category (e.g., 'VALIDATION_FAILED', 'OCR_FAILED', 'PDF_WRITE_FAILED')
        filename: Source PDF filename
        page_range: Page range (e.g., "5-6", "12")
        doc_type: Document type (GDPR/PP/NEZNAMY) or None
        group: Student group or None
        reason: Human-readable error reason
        exception: Python exception object or None

    Returns:
        Dict with structured error context for ProcessingResult.errors

    Example:
        error_ctx = log_processing_error(
            'VALIDATION_FAILED',
            'Skupina_27.pdf',
            '5-6',
            doc_type='GDPR',
            group='27',
            reason='Page type mismatch'
        )
    """
    error_context = {
        'type': error_type,
        'file': filename,
        'pages': page_range,
        'doc_type': doc_type or 'unknown',
        'group': group or 'unknown',
        'reason': reason
    }

    # Build structured log message
    msg = f"[{error_type}] {filename} (pages {page_range})"
    if doc_type:
        msg += f" [doc_type={doc_type}]"
    if group:
        msg += f" [group={group}]"
    msg += f": {reason}"

    # Log with appropriate level
    if exception:
        logging.error(msg, exc_info=True)
        error_context['exception'] = str(exception)
    else:
        logging.error(msg)

    return error_context
