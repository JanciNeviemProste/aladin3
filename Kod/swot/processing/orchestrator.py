"""
ALADIN3 - File Processing Orchestrator

Top-level functions for processing input files (GDPR, PP, hybrid,
group combined) with parallelization, timeout protection, and
safe error handling.

Moved from SWOT.py:
- process_input_file   (line ~2709)
- process_hybrid_file  (line ~2896)
- process_all_files    (line ~3390)
"""

import os
import re
import time
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple, Optional

from PyPDF2 import PdfReader

from swot.config import (
    PARALLEL_PROCESSING, MAX_WORKERS_PER_FILE, MAX_WORKERS_HYBRID,
    TIMEOUT_ENTIRE_FILE, TIMEOUT_WORKER_PAIR, ENABLE_TIMEOUTS,
    OUTPUT_ROOT_FOLDER,
)
from swot.pdf.discovery import find_pdf_files, find_hybrid_files, find_group_combined_files
from swot.pdf.page_analysis import detect_page_order
from swot.processing.pipeline import process_document_pair, process_hybrid_pair, _extract_and_process_page
from swot.processing.stats import ProcessingResult, merge_result_into_stats, init_group_stats
from swot.reporting.reports import analyze_missing_documents


def process_input_file(doc_type: str, group: str, student_map: Dict[str, str], stats: Dict,
                       missing_students: List[Dict], max_workers: int = 4) -> None:
    """
    Spracuje vstupný PDF súbor pre daný typ dokumentu (GDPR alebo PP) a skupinu.
    Očakáva názov: "<doc_type> - <group>.pdf"
    Automaticky extrahuje meno z PDF a určí správnu skupinu pomocou student_map.
    Každý dokument má 2 strany. Výstupné PDF súbory sa uložia do "Skupina X/GDPR/" alebo "Skupina X/PP/".
    max_workers: počet súbežných threads (default 4)
    """
    # Input validation (OPRAVA 3)
    VALID_DOC_TYPES = {'GDPR', 'PP'}

    if doc_type not in VALID_DOC_TYPES:
        raise ValueError(f"Invalid doc_type: '{doc_type}'. Must be one of {VALID_DOC_TYPES}")

    if not group or not str(group).strip():
        raise ValueError("Group cannot be empty")

    # Sanitize group parameter (remove special chars to prevent path traversal)
    group_clean = re.sub(r'[^\w\s-]', '', str(group))

    input_filename = f"{doc_type} - {group_clean}.pdf"
    if not os.path.exists(input_filename):
        logging.info(f"Subor {input_filename} nenajdeny, preskakujem.")
        return

    logging.info(f"\nSpracovavam subor: {input_filename}")
    reader = PdfReader(input_filename)
    total_pages = len(reader.pages)

    # Predpokladáme, že každý dokument má 2 strany
    pairs = total_pages // 2
    logging.info(f"  Najdenych {pairs} dokument(ov) ({total_pages} stran)")

    # KRITICKÁ OPRAVA: Detekcia page ordering
    page_offset = detect_page_order(reader, input_filename)
    if page_offset == 1:
        logging.warning(f"  [!] Detekované HEADER-FIRST usporiadanie, použijem offset 1")

    # NOVÉ: Paralelné spracovanie
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all pairs
        futures = {}
        for i in range(pairs):
            page_index = i * 2 + page_offset  # OPRAVA: Adaptívny offset!
            future = executor.submit(
                process_document_pair,
                reader, page_index, i+1, pairs,
                doc_type, group, student_map, input_filename
            )
            futures[future] = i

        # Collect results as they complete
        # FÁZA 7, BOD #4: Add timeout to prevent worker deadlocks
        for future in as_completed(futures, timeout=TIMEOUT_WORKER_PAIR):
            try:
                result, full_name, assigned_group, pair_num, total_pairs = future.result(timeout=60)
            except TimeoutError:
                logging.error(f"[WORKER TIMEOUT] Document pair processing timeout")
                # Create failure result
                from collections import namedtuple
                _ProcessingResult = namedtuple('ProcessingResult', ['failed', 'errors', 'processed', 'success'])
                result = _ProcessingResult(failed=1, errors=[f"{input_filename}: Worker timeout"], processed=0, success=0)
                full_name = "TIMEOUT"
                assigned_group = "ERROR"
                pair_num = 0
                total_pairs = 0

            # Print progress (from main thread - thread-safe)
            if full_name:
                logging.info(f"  [{pair_num}/{total_pairs}] {full_name} -> Skupina {assigned_group}")
                if result.missing_students:
                    logging.warning(f"    [!] Študent nebol nájdený v prezenčkách, použitý fallback")

            # Merge results (sequential merge - thread-safe)
            merge_result_into_stats(result, stats, missing_students)


def process_hybrid_file(filename: str, student_map: Dict[str, str], stats: Dict,
                       missing_students: List[Dict], fallback_group: Optional[str] = None, max_workers: int = 4) -> None:
    """
    Spracuje hybridný PDF súbor, ktorý obsahuje POMIEŠANÉ GDPR a PP dokumenty.
    Automaticky detekuje typ každého dokumentu a priradí do správnej skupiny.
    max_workers: počet súbežných threads (default 4)
    """
    if not os.path.exists(filename):
        logging.info(f"Subor {filename} nenajdeny, preskakujem.")
        return

    logging.info(f"\nSpracovavam hybridny subor: {filename}")
    reader = PdfReader(filename)
    total_pages = len(reader.pages)

    # Predpokladáme, že každý dokument má 2 strany
    pairs = total_pages // 2
    logging.info(f"  Najdenych {pairs} dokument(ov) ({total_pages} stran)")

    # KRITICKÁ OPRAVA: Detekcia page ordering
    page_offset = detect_page_order(reader, filename)
    if page_offset == 1:
        logging.warning(f"  [!] Detekované HEADER-FIRST usporiadanie, použijem offset 1")

    # NOVÉ: Paralelné spracovanie
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all pairs
        futures = {}
        for i in range(pairs):
            page_index = i * 2 + page_offset  # OPRAVA: Adaptívny offset!
            future = executor.submit(
                process_hybrid_pair,
                reader, page_index, i+1, pairs,
                filename, student_map, fallback_group
            )
            futures[future] = i

        # Collect results as they complete
        # FÁZA 7, BOD #4: Add timeout to prevent worker deadlocks
        for future in as_completed(futures, timeout=TIMEOUT_WORKER_PAIR):
            try:
                result, full_name, assigned_group, doc_type, pair_num, total_pairs = future.result(timeout=60)
            except TimeoutError:
                logging.error(f"[WORKER TIMEOUT] Hybrid document pair processing timeout")
                # Create failure result
                from collections import namedtuple
                _ProcessingResult = namedtuple('ProcessingResult', ['failed', 'errors', 'processed', 'success'])
                result = _ProcessingResult(failed=1, errors=[f"{filename}: Worker timeout"], processed=0, success=0)
                full_name = "TIMEOUT"
                assigned_group = "ERROR"
                doc_type = "TIMEOUT"
                pair_num = 0
                total_pairs = 0

            # Print progress (from main thread - thread-safe)
            if doc_type == "NEZNAMY":
                logging.warning(f"  [{pair_num}/{total_pairs}] VAROVANIE: Neznamy typ dokumentu, preskakujem")
            elif full_name:
                logging.info(f"  [{pair_num}/{total_pairs}] {doc_type} - {full_name} -> Skupina {assigned_group}")
                if result.missing_students:
                    logging.warning(f"    [!] Študent nebol nájdený v prezenčkách")

            # Merge results (sequential merge - thread-safe)
            merge_result_into_stats(result, stats, missing_students)


def process_all_files(
    student_map: Dict[str, str],
    stats: Dict
) -> Tuple[Dict, List[str], List[Dict]]:
    """
    Process all PDF files (GDPR, PP, hybrid, group combined).

    Args:
        student_map: Dict mapping student names to groups
        stats: Statistics dict

    Returns:
        Tuple[Dict, List[str], List[Dict]]: (stats, missing_docs, missing_students)
    """
    missing_students = []

    # Nájdeme všetky PDF súbory (GDPR aj PP)
    all_pdf_files = find_pdf_files()

    # Filtrovanie GDPR súborov
    logging.info("\n" + "="*70)
    logging.info("SPRACOVANIE GDPR SÚBOROV")
    logging.info("="*70)
    # FÁZA 7, BOD #7: File-level timeout wrapper with graceful degradation
    def _safe_process_file(func, *args, file_label="", **kwargs):
        """Wrapper that enforces TIMEOUT_ENTIRE_FILE and handles failures gracefully."""
        if ENABLE_TIMEOUTS:
            start_time = time.time()
            try:
                # On Windows, use threading-based timeout
                from concurrent.futures import ThreadPoolExecutor as _TPE, TimeoutError as _TE
                with _TPE(max_workers=1) as ex:
                    future = ex.submit(func, *args, **kwargs)
                    future.result(timeout=TIMEOUT_ENTIRE_FILE)
            except Exception as e:
                elapsed = time.time() - start_time
                if elapsed >= TIMEOUT_ENTIRE_FILE * 0.9:
                    logging.error(f"  [TIMEOUT] Súbor {file_label} prekročil timeout {TIMEOUT_ENTIRE_FILE}s, preskakujem.")
                else:
                    logging.error(f"  [ERROR] Spracovanie {file_label} zlyhalo po {elapsed:.1f}s: {e}")
        else:
            func(*args, **kwargs)

    gdpr_files = [(filename, doc_type, group) for filename, doc_type, group in all_pdf_files if doc_type == 'GDPR']
    for filename, doc_type, group in gdpr_files:
        _safe_process_file(process_input_file, doc_type, group, student_map, stats, missing_students, file_label=f"GDPR-{group}")

    # Filtrovanie PP súborov
    logging.info("\n" + "="*70)
    logging.info("SPRACOVANIE PP SÚBOROV")
    logging.info("="*70)
    pp_files = [(filename, doc_type, group) for filename, doc_type, group in all_pdf_files if doc_type == 'PP']
    for filename, doc_type, group in pp_files:
        _safe_process_file(process_input_file, doc_type, group, student_map, stats, missing_students, file_label=f"PP-{group}")

    # Spracovanie hybridných súborov
    logging.info("\n" + "="*70)
    logging.info("SPRACOVANIE HYBRIDNÝCH SÚBOROV")
    logging.info("="*70)
    hybrid_files = find_hybrid_files()
    for filename in hybrid_files:
        logging.info(f"\nHybridný súbor: {filename}")
        _safe_process_file(process_hybrid_file, filename, student_map, stats, missing_students, fallback_group=None, file_label=filename)

    # Spracovanie kombinovaných súborov skupín
    logging.info("\n" + "="*70)
    logging.info("SPRACOVANIE KOMBINOVANÝCH SÚBOROV SKUPÍN")
    logging.info("="*70)
    group_combined_files = find_group_combined_files()
    for filename, fallback_group in group_combined_files:
        logging.info(f"\nKombinovaný súbor skupiny: {filename} (fallback skupina: {fallback_group})")
        _safe_process_file(process_hybrid_file, filename, student_map, stats, missing_students, fallback_group=fallback_group, file_label=filename)

    # Analýza chýbajúcich dokumentov
    gdpr_groups = [group for _, _, group in gdpr_files]
    pp_groups = [group for _, _, group in pp_files]
    expected_groups = list(set(gdpr_groups + pp_groups))
    missing_docs = analyze_missing_documents(expected_groups)

    return stats, missing_docs, missing_students
