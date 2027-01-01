"""SwissTargetPrediction automation package."""

from __future__ import annotations

from .client import SwissClient
from .download import parse_swiss_table, save_swiss_results, set_all_entries
from .records import SwissRecordManager
from .submission import SwissSubmission

__all__ = [
    "SwissClient",
    "SwissRecordManager",
    "SwissSubmission",
    "parse_swiss_table",
    "save_swiss_results",
    "set_all_entries",
]
