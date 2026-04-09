"""
SWOT.py Configuration

Centralized configuration for PDF document processing system.
FÁZA 5, BOD #6: Configuration externalization for better maintainability.

All configurable constants are defined here instead of being scattered
throughout SWOT.py.
"""

from pathlib import Path
import os


class Config:
    """Centralized configuration for SWOT.py."""

    # ===== OCR Settings =====
    # Standard DPI balances speed vs quality for typical document scans
    OCR_DPI_STANDARD = 300
    # Aggressive mode uses higher DPI for difficult scans (slower, last resort)
    OCR_DPI_AGGRESSIVE = 400
    # OCR language (Slovak)
    OCR_LANG = 'slk'
    # Contrast enhancement helps OCR distinguish text from background
    OCR_CONTRAST_NORMAL = 2.0          # 2x contrast enhancement (boosts text edges)
    OCR_CONTRAST_AGGRESSIVE = 3.0      # 3x contrast for very faded/poor quality scans
    # Brightness adjustment improves OCR on dark scans
    OCR_BRIGHTNESS_FACTOR = 1.2        # +20% brightness for better OCR (empirically optimal)

    # ===== Fuzzy Matching Thresholds =====
    # Calibrated on 1000+ Slovak names with OCR errors
    # These thresholds define similarity required for matching OCR results to student names
    FUZZY_THRESHOLD_STRICT = 0.85      # 85%+ similarity: minimal OCR errors (e.g., perfect scan)
    FUZZY_THRESHOLD_STANDARD = 0.80    # 80%+ similarity: tolerates 1-2 OCR errors (e.g., "í"→"i", "ľ"→"l")
    FUZZY_THRESHOLD_RELAXED = 0.75     # 75%+ similarity: tolerates 2-3 OCR errors (moderate quality scans)
    FUZZY_THRESHOLD_LENIENT = 0.70     # 70%+ similarity: tolerates 3-4 OCR errors (poor quality, last resort)
    FUZZY_THRESHOLD_FALLBACK = 0.55    # 55%+ similarity: extreme fallback for very poor OCR

    # ===== Validation Constraints =====
    # Filter out garbage OCR results and invalid names
    MIN_NAME_PART_LENGTH = 5           # Minimum length for surname/given name (filters "A", "B" garbage)
    MIN_WORD_LENGTH = 3                # Minimum word length (filters OCR noise like "I", "II")
    MAX_WORD_LENGTH = 12               # Maximum word length (filters OCR garbage strings)

    # ===== Parallel Processing =====
    PARALLEL_PROCESSING = True         # Enable/disable parallelization
    # Thread count optimized for quad-core CPUs; adjust based on available cores
    MAX_WORKERS_PER_FILE = 4           # Parallel workers (4 optimal for quad-core CPUs)
    MAX_WORKERS_HYBRID = 4             # Parallel workers for hybrid file processing

    # ===== File Handling =====
    # Maximum attempts to find unique filename before raising error
    MAX_FILE_COUNTER = 1000            # Maximum duplicate filename attempts before error

    # ===== Debug Mode =====
    DEBUG_MODE = True                  # Set to False for production

    # ===== Deskew Configuration =====
    ENABLE_DESKEW = True               # Enable/disable automatic image straightening
    # Only rotate if angle exceeds threshold (avoids unnecessary transformations)
    DESKEW_MIN_ANGLE = 0.5             # Minimum rotation angle (degrees) to trigger deskew

    # ===== Paths =====
    # Base directory (ALADIN3/)
    BASE_DIR = Path(__file__).parent.parent
    # Output root folder for all processed documents
    OUTPUT_ROOT_FOLDER = BASE_DIR / "Skupiny"
    # Log file path
    LOG_FILE = OUTPUT_ROOT_FOLDER / "pdf_processing.log"

    # ===== External Dependencies =====
    # Environment variables for external tools
    POPPLER_PATH = os.environ.get('POPPLER_PATH')
    TESSERACT_PATH = os.environ.get('TESSERACT_PATH')


# Singleton instance for easy imports
config = Config()


# Convenience exports for backward compatibility
OCR_DPI = config.OCR_DPI_STANDARD
OCR_DPI_AGGRESSIVE = config.OCR_DPI_AGGRESSIVE
OCR_LANG = config.OCR_LANG
OCR_CONTRAST_NORMAL = config.OCR_CONTRAST_NORMAL
OCR_CONTRAST_AGGRESSIVE = config.OCR_CONTRAST_AGGRESSIVE
OCR_BRIGHTNESS_FACTOR = config.OCR_BRIGHTNESS_FACTOR

FUZZY_THRESHOLD_STRICT = config.FUZZY_THRESHOLD_STRICT
FUZZY_THRESHOLD_STANDARD = config.FUZZY_THRESHOLD_STANDARD
FUZZY_THRESHOLD_RELAXED = config.FUZZY_THRESHOLD_RELAXED
FUZZY_THRESHOLD_LENIENT = config.FUZZY_THRESHOLD_LENIENT
FUZZY_THRESHOLD_FALLBACK = config.FUZZY_THRESHOLD_FALLBACK

MIN_NAME_PART_LENGTH = config.MIN_NAME_PART_LENGTH
MIN_WORD_LENGTH = config.MIN_WORD_LENGTH
MAX_WORD_LENGTH = config.MAX_WORD_LENGTH

PARALLEL_PROCESSING = config.PARALLEL_PROCESSING
MAX_WORKERS_PER_FILE = config.MAX_WORKERS_PER_FILE
MAX_WORKERS_HYBRID = config.MAX_WORKERS_HYBRID

MAX_FILE_COUNTER = config.MAX_FILE_COUNTER
DEBUG_MODE = config.DEBUG_MODE

ENABLE_DESKEW = config.ENABLE_DESKEW
DESKEW_MIN_ANGLE = config.DESKEW_MIN_ANGLE

OUTPUT_ROOT_FOLDER = str(config.OUTPUT_ROOT_FOLDER)
POPPLER_PATH = config.POPPLER_PATH
TESSERACT_PATH = config.TESSERACT_PATH
