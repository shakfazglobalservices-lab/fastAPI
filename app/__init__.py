"""
Warehouse POS Application Package

Main application module with core utilities and initialization.
"""

__version__ = "1.0.0"
__author__ = "Development Team"

from app.core.logger import get_logger

# Package logger
logger = get_logger(__name__)
