"""
QuickNav - A smart directory navigation tool with tags, fuzzy search, and usage statistics.

QuickNav helps you navigate directories faster by remembering your frequently used
directories, allowing you to tag them, and providing fuzzy search capabilities.
"""

__version__ = "1.0.0"
__author__ = "gitstq"
__license__ = "MIT"

from quicknav.cli import main
from quicknav.database import Database
from quicknav.models import Directory, Tag

__all__ = ["main", "Database", "Directory", "Tag", "__version__"]
