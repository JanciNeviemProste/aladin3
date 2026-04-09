"""
ALADIN3 - Environment Initialization

Functions for validating external dependencies, initializing the processing
environment (logging, folders, student map), and managing output structure.

Moved from SWOT.py:
- validate_executable                    (line ~303)
- initialize_and_validate_dependencies   (line ~380)
- initialize_environment                 (line ~3203)
- clean_old_folders                      (line ~2900)
- create_output_structure                (line ~2929)
"""

import os
import subprocess
import logging
import shutil
from typing import Tuple, Optional

from swot.config import TESSERACT_PATH, POPPLER_PATH, OUTPUT_ROOT_FOLDER, LEARNING_STATS_FILE
from swot.learning import load_learning_stats


def validate_executable(name: str, path: Optional[str], required: bool = True) -> Tuple[bool, str]:
    """
    Verify executable actually works (not just that path exists).

    FÁZA 7, BOD #2: Dependency validation - fail fast with clear errors.

    Args:
        name: Executable name (e.g., 'tesseract')
        path: Full path or None (will use name in PATH)
        required: If True, raise RuntimeError on failure

    Returns:
        (success, version_info)

    Raises:
        RuntimeError: If required dependency fails validation
    """
    try:
        executable = path if path else name

        # Try --version first (works for tesseract), then -h (works for pdftoppm)
        for version_flag in ['--version', '-h']:
            result = subprocess.run(
                [executable, version_flag],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )

            # Check both stdout and stderr for version info
            # For pdftoppm, -h writes to stderr; for tesseract, --version writes to stdout
            output_stdout = result.stdout.strip()
            output_stderr = result.stderr.strip()

            # Only accept if returncode is 0 (success) OR if we have valid version output
            if result.returncode == 0:
                # Success - extract version from whichever stream has content
                version_line = output_stdout.split('\n')[0] if output_stdout else output_stderr.split('\n')[0]
                if version_line:  # Only log if we got meaningful output
                    logging.info(f"[DEPS] {name} validated: {version_line}")
                    return True, version_line
            elif 'version' in output_stdout.lower() or 'version' in output_stderr.lower():
                # Non-zero exit but has version info (some tools do this)
                version_line = output_stdout.split('\n')[0] if output_stdout else output_stderr.split('\n')[0]
                if version_line:
                    logging.info(f"[DEPS] {name} validated: {version_line}")
                    return True, version_line

        # If neither flag worked, report failure
        msg = f"{name} failed version check: no valid response to --version or -h"
        if required:
            raise RuntimeError(msg)
        logging.error(f"[DEPS] {msg}")
        return False, ""

    except FileNotFoundError:
        msg = f"{name} not found at: {path or 'PATH'}"
        if required:
            raise RuntimeError(msg)
        logging.error(f"[DEPS] {msg}")
        return False, ""

    except subprocess.TimeoutExpired:
        msg = f"{name} validation timeout (>5s)"
        if required:
            raise RuntimeError(msg)
        logging.error(f"[DEPS] {msg}")
        return False, ""

    except Exception as e:
        msg = f"{name} validation failed: {e}"
        if required:
            raise RuntimeError(msg)
        logging.error(f"[DEPS] {msg}")
        return False, ""


def initialize_and_validate_dependencies():
    """
    Validate all external dependencies before processing.

    FÁZA 7, BOD #2: Dependency validation.

    Validates:
    - Tesseract (REQUIRED for OCR)
    - Poppler pdftoppm (REQUIRED for PDF->Image conversion)
    - Python packages (PIL, cv2, pytesseract, PyPDF2, rapidfuzz)

    Raises:
        RuntimeError: If any required dependency is missing or broken
    """
    logging.info("\n" + "="*70)
    logging.info("DEPENDENCY VALIDATION")
    logging.info("="*70)

    # Validate Tesseract (REQUIRED)
    validate_executable('tesseract', TESSERACT_PATH, required=True)

    # Validate Poppler (REQUIRED for OCR fallback)
    if POPPLER_PATH:
        # pdftoppm is in the POPPLER_PATH directory
        pdftoppm_path = os.path.join(POPPLER_PATH, 'pdftoppm.exe' if os.name == 'nt' else 'pdftoppm')
        validate_executable('pdftoppm', pdftoppm_path, required=True)
    else:
        validate_executable('pdftoppm', None, required=True)

    # Validate Python packages
    required_packages = {
        'PIL': 'Pillow',
        'cv2': 'opencv-python',
        'pytesseract': 'pytesseract',
        'PyPDF2': 'PyPDF2',
        'rapidfuzz': 'rapidfuzz'
    }

    for import_name, package_name in required_packages.items():
        try:
            __import__(import_name)
            logging.info(f"[DEPS] {package_name} available")
        except ImportError:
            raise RuntimeError(f"Required package missing: {package_name}. Install with: pip install {package_name}")

    logging.info("[OK] All dependencies validated\n")


def clean_old_folders() -> None:
    """
    Vymaže starý output root folder "roztriedené/" pred začiatkom spracovania.
    """
    output_root = OUTPUT_ROOT_FOLDER

    if os.path.exists(output_root) and os.path.isdir(output_root):
        logging.info(f"\nČistim stary output folder: {output_root}/")
        try:
            shutil.rmtree(output_root)
            logging.info(f"  - Vymazany: {output_root}/")
        except Exception as e:
            logging.error(f"  - Chyba pri mazani {output_root}/: {e}")
    else:
        logging.info("\nŽiadny stary output folder na vymazanie.")

    # Taktiež vyčistíme staré "Skupina X" folders (pre backward compatibility)
    folders_to_remove = [f for f in os.listdir('.') if f.startswith('Skupina') and os.path.isdir(f)]
    if folders_to_remove:
        logging.info(f"\nČistim stare legacy priecinky ({len(folders_to_remove)}):")
        for folder in folders_to_remove:
            try:
                shutil.rmtree(folder)
                logging.info(f"  - Vymazany: {folder}")
            except Exception as e:
                logging.error(f"  - Chyba pri mazani {folder}: {e}")


def create_output_structure() -> str:
    """
    Vytvorí root output folder "roztriedené/" a vráti jeho cestu.

    Vracia:
        str: absolútnu cestu k output folderu
    """
    output_root = OUTPUT_ROOT_FOLDER

    if not os.path.exists(output_root):
        os.makedirs(output_root, exist_ok=True)
        logging.info(f"\n[OK] Vytvorený output folder: {output_root}/")
    else:
        logging.info(f"\n[INFO] Output folder už existuje: {output_root}/")

    return output_root


def initialize_environment() -> Tuple[dict, dict]:
    """
    Initialize environment: logging, clean folders, split attendance, build student map.

    Returns:
        Tuple[Dict[str, str], Dict]: (student_map, stats)
    """
    from swot.matching.names import normalize_ocr_errors
    from swot.students.attendance import split_attendance_sheet
    from swot.students.student_map import build_student_map, build_student_map_from_csv
    from swot.pdf.discovery import find_combined_attendance_sheets

    # Nastavenie logging systému
    # Logging do ../Skupiny/
    log_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'Skupiny'))
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, 'pdf_processing.log')

    # Vytvoriť logger s dual output (file + stdout)
    logger = logging.getLogger('SWOT')
    logger.setLevel(logging.INFO)

    # File handler s error handling
    try:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(file_handler)
    except (PermissionError, OSError) as e:
        print(f"Warning: Cannot create log file {log_file}: {e}")

    # Console handler (WARNING+ messages)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))
    logger.addHandler(console_handler)

    # Disable root logger propagation
    logger.propagate = False

    # Configure root logger to use the same handlers
    logging.root.setLevel(logging.INFO)
    logging.root.handlers = logger.handlers
    logging.info("="*70)
    logging.info("SPRACOVANIE PDF DOKUMENTOV - ŠTART")
    logging.info("="*70)

    logging.info("="*70)
    logging.info("SPRACOVANIE PDF DOKUMENTOV")
    logging.info("="*70)

    # FÁZA 7, BOD #2: Validate dependencies before processing
    initialize_and_validate_dependencies()

    # Vyčistenie starých priečinkov
    clean_old_folders()

    # Vytvorenie output štruktúry
    create_output_structure()

    # Nájdeme a rozdelíme kombinované prezenčné listiny
    combined_sheets = find_combined_attendance_sheets()

    if combined_sheets:
        logging.info(f"\nNajdenych {len(combined_sheets)} kombinovany(ch) prezenčny(ch) listin:")
        for filename, group in combined_sheets:
            logging.info(f"  - {filename} (Skupina {group})")

        logging.info("\n" + "="*70)
        logging.info("ROZDELOVANIE PREZENČNYCH LISTIN")
        logging.info("="*70)

        success_count = 0
        for filename, group in combined_sheets:
            if split_attendance_sheet(filename, group):
                success_count += 1

        logging.info(f"\n[OK] Uspešne rozdelených: {success_count}/{len(combined_sheets)}")
    else:
        logging.info("\nŽiadne kombinované prezenčné listiny na rozdelenie.")

    # Inicializácia štatistiky
    stats = {
        'success': 0,
        'failed': 0,
        'errors': [],
        'files': [],
        'gdpr_success': 0,
        'gdpr_failed': 0,
        'pp_success': 0,
        'pp_failed': 0,
        'by_group': {}
    }

    # Načítanie študentskej mapy
    logging.info("\n" + "="*70)
    logging.info("NAČÍTANIE PREZENČNÝCH LISTIN")
    logging.info("="*70)

    # Preferuj CSV ak existuje, inak použi prezenčné listiny
    if os.path.exists("student_groups.csv"):
        logging.info("\n[INFO] Používam student_groups.csv")
        student_map = build_student_map_from_csv()
    else:
        logging.info("\n[INFO] CSV nenájdený, načítavam prezenčné listiny")
        student_map = build_student_map()

    if not student_map:
        logging.warning("\n[!] VAROVANIE: Neboli načítané žiadne prezenčné listiny!")
        logging.warning("    Dokumenty budú priradené do východiskových skupín.")
    else:
        logging.info(f"\n[OK] Načítaných {len(student_map)} študentov")

    # FÁZA 6, BOD #1: Normalize student_map keys for OCR error-aware matching
    if student_map:
        logging.info("\n[INFO] Normalizing student names for OCR error tolerance...")
        normalized_student_map = {}
        for name, group in student_map.items():
            normalized_name = normalize_ocr_errors(name)
            normalized_student_map[normalized_name] = group
        student_map = normalized_student_map
        logging.info(f"[OK] Student map normalized (diacritics removed, OCR errors handled)")

    return student_map, stats
