"""
ALADIN3 - Processing Statistics

Thread-safe container for processing results, group stats initialization,
and result merging.

Moved from SWOT.py:
- ProcessingResult class   (line ~707)
- init_group_stats         (line ~2311)
- merge_result_into_stats  (line ~2618)
"""

import logging
from typing import Dict, List, Any, Optional

from swot.config import _stats_lock


class ProcessingResult:
    """Thread-safe container pre výsledky spracovania"""
    def __init__(self):
        self.success = 0
        self.failed = 0
        self.gdpr_success = 0
        self.gdpr_failed = 0
        self.pp_success = 0
        self.pp_failed = 0
        self.errors = []
        self.files = []
        self.missing_students = []
        self.by_group = {}


def init_group_stats(stats: Dict, group: str) -> None:
    """
    Inicializuje štatistiky pre skupinu ak ešte neexistujú.
    """
    if group not in stats['by_group']:
        stats['by_group'][group] = {'gdpr': False, 'pp': False, 'errors': []}


def merge_result_into_stats(result: Any, stats: Dict, missing_students: List[Dict]) -> None:
    """
    Zlúči ProcessingResult do shared stats (THREAD-SAFE pomocou lock).

    OPRAVA 6: Pridaný global lock pre synchronizáciu paralelných threads.
    Zabráni race conditions pri úprave shared stats dictionary.
    """
    # OPRAVA 6: Thread-safe critical section
    with _stats_lock:
        stats['success'] += result.success
        stats['failed'] += result.failed
        stats['gdpr_success'] += result.gdpr_success
        stats['gdpr_failed'] += result.gdpr_failed
        stats['pp_success'] += result.pp_success
        stats['pp_failed'] += result.pp_failed
        stats['errors'].extend(result.errors)
        stats['files'].extend(result.files)
        missing_students.extend(result.missing_students)

        # Merge by_group stats
        for group, group_stats in result.by_group.items():
            if group not in stats['by_group']:
                stats['by_group'][group] = {'gdpr': False, 'pp': False, 'errors': []}

            if group_stats['gdpr']:
                stats['by_group'][group]['gdpr'] = True
            if group_stats['pp']:
                stats['by_group'][group]['pp'] = True
            stats['by_group'][group]['errors'].extend(group_stats['errors'])
