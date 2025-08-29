"""
Code Similarity Tool

A Python package for calculating code similarity between files and directories
using advanced tokenization and MinHash algorithms.
"""

__version__ = "0.1.0"
__author__ = "Prudhvi Krovvidi"
__email__ = "kprudhvi71@gmail.com"

from .similarity import calculate_similarity
from .cli import main

__all__ = ["calculate_similarity", "main"]
