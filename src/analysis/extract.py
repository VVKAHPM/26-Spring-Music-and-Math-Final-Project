"""Interval weight matrix from pre-computed interval CSV statistics.

Supports two CSV formats:
  - member3 legacy: harmonic_intervals.csv, melodic_intervals.csv
  - paper (ISMIR 2025): harmonic_intervals_paper.csv, melodic_intervals_paper.csv

The paper format is preferred when available — it uses the ISMIR 2025 methodology
(all chord pairs, beatStrength weighting, min-duration for melodic).
"""

from __future__ import annotations

import csv
import logging
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

# ---- Pitch-class lookup (handles E-, F##, G-- etc.) ----
# music21's pitch.Pitch normalises all spellings to 0-11 automatically.
_PC_CACHE: dict[str, int] = {}


def _name_to_pc(name: str) -> int:
    """Map a pitch-class name like 'C', 'F#', 'E-', 'F##' to 0..11."""
    if name not in _PC_CACHE:
        from music21.pitch import Pitch

        _PC_CACHE[name] = Pitch(name).pitchClass
    return _PC_CACHE[name]


# ---- member3 CSV loaders (legacy) ----


def load_harmonic_csv(path: str | Path) -> list[dict]:
    """Load member3 harmonic_intervals.csv → list of {root_pc, sd, duration}.

    The CSV has columns: file, bass, upper, interval, duration.
    bass is the lowest note (root), upper is the higher note.
    Unisons (P1) are already excluded by member3.
    """
    intervals: list[dict] = []
    path = Path(path)

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                bass_pc = _name_to_pc(row["bass"].strip())
                upper_pc = _name_to_pc(row["upper"].strip())
                dur = float(row["duration"])
            except (ValueError, KeyError):
                continue

            if dur <= 0:
                continue

            sd = (upper_pc - bass_pc) % 12
            if sd == 0:
                continue

            intervals.append({"root_pc": bass_pc, "semitone_distance": sd, "duration": dur})

    return intervals


def load_melodic_csv(path: str | Path) -> list[dict]:
    """Load member3 melodic_intervals.csv → list of {root_pc, sd, duration}.

    The CSV has columns: file, part, start_pitch, end_pitch, interval, duration.
    Directed interval names (e.g. 'm-3') are ignored; we use the pitch-class
    difference directly.  Root is the lower of the two pitch classes.  Unisons
    are skipped.
    """
    intervals: list[dict] = []
    path = Path(path)

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                pc1 = _name_to_pc(row["start_pitch"].strip())
                pc2 = _name_to_pc(row["end_pitch"].strip())
                dur = float(row["duration"])
            except (ValueError, KeyError):
                continue

            if dur <= 0:
                continue

            lower_pc = min(pc1, pc2)
            upper_pc = max(pc1, pc2)
            sd = (upper_pc - lower_pc) % 12
            if sd == 0:
                continue

            intervals.append({"root_pc": lower_pc, "semitone_distance": sd, "duration": dur})

    return intervals


# ---- Paper (ISMIR 2025) CSV loaders ----


def load_harmonic_paper(path: str | Path) -> list[dict]:
    """Load harmonic_intervals_paper.csv → list of {root_pc, sd, duration}.

    Columns: file, lower_pc, upper_pc, semitone_distance, weight.
    lower_pc is the lower pitch class; root_pc = lower_pc.
    weight = chord.beatStrength * chord.quarterLength.
    """
    intervals: list[dict] = []
    path = Path(path)

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                root_pc = int(row["lower_pc"])
                sd = int(row["semitone_distance"])
                w = float(row["weight"])
            except (ValueError, KeyError):
                continue

            if w <= 0 or sd == 0:
                continue

            intervals.append({"root_pc": root_pc, "semitone_distance": sd, "duration": w})

    return intervals


def load_melodic_paper(path: str | Path) -> list[dict]:
    """Load melodic_intervals_paper.csv → list of {root_pc, sd, duration}.

    Columns: file, part, lower_pc, upper_pc, semitone_distance, weight.
    weight = n2.beatStrength * min(n1.quarterLength, n2.quarterLength).
    """
    intervals: list[dict] = []
    path = Path(path)

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                root_pc = int(row["lower_pc"])
                sd = int(row["semitone_distance"])
                w = float(row["weight"])
            except (ValueError, KeyError):
                continue

            if w <= 0 or sd == 0:
                continue

            intervals.append({"root_pc": root_pc, "semitone_distance": sd, "duration": w})

    return intervals


# ---- Matrix builder ----


def build_w_matrix(intervals: list[dict]) -> np.ndarray:
    """Aggregate interval dicts into a 12×12 weight matrix, normalized to sum=1.

    W[root_pc, semitone_distance] holds the normalized duration weight.
    Column 0 (unison) is always zero.
    """
    W = np.zeros((12, 12), dtype=np.float64)

    for entry in intervals:
        r = entry["root_pc"]
        sd = entry["semitone_distance"]
        W[r, sd] += entry["duration"]

    total = float(np.sum(W))
    if total <= 0:
        raise ValueError("No intervals found — total duration is zero.")

    W /= total
    return W


# ---- Public API ----


def analyze_corpus(
    harmonic_csv: str | Path | None = None,
    melodic_csv: str | Path | None = None,
    method: str = "paper",
    progress: bool = True,
) -> np.ndarray:
    """Load interval CSVs and return a combined 12×12 W matrix.

    By default (method="paper"), loads harmonic_intervals_paper.csv and
    melodic_intervals_paper.csv from the member3 directory.
    Use method="member3" for the legacy CSVs.

    Args:
        harmonic_csv: Path to harmonic CSV (or None for default).
        melodic_csv: Path to melodic CSV (or None for default).
        method: "paper" or "member3" — which format to expect.
        progress: Print summary to stderr.

    Returns:
        12×12 numpy array W where W[root_pc, semitone_distance] is the
        normalized weight of each interval class.
    """
    _default_dir = Path(__file__).parents[2] / "others" / "member3" / "音程统计2"

    if method == "paper":
        load_h = load_harmonic_paper
        load_m = load_melodic_paper
        default_h = _default_dir / "harmonic_intervals_paper.csv"
        default_m = _default_dir / "melodic_intervals_paper.csv"
    else:
        load_h = load_harmonic_csv
        load_m = load_melodic_csv
        default_h = _default_dir / "harmonic_intervals.csv"
        default_m = _default_dir / "melodic_intervals.csv"

    if harmonic_csv is None:
        harmonic_csv = default_h
    else:
        harmonic_csv = Path(harmonic_csv)

    if melodic_csv is None:
        melodic_csv = default_m
    else:
        melodic_csv = Path(melodic_csv)

    all_intervals: list[dict] = []

    if harmonic_csv.exists():
        h = load_h(harmonic_csv)
        all_intervals.extend(h)
        if progress:
            print(f"  Harmonic: {len(h)} rows from {harmonic_csv.name}", flush=True)
    else:
        logger.warning("Harmonic CSV not found: %s", harmonic_csv)

    if melodic_csv.exists():
        m = load_m(melodic_csv)
        all_intervals.extend(m)
        if progress:
            print(f"  Melodic:  {len(m)} rows from {melodic_csv.name}", flush=True)
    else:
        logger.warning("Melodic CSV not found: %s", melodic_csv)

    if not all_intervals:
        raise ValueError("No intervals loaded — check CSV paths.")

    if progress:
        print(f"  Total: {len(all_intervals)} interval entries.", flush=True)

    return build_w_matrix(all_intervals)
