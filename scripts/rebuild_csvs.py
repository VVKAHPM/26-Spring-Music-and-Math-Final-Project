"""Run member3's exact harmonic + melodic extraction on the complete corpus.

Uses member3's logic unchanged — only fixes the WTC2 prelude filelist
from a partial list to the complete range(1,25).
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

from music21 import chord, converter, interval


def main() -> int:
    proj_root = Path(__file__).resolve().parents[1]
    m3_dir = proj_root / "others" / "member3" / "音程统计2"
    krn_dir = m3_dir / "wtc_scores"

    # Complete filelist (member3's exact structure, with fixed WTC2 preludes)
    filelist = [
        [f"wtc1_fugue{i}.krn" for i in range(1, 25)],
        [f"wtc1_prelude{i}.krn" for i in range(1, 25)],
        [f"wtc2_fugue{i}.krn" for i in range(1, 25)],
        [f"wtc2_prelude{i}.krn" for i in range(1, 25)],  # <-- FIXED
    ]

    harm_path = m3_dir / "harmonic_intervals.csv"
    melo_path = m3_dir / "melodic_intervals.csv"

    n_harm = 0
    n_melo = 0

    with (
        harm_path.open("w", newline="", encoding="utf-8") as hf,
        melo_path.open("w", newline="", encoding="utf-8") as mf,
    ):
        hw = csv.writer(hf)
        hw.writerow(["file", "bass", "upper", "interval", "duration"])
        mw = csv.writer(mf)
        mw.writerow(["file", "part", "start_pitch", "end_pitch", "interval", "duration"])

        for group in range(4):
            for filename in filelist[group]:
                krn_path = krn_dir / filename
                if not krn_path.exists():
                    print(f"  SKIP {filename}: file not found")
                    continue

                try:
                    score = converter.parse(str(krn_path))
                except Exception as exc:
                    print(f"  FAIL {filename}: parse error ({exc})")
                    continue

                # ---- Harmonic (member3 logic) ----
                h_counter: Counter = Counter()
                try:
                    reduction = score.chordify()
                    for c in reduction.recurse().getElementsByClass("Chord"):
                        if len(c.notes) < 2:
                            continue
                        dur = c.duration.quarterLength
                        bass = c.bass()
                        for upper in c.notes:
                            if upper is bass:
                                continue
                            iv = interval.Interval(bass, upper)
                            if iv.simpleName == "P1":
                                continue
                            key = (bass.name, upper.name, iv.simpleName)
                            h_counter[key] += dur
                except Exception as exc:
                    print(f"  WARN {filename}: harmonic error ({exc})")

                for (bass_n, upper_n, iv_n), dur in h_counter.items():
                    hw.writerow([filename, bass_n, upper_n, iv_n, dur])
                    n_harm += 1

                # ---- Melodic (member3 logic) ----
                m_counter: Counter = Counter()
                try:
                    for part_idx, part in enumerate(score.parts):
                        notes = list(part.recurse().notes)
                        if len(notes) < 2:
                            continue
                        for i in range(len(notes) - 1):
                            n1 = notes[i]
                            n2 = notes[i + 1]
                            dur = n1.duration.quarterLength
                            if isinstance(n1, chord.Chord):
                                n1 = n1.sortAscending().pitches[-1]
                            if isinstance(n2, chord.Chord):
                                n2 = n2.sortAscending().pitches[-1]
                            iv = interval.Interval(n1, n2)
                            key = (
                                part_idx,
                                n1.name,
                                n2.name,
                                iv.directedSimpleName,
                            )
                            m_counter[key] += dur
                except Exception as exc:
                    print(f"  WARN {filename}: melodic error ({exc})")

                for (pidx, s, e, iv_n), dur in m_counter.items():
                    mw.writerow([filename, pidx, s, e, iv_n, dur])
                    n_melo += 1

                print(f"  OK   {filename}: {len(h_counter)} harm, {len(m_counter)} melo")

    print(f"\nDone: {n_harm} harmonic rows, {n_melo} melodic rows")
    print(f"Output: {harm_path}")
    print(f"Output: {melo_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
