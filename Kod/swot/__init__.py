"""ALADIN3 - PDF Document Processing System

Automated GDPR/PP document processing with OCR and fuzzy matching.
"""

import os
import logging
from typing import Dict

from swot.config import (
    _ocr_cache, _ocr_cache_hits, _ocr_cache_misses,
    _quality_cache, _quality_cache_hits, _quality_cache_misses,
    _learning_stats,
)
from swot.learning import load_learning_stats, save_learning_stats
from swot.environment import initialize_environment
from swot.processing.orchestrator import process_all_files
from swot.reporting.reports import generate_final_reports
import swot.config as cfg


def main() -> None:
    """
    Main entry point for PDF document processing system.

    Orchestrates the complete workflow:
    1. Initialize environment (logging, folders, student map)
    2. Process all PDF files (GDPR, PP, hybrid, combined)
    3. Generate final reports and statistics
    """
    # Nastav working directory na priečinok kde je SWOT.py
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)  # Kod/ directory
    os.chdir(parent_dir)

    # FÁZA 7, BOD #6: Load learning statistics from previous runs
    load_learning_stats()

    student_map, stats = initialize_environment()
    stats, missing_docs, missing_students = process_all_files(student_map, stats)

    # IMPROVEMENT: Log OCR cache statistics BEFORE final report (fail-safe)
    total_ocr_calls = cfg._ocr_cache_hits + cfg._ocr_cache_misses
    if total_ocr_calls > 0:
        hit_rate = (cfg._ocr_cache_hits / total_ocr_calls) * 100
        logging.info(f"\n{'='*70}")
        logging.info("OCR CACHE STATISTICS")
        logging.info(f"{'='*70}")
        logging.info(f"  Total OCR calls: {total_ocr_calls}")
        logging.info(f"  Cache hits: {cfg._ocr_cache_hits} ({hit_rate:.1f}%)")
        logging.info(f"  Cache misses: {cfg._ocr_cache_misses}")
        logging.info(f"  Cache size: {len(cfg._ocr_cache)} entries")
        logging.info(f"{'='*70}\n")
    else:
        logging.info("\nOCR cache stats: No OCR calls made (cache unused)\n")

    # FÁZA 7, BOD #3: Log quality cache statistics
    total_quality_calls = cfg._quality_cache_hits + cfg._quality_cache_misses
    if total_quality_calls > 0:
        quality_hit_rate = (cfg._quality_cache_hits / total_quality_calls) * 100
        logging.info(f"{'='*70}")
        logging.info("QUALITY CACHE STATISTICS (FÁZA 7)")
        logging.info(f"{'='*70}")
        logging.info(f"  Total quality assessments: {total_quality_calls}")
        logging.info(f"  Cache hits: {cfg._quality_cache_hits} ({quality_hit_rate:.1f}%)")
        logging.info(f"  Cache misses: {cfg._quality_cache_misses}")
        logging.info(f"  Cache size: {len(cfg._quality_cache)} entries")
        logging.info(f"  Impact: Eliminated {cfg._quality_cache_hits} redundant PDF conversions")
        logging.info(f"{'='*70}\n")

    # IMPROVEMENT: Wrap generate_final_reports in try-except for graceful error handling
    try:
        generate_final_reports(stats, missing_docs, missing_students)
    except Exception as e:
        logging.error(f"Error in final report generation: {e}", exc_info=True)
        logging.info("\n" + "="*70)
        logging.info("PROCESSING COMPLETED (with errors in report generation)")
        logging.info(f"Success: {stats['success']}, Failed: {stats['failed']}")
        logging.info("="*70)

    # FÁZA 7, BOD #6: Log learning statistics
    logging.info(f"{'='*70}")
    logging.info("LEARNING SYSTEM STATISTICS (FÁZA 7, BOD #6)")
    logging.info(f"{'='*70}")

    logging.info("Fuzzy Threshold Success Rates:")
    for threshold, data in sorted(cfg._learning_stats['fuzzy_threshold_success'].items()):
        attempts = data['attempts']
        success = data['success']
        if attempts > 0:
            success_rate = (success / attempts) * 100
            logging.info(f"  Threshold {threshold:.2f}: {success}/{attempts} ({success_rate:.1f}%)")

    logging.info("\nPSM Mode Success Rates:")
    for psm, data in sorted(cfg._learning_stats['psm_mode_success'].items()):
        attempts = data['attempts']
        success = data['success']
        if attempts > 0:
            success_rate = (success / attempts) * 100
            logging.info(f"  PSM {psm}: {success}/{attempts} ({success_rate:.1f}%)")

    logging.info(f"{'='*70}\n")

    # FÁZA 7, BOD #6: Save learning statistics for future runs
    save_learning_stats()
