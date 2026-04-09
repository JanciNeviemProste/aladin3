"""
ALADIN3 - Learning System (Adaptive Thresholds)

Provides persistent learning statistics for adaptive fuzzy matching.
Migrated from SWOT.py lines 428-460, 462-482, 882-933.
"""

import os
import json
import logging
from typing import Dict

import swot.config as cfg
from swot.config import (
    _learning_stats,
    LEARNING_STATS_FILE,
    FUZZY_THRESHOLD_STRICT,
    FUZZY_THRESHOLD_STANDARD,
    FUZZY_THRESHOLD_RELAXED,
    FUZZY_THRESHOLD_LENIENT,
    FUZZY_THRESHOLD_FALLBACK,
)


# FÁZA 7, BOD #6: Learning System - Load/Save functions
def load_learning_stats() -> Dict:
    """
    Load learning statistics from previous runs.

    FÁZA 7, BOD #6: Persistent learning storage.
    Merges loaded stats with default structure to ensure all keys exist.

    Returns:
        Dict: Loaded learning statistics (merged with defaults)
    """
    if os.path.exists(LEARNING_STATS_FILE):
        try:
            with open(LEARNING_STATS_FILE, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                # Merge with defaults (preserve structure)
                for key in _learning_stats:
                    if key in loaded:
                        if isinstance(_learning_stats[key], dict):
                            # Convert string keys to numeric for fuzzy thresholds and PSM modes
                            if key in ['fuzzy_threshold_success', 'psm_mode_success']:
                                for subkey in _learning_stats[key]:
                                    str_key = str(subkey)
                                    if str_key in loaded[key]:
                                        _learning_stats[key][subkey] = loaded[key][str_key]
                            else:
                                _learning_stats[key].update(loaded[key])
            logging.info(f"[LEARNING] Loaded stats from {LEARNING_STATS_FILE}")
        except Exception as e:
            logging.warning(f"[LEARNING] Failed to load stats: {e}")

    return _learning_stats


def save_learning_stats():
    """
    Save learning statistics for future runs.

    FÁZA 7, BOD #6: Persistent learning storage.
    Converts numeric keys to strings for JSON compatibility.
    """
    try:
        # Convert numeric keys to strings for JSON serialization
        json_stats = {}
        for key, value in _learning_stats.items():
            if isinstance(value, dict) and any(isinstance(k, (int, float)) for k in value.keys()):
                json_stats[key] = {str(k): v for k, v in value.items()}
            else:
                json_stats[key] = value

        with open(LEARNING_STATS_FILE, 'w', encoding='utf-8') as f:
            json.dump(json_stats, f, indent=2, ensure_ascii=False)
        logging.info(f"[LEARNING] Saved stats to {LEARNING_STATS_FILE}")
    except Exception as e:
        logging.error(f"[LEARNING] Failed to save stats: {e}")


# FÁZA 7, BOD #6: Adaptive threshold selection based on learning stats
def get_adaptive_threshold(level: str = 'STANDARD') -> float:
    """
    Get adaptive threshold based on learning statistics.

    FÁZA 7, BOD #6: Learning system - adaptive optimization.
    Adjusts thresholds based on historical success rates.

    Args:
        level: Threshold level - 'STRICT', 'STANDARD', 'RELAXED', 'LENIENT', 'FALLBACK'

    Returns:
        float: Optimized threshold value (0.0-1.0)

    Algorithm:
    - If success rate > 90% (high performance), increase threshold (+0.02) for more precision
    - If success rate < 60% (poor performance), decrease threshold (-0.02) for more recall
    - Requires minimum 50 attempts for statistical significance
    """
    # Default thresholds (fallback if no learning data)
    defaults = {
        'STRICT': FUZZY_THRESHOLD_STRICT,
        'STANDARD': FUZZY_THRESHOLD_STANDARD,
        'RELAXED': FUZZY_THRESHOLD_RELAXED,
        'LENIENT': FUZZY_THRESHOLD_LENIENT,
        'FALLBACK': FUZZY_THRESHOLD_FALLBACK,
    }

    base_threshold = defaults.get(level, 0.80)

    # Learning: Adjust threshold based on historical success
    stats = _learning_stats['fuzzy_threshold_success']

    if base_threshold in stats:
        attempts = stats[base_threshold]['attempts']
        success = stats[base_threshold]['success']

        if attempts >= 50:  # Minimum sample size for statistical significance
            success_rate = success / attempts

            # High success rate -> increase threshold (more strict, better precision)
            if success_rate > 0.90:
                adjusted = min(base_threshold + 0.02, 0.95)
                logging.debug(f"[LEARNING] Threshold {base_threshold} -> {adjusted} (high success: {success_rate:.1%})")
                return adjusted

            # Low success rate -> decrease threshold (more lenient, better recall)
            elif success_rate < 0.60:
                adjusted = max(base_threshold - 0.02, 0.50)
                logging.debug(f"[LEARNING] Threshold {base_threshold} -> {adjusted} (low success: {success_rate:.1%})")
                return adjusted

    return base_threshold
