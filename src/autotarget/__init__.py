"""autotarget: automated compound target prediction package."""

from .config import AutoTargetConfig
from .pharm.client import PharmMapperPredictor
from .swiss.client import SwissTargetPredictor

__all__ = [
    "AutoTargetConfig",
    "PharmMapperPredictor",
    "SwissTargetPredictor",
]

__version__ = "0.1.0"
