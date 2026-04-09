"""
ALADIN3 - Centralized Configuration

All constants, global mutable state, and path detection for the SWOT package.
Migrated from SWOT.py lines 34-207.
"""

import os
import logging
import shutil
import hashlib
import json
import threading
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

# ---------------------------------------------------------------------------
# Path detection: Poppler and Tesseract (cross-platform)
# ---------------------------------------------------------------------------

def find_executable_path(name: str) -> Optional[str]:
    """
    Find executable in PATH and return its directory.
    Used for finding poppler binaries directory.
    """
    exe = shutil.which(name)
    if exe:
        return str(Path(exe).parent)
    return None

def find_executable(name: str) -> Optional[str]:
    """
    Find executable in PATH and return full path.
    Used for finding tesseract executable.
    """
    return shutil.which(name)

# Cross-platform poppler path (for pdf2image)
# Try: 1) Environment variable, 2) PATH, 3) Common Windows locations
POPPLER_PATH = os.environ.get('POPPLER_PATH') or find_executable_path('pdftoppm')
if not POPPLER_PATH:
    # Fallback to common Windows installation paths
    windows_poppler_paths = [
        r"C:\Users\janst\poppler-24.08.0\Library\bin",
        r"C:\Program Files\poppler\Library\bin",
        r"C:\poppler\Library\bin"
    ]
    for path in windows_poppler_paths:
        if os.path.exists(path):
            POPPLER_PATH = path
            logging.info(f"Using fallback Poppler path: {POPPLER_PATH}")
            break
if not POPPLER_PATH:
    logging.warning("Poppler not found in PATH or common locations. pdf2image may fail. Set POPPLER_PATH environment variable.")

# Cross-platform Tesseract path
# Try: 1) Environment variable, 2) PATH, 3) Common Windows locations
TESSERACT_PATH = os.environ.get('TESSERACT_PATH') or find_executable('tesseract')
if not TESSERACT_PATH:
    # Fallback to common Windows installation paths
    windows_tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\janst\AppData\Local\Tesseract-OCR\tesseract.exe",
        r"C:\Tesseract-OCR\tesseract.exe"
    ]
    for path in windows_tesseract_paths:
        if os.path.exists(path):
            TESSERACT_PATH = path
            logging.info(f"Using fallback Tesseract path: {TESSERACT_PATH}")
            break

import pytesseract

if TESSERACT_PATH:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
else:
    logging.warning("Tesseract not found in PATH or common locations. OCR will fail. Set TESSERACT_PATH environment variable.")

# ---------------------------------------------------------------------------
# EasyOCR availability check
# ---------------------------------------------------------------------------

try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False
    logging.warning("[EASYOCR] EasyOCR not installed, fallback disabled")

# ---------------------------------------------------------------------------
# Parallelization Configuration
# ---------------------------------------------------------------------------

PARALLEL_PROCESSING = True      # Zapnúť/vypnúť paralelizáciu
# Thread count optimized for quad-core CPUs; adjust based on available cores
MAX_WORKERS_PER_FILE = 4        # Parallel workers (4 optimal for quad-core CPUs)
MAX_WORKERS_HYBRID = 4          # Parallel workers for hybrid file processing

# Debug mode pre diagnostiku
DEBUG_MODE = True  # Set to False for production

# File Handling
# Maximum attempts to find unique filename before raising error
MAX_FILE_COUNTER = 1000         # Maximum duplicate filename attempts before error

# ---------------------------------------------------------------------------
# OCR Configuration
# ---------------------------------------------------------------------------

# Standard DPI balances speed vs quality for typical document scans
OCR_DPI = 300                      # Standard quality for document scanning (balance speed/quality)
# Aggressive mode uses higher DPI for difficult scans (slower, last resort)
OCR_DPI_AGGRESSIVE = 400           # Higher quality for difficult scans (slower, last resort)
# Contrast enhancement helps OCR distinguish text from background
OCR_CONTRAST_NORMAL = 2.0          # 2x contrast enhancement (boosts text edges)
OCR_CONTRAST_AGGRESSIVE = 3.0      # 3x contrast for very faded/poor quality scans
# Brightness adjustment improves OCR on dark scans
OCR_BRIGHTNESS_FACTOR = 1.2        # +20% brightness for better OCR (empirically optimal)

# ---------------------------------------------------------------------------
# Fuzzy Matching Thresholds (calibrated on 1000+ Slovak names with OCR errors)
# ---------------------------------------------------------------------------

# These thresholds define similarity required for matching OCR results to student names
FUZZY_THRESHOLD_STRICT = 0.85      # 85%+ similarity: minimal OCR errors (e.g., perfect scan)
FUZZY_THRESHOLD_STANDARD = 0.80    # 80%+ similarity: tolerates 1-2 OCR errors (e.g., "í"->"i", "ľ"->"l")
FUZZY_THRESHOLD_RELAXED = 0.75     # 75%+ similarity: tolerates 2-3 OCR errors (moderate quality scans)
FUZZY_THRESHOLD_LENIENT = 0.70     # 70%+ similarity: tolerates 3-4 OCR errors (poor quality, last resort)
FUZZY_THRESHOLD_FALLBACK = 0.55    # 55%+ similarity: extreme fallback for very poor OCR

# ---------------------------------------------------------------------------
# Validation Constraints
# ---------------------------------------------------------------------------

# Filter out garbage OCR results and invalid names
MIN_NAME_PART_LENGTH = 5           # Minimum length for surname/given name (filters "A", "B" garbage)
MIN_WORD_LENGTH = 3                # Minimum word length (filters OCR noise like "I", "II")
MAX_WORD_LENGTH = 12               # Maximum word length (filters OCR garbage strings)

# ---------------------------------------------------------------------------
# Timeout Configuration (comprehensive timeout protection)
# ---------------------------------------------------------------------------

# Prevents indefinite hangs on corrupt PDFs, poor OCR input, or worker deadlocks
TIMEOUT_OCR_PER_PSM = 30           # 30s per PSM attempt (Tesseract timeout)
TIMEOUT_PDF_CONVERSION = 180       # 3 min per page conversion (increased for difficult pages)
TIMEOUT_IMAGE_PROCESSING = 10      # 10s for deskew/preprocessing (CV2 timeout)
TIMEOUT_WORKER_PAIR = 300          # 5 min per document pair (ThreadPoolExecutor worker timeout)
TIMEOUT_ENTIRE_FILE = 1800         # 30 min per file (max) - prevents batch-level hangs
ENABLE_TIMEOUTS = True             # Global timeout flag (disable for debugging)

# ---------------------------------------------------------------------------
# EasyOCR Fallback Configuration (Multi-OCR Ensemble)
# ---------------------------------------------------------------------------

# Fallback to EasyOCR when Tesseract fails (improves accuracy on poor quality scans by 5-15%)
ENABLE_EASYOCR_FALLBACK = True and EASYOCR_AVAILABLE  # Enable if EasyOCR is installed
EASYOCR_LANG = 'sk'                # Slovak language support
EASYOCR_GPU = False                # CPU-only mode (better compatibility, avoid CUDA issues)
EASYOCR_CONFIDENCE_THRESHOLD = 0.5 # Min confidence for EasyOCR results (filter low-quality)
_easyocr_reader = None             # Global EasyOCR reader (lazy initialization)
_easyocr_init_failed = False       # Flag to prevent repeated failed init attempts

# ---------------------------------------------------------------------------
# Output Configuration
# ---------------------------------------------------------------------------

OUTPUT_ROOT_FOLDER = "../Skupiny"  # Root folder pre všetky výstupy

# ---------------------------------------------------------------------------
# Deskew Configuration
# ---------------------------------------------------------------------------

ENABLE_DESKEW = True               # Zapnúť/vypnúť automatické vyrovnanie
# Only rotate if angle exceeds threshold (avoids unnecessary transformations)
DESKEW_MIN_ANGLE = 0.5             # Minimum rotation angle (degrees) to trigger deskew

# ---------------------------------------------------------------------------
# Thread synchronization & caches
# ---------------------------------------------------------------------------

# OPRAVA 6: Thread synchronization for safe stats merging (race condition prevention)
_stats_lock = threading.Lock()  # Global lock for thread-safe statistics updates

# IMPROVEMENT 1: OCR result caching (performance optimization)
_ocr_cache: Dict[str, str] = {}  # Global OCR cache {hash: text_result}
_ocr_cache_hits = 0
_ocr_cache_misses = 0

# FÁZA 7, BOD #3: Quality assessment caching (performance optimization)
# Prevents redundant quality assessments during retry logic
_quality_cache: Dict[str, Tuple[str, int]] = {}  # {page_hash: (quality, dpi)}
_quality_cache_hits = 0
_quality_cache_misses = 0

# ---------------------------------------------------------------------------
# Learning System (Adaptive thresholds)
# ---------------------------------------------------------------------------

# FÁZA 7, BOD #6: Tracks success patterns for adaptive optimization
_learning_stats = {
    'fuzzy_threshold_success': {
        0.85: {'attempts': 0, 'success': 0},
        0.80: {'attempts': 0, 'success': 0},
        0.75: {'attempts': 0, 'success': 0},
        0.70: {'attempts': 0, 'success': 0},
        0.55: {'attempts': 0, 'success': 0},
    },
    'psm_mode_success': {
        1: {'attempts': 0, 'success': 0},
        3: {'attempts': 0, 'success': 0},
        4: {'attempts': 0, 'success': 0},
        6: {'attempts': 0, 'success': 0},
        11: {'attempts': 0, 'success': 0},
    },
    'quality_to_dpi': {
        'HIGH': [],
        'MEDIUM': [],
        'LOW': [],
        'VERY_LOW': [],
    },
    'ocr_success_by_quality': {
        'HIGH': {'attempts': 0, 'success': 0},
        'MEDIUM': {'attempts': 0, 'success': 0},
        'LOW': {'attempts': 0, 'success': 0},
        'VERY_LOW': {'attempts': 0, 'success': 0},
    },
}
LEARNING_STATS_FILE = "learning_stats.json"
