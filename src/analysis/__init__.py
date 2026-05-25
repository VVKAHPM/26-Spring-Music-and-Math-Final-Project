"""Interval statistics from member3 pre-computed CSVs (task 4).

Loads harmonic_intervals.csv and melodic_intervals.csv and produces a 12x12
weight matrix W[root_pc, semitone_distance] for use by the optimizer.
"""

from __future__ import annotations

from .extract import (
    analyze_corpus,
    build_w_matrix,
    load_harmonic_csv,
    load_harmonic_paper,
    load_melodic_csv,
    load_melodic_paper,
)

__all__ = [
    "analyze_corpus",
    "build_w_matrix",
    "load_harmonic_csv",
    "load_harmonic_paper",
    "load_melodic_csv",
    "load_melodic_paper",
]
