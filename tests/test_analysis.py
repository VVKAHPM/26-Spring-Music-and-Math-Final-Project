"""Tests for the analysis module (CSV loading + W matrix construction)."""

from __future__ import annotations

import numpy as np
import pytest

from src.analysis.extract import build_w_matrix, load_harmonic_csv, load_melodic_csv
from src.analysis import analyze_corpus


def test_build_w_matrix_normalization():
    """A single interval entry should produce a normalised W."""
    intervals = [{"root_pc": 0, "semitone_distance": 7, "duration": 3.5}]
    W = build_w_matrix(intervals)
    assert W.shape == (12, 12)
    assert abs(np.sum(W) - 1.0) < 1e-9
    assert abs(W[0, 7] - 1.0) < 1e-9
    assert np.sum(W[:, 0]) == 0.0


def test_build_w_matrix_multiple_entries():
    """Multiple entries aggregate correctly and normalise."""
    intervals = [
        {"root_pc": 0, "semitone_distance": 4, "duration": 1.0},   # C-E
        {"root_pc": 0, "semitone_distance": 7, "duration": 3.0},   # C-G, 3x weight
    ]
    W = build_w_matrix(intervals)
    assert abs(W[0, 4] - 0.25) < 1e-9
    assert abs(W[0, 7] - 0.75) < 1e-9


def test_build_w_matrix_accepts_unison_but_it_doesnt_contribute():
    """Unison entries (sd=0) accumulate in column 0 but loaders filter them.
    build_w_matrix itself does not filter — that's the loader's job."""
    intervals = [{"root_pc": 3, "semitone_distance": 0, "duration": 5.0}]
    W = build_w_matrix(intervals)
    # W will have 5.0 in column 0, normalized to 1.0 there.
    assert W.shape == (12, 12)
    assert abs(W[3, 0] - 1.0) < 1e-9


def test_analyze_corpus_default():
    """Default CSV paths produce a valid W matrix."""
    W = analyze_corpus()
    assert W.shape == (12, 12)
    assert abs(np.sum(W) - 1.0) < 1e-9
    assert np.sum(W[:, 0]) == 0.0  # column 0 is all zero
    assert np.sum(W) > 0


def test_analyze_corpus_all_rows_nonzero():
    """Every root pitch class 0..11 should have non-zero total weight."""
    W = analyze_corpus()
    row_sums = W.sum(axis=1)
    for pc in range(12):
        assert row_sums[pc] > 0, f"Root PC {pc} has zero weight"


def test_analyze_corpus_every_semitone_present():
    """Every semitone distance 1..11 should have at least one non-zero entry."""
    W = analyze_corpus()
    for sd in range(1, 12):
        assert W[:, sd].sum() > 0, f"SD {sd} has zero weight"


def test_harmonic_csv_columns():
    """Harmonic CSV has expected columns and parses without error."""
    intervals = load_harmonic_csv(
        "others/member3/音程统计2/harmonic_intervals.csv"
    )
    assert len(intervals) > 0
    for entry in intervals:
        assert 0 <= entry["root_pc"] <= 11
        assert 1 <= entry["semitone_distance"] <= 11
        assert entry["duration"] > 0


def test_melodic_csv_columns():
    """Melodic CSV has expected columns and parses without error."""
    intervals = load_melodic_csv(
        "others/member3/音程统计2/melodic_intervals.csv"
    )
    assert len(intervals) > 0
    for entry in intervals:
        assert 0 <= entry["root_pc"] <= 11
        assert 1 <= entry["semitone_distance"] <= 11
        assert entry["duration"] > 0
