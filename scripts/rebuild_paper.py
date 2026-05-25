"""Rebuild interval CSVs using the ISMIR 2025 paper's exact methodology.

Key differences from member3:
- Harmonic: ALL pairs within each chord (not just bass-to-upper).
- Harmonic weight: chord.beatStrength * chord.quarterLength.
- Melodic weight: n2.beatStrength * min(n1.quarterLength, n2.quarterLength).
- Melodic notes: part.flatten().notes filtered by isNote.
- Pitch mapping: raw MIDI pitch % 12 (no spelling dependency).

Outputs two CSVs with simplified columns:
  harmonic_intervals_paper.csv: file, lower_pc, upper_pc, semitone_distance, weight
  melodic_intervals_paper.csv:  file, part, lower_pc, upper_pc, semitone_distance, weight
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

from music21 import converter


def get_semitone_interval(note1, note2):
    """Exact paper implementation: lower/higher MIDI % 12, semitone distance."""
    p1 = note1.pitch.midi
    p2 = note2.pitch.midi
    lo = min(p1, p2) % 12
    hi = max(p1, p2) % 12
    sd = (hi - lo) % 12
    return lo, hi, sd


def analyze_intervals(score, harmonic=True, melodic=True):
    """Exact paper implementation of interval extraction with beatstrength.

    Returns:
        harmonic_intervals: list of (lower_pc, upper_pc, semitone_distance, weight)
        melodic_intervals: list of (part, lower_pc, upper_pc, semitone_distance, weight)
    """
    harm_result: list[tuple[int, int, int, float]] = []
    melo_result: list[tuple[int, int, int, int, float]] = []

    if harmonic:
        chordified = score.chordify()
        for c in chordified.recurse().getElementsByClass("Chord"):
            notes = c.notes
            if len(notes) < 2:
                continue
            for i in range(len(notes)):
                for j in range(i + 1, len(notes)):
                    if notes[i].isNote and notes[j].isNote:
                        lo, hi, sd = get_semitone_interval(notes[i], notes[j])
                        if sd == 0:
                            continue  # unison / octave
                        w = float(c.beatStrength * c.quarterLength)
                        harm_result.append((lo, hi, sd, w))

    if melodic:
        for part_idx, part in enumerate(score.parts):
            notes = [n for n in part.flatten().notes if n.isNote]
            if len(notes) < 2:
                continue
            for i in range(len(notes) - 1):
                n1, n2 = notes[i], notes[i + 1]
                lo, hi, sd = get_semitone_interval(n1, n2)
                if sd == 0:
                    continue
                w_dur = min(float(n1.quarterLength), float(n2.quarterLength))
                w = float(n2.beatStrength) * w_dur
                melo_result.append((part_idx, lo, hi, sd, w))

    return harm_result, melo_result


def main() -> int:
    proj_root = Path(__file__).resolve().parents[1]
    m3_dir = proj_root / "others" / "member3" / "音程统计2"
    krn_dir = m3_dir / "wtc_scores"

    filelist = [
        [f"wtc1_fugue{i}.krn" for i in range(1, 25)],
        [f"wtc1_prelude{i}.krn" for i in range(1, 25)],
        [f"wtc2_fugue{i}.krn" for i in range(1, 25)],
        [f"wtc2_prelude{i}.krn" for i in range(1, 25)],
    ]

    harm_path = m3_dir / "harmonic_intervals_paper.csv"
    melo_path = m3_dir / "melodic_intervals_paper.csv"

    n_harm, n_melo = 0, 0
    total_harm_weight, total_melo_weight = 0.0, 0.0

    with (
        harm_path.open("w", newline="", encoding="utf-8") as hf,
        melo_path.open("w", newline="", encoding="utf-8") as mf,
    ):
        hw = csv.writer(hf)
        hw.writerow(["file", "lower_pc", "upper_pc", "semitone_distance", "weight"])
        mw = csv.writer(mf)
        mw.writerow(["file", "part", "lower_pc", "upper_pc", "semitone_distance", "weight"])

        for group in range(4):
            for filename in filelist[group]:
                krn_path = krn_dir / filename
                if not krn_path.exists():
                    print(f"  SKIP {filename}: not found")
                    continue

                try:
                    score = converter.parse(str(krn_path))
                except Exception as exc:
                    print(f"  FAIL {filename}: parse error ({exc})")
                    continue

                harm, melo = analyze_intervals(score, harmonic=True, melodic=True)

                for lo, hi, sd, w in harm:
                    hw.writerow([filename, lo, hi, sd, w])
                    n_harm += 1
                    total_harm_weight += w

                for part, lo, hi, sd, w in melo:
                    mw.writerow([filename, part, lo, hi, sd, w])
                    n_melo += 1
                    total_melo_weight += w

                print(f"  OK   {filename}: {len(harm)} harm, {len(melo)} melo")

    print(f"\nDone: {n_harm} harmonic rows (total weight={total_harm_weight:.1f})")
    print(f"      {n_melo} melodic rows  (total weight={total_melo_weight:.1f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
