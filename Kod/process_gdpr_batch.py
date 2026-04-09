#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GDPR Batch Processor
Spracováva GDPR - 1.pdf, GDPR - 2.pdf, GDPR - 3.pdf súbory

Použitie:
    python process_gdpr_batch.py
"""

import sys
import os
import logging
from pathlib import Path

# Pridaj Kod adresár do Python path
sys.path.insert(0, str(Path(__file__).parent))

# Import funkcií z SWOT.py
from SWOT import process_hybrid_file

def main():
    """Hlavná funkcia - spracuje GDPR - 1, 2, 3.pdf súbory"""

    # Setup logging
    log_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Skupiny'))
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, 'pdf_processing.log')

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

    logging.info("="*70)
    logging.info("GDPR BATCH PROCESSOR - START")
    logging.info("="*70)

    # Cesta k PDF súborom
    base_dir = Path(__file__).parent.parent  # ALADIN3 adresár

    # Definícia GDPR batch súborov
    gdpr_files = [
        {
            'filename': 'GDPR - 1.pdf',
            'fallback_group': 'GDPR 1',
            'expected_students': 9
        },
        {
            'filename': 'GDPR - 2.pdf',
            'fallback_group': 'GDPR 2',
            'expected_students': 10
        },
        {
            'filename': 'GDPR - 3.pdf',
            'fallback_group': 'GDPR 3',
            'expected_students': 9
        }
    ]

    # Použij prázdnu student mapu (použijeme fallback skupiny)
    student_map = {}
    logging.info("Používam fallback skupiny (bez prezenčiek)")

    # Inicializuj štatistiky (podľa SWOT.py štruktúry)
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
    missing_students = []  # List[Dict], nie Set

    # Spracuj každý GDPR batch súbor
    for gdpr_info in gdpr_files:
        filename = gdpr_info['filename']
        fallback_group = gdpr_info['fallback_group']
        expected = gdpr_info['expected_students']

        pdf_path = base_dir / filename

        if not pdf_path.exists():
            logging.error(f"Súbor nenájdený: {pdf_path}")
            continue

        logging.info("")
        logging.info("="*70)
        logging.info(f"SPRACOVÁVAM: {filename}")
        logging.info(f"Fallback skupina: {fallback_group}")
        logging.info(f"Očakávaný počet študentov: {expected}")
        logging.info("="*70)

        # Spracuj súbor pomocou process_hybrid_file()
        # Signature: process_hybrid_file(filename, student_map, stats, missing_students, fallback_group, max_workers)
        process_hybrid_file(
            filename=str(pdf_path),
            student_map=student_map,
            stats=stats,
            missing_students=missing_students,
            fallback_group=fallback_group,
            max_workers=4
        )

        logging.info(f"Hotovo: {filename}")

    # Finálny report
    logging.info("")
    logging.info("="*70)
    logging.info("FINÁLNY REPORT - GDPR BATCH")
    logging.info("="*70)

    total_docs = sum(
        stats['by_group'].get(f"GDPR {i}", {}).get('gdpr', 0)
        for i in [1, 2, 3]
    )

    logging.info(f"Celkom spracovaných GDPR dokumentov: {total_docs}/28")
    logging.info("")

    for i in [1, 2, 3]:
        group = f"GDPR {i}"
        gdpr_count = stats['by_group'].get(group, {}).get('gdpr', 0)
        logging.info(f"  {group}: {gdpr_count} GDPR dokumentov")

    if missing_students:
        logging.warning(f"Nenájdených študentov v prezenčkách: {len(missing_students)}")

    logging.info("")
    logging.info("="*70)
    logging.info("GDPR BATCH PROCESSOR - KONIEC")
    logging.info("="*70)

    return 0

if __name__ == '__main__':
    sys.exit(main())
