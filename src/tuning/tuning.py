"""
Tuning data structure and conversion utilities.

A Tuning is defined by 12 cent values (one per pitch class), with C = 0 cents.
Absolute pitch is determined separately via an A4 reference frequency.

The Pythagorean comma (~23.46 cents) is the amount by which 12 pure fifths
exceed 7 octaves. A well-temperament distributes this comma across the 12
fifths in the circle of fifths.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Sequence


PURE_FIFTH_CENTS = 1200.0 * math.log2(3.0 / 2.0)
PYTHAGOREAN_COMMA = 12.0 * PURE_FIFTH_CENTS - 7.0 * 1200.0
SYNTONIC_COMMA = 1200.0 * math.log2(81.0 / 80.0)
SCHISMA = PYTHAGOREAN_COMMA - SYNTONIC_COMMA

PITCH_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

FIFTH_CIRCLE = ["C", "G", "D", "A", "E", "B", "F#", "C#", "G#", "D#", "A#", "F"]

JUST_INTERVALS_CENTS = {
    "unison":     0.0,
    "minor2":   100.0,
    "major2":   1200.0 * math.log2(9.0 / 8.0),
    "minor3":   1200.0 * math.log2(6.0 / 5.0),
    "major3":   1200.0 * math.log2(5.0 / 4.0),
    "perfect4": 1200.0 * math.log2(4.0 / 3.0),
    "tritone":  600.0,
    "perfect5": PURE_FIFTH_CENTS,
    "minor6":   1200.0 * math.log2(8.0 / 5.0),
    "major6":   1200.0 * math.log2(5.0 / 3.0),
    "minor7":   1200.0 * math.log2(9.0 / 5.0),
    "major7":   1200.0 * math.log2(15.0 / 8.0),
    "octave":   1200.0,
}


@dataclass
class Tuning:
    """A 12-tone tuning specified by cent values relative to C.

    Attributes:
        cents: 12-element list, cents[i] is the offset of pitch class i above C.
               cents[0] should always be 0 (C as reference).
        name: Short identifier.
        description: Optional longer description (e.g., historical context).
    """

    cents: list[float]
    name: str = ""
    description: str = ""

    def __post_init__(self):
        if len(self.cents) != 12:
            raise ValueError(f"Tuning needs exactly 12 cent values, got {len(self.cents)}")
        if abs(self.cents[0]) > 1e-6:
            raise ValueError(f"cents[0] must be 0 (C as reference), got {self.cents[0]}")

    def cents_for(self, pitch_name: str) -> float:
        return self.cents[PITCH_NAMES.index(pitch_name)]

    def offset_from_equal(self, pitch_class: int) -> float:
        """Cents above the equal-tempered position of the same pitch class."""
        return self.cents[pitch_class] - pitch_class * 100.0

    def frequencies(self, a4_hz: float = 440.0) -> list[float]:
        """Absolute frequencies for MIDI notes 0..127."""
        return cents_to_frequencies(self.cents, a4_hz=a4_hz)

    def interval_cents(self, low_pc: int, high_pc: int) -> float:
        """Size of the interval from low_pc to high_pc (assumes same octave or
        wraps via octave). Returns a value in (0, 1200]."""
        diff = (self.cents[high_pc] - self.cents[low_pc]) % 1200.0
        return diff if diff > 1e-9 else 1200.0

    def to_scl_lines(self) -> list[str]:
        """Cent values formatted as Scala .scl body (without header)."""
        lines = []
        for c in self.cents[1:]:
            lines.append(f"{c:.6f}")
        lines.append("1200.000000")
        return lines


def alpha_to_cents(alpha: Sequence[float]) -> list[float]:
    """Convert a 12-element vector of fifth temperings into 12 pitch-class cents.

    alpha[i] is the amount (cents) by which the i-th fifth in FIFTH_CIRCLE
    is narrowed from a pure fifth. The constraint sum(alpha) == PYTHAGOREAN_COMMA
    ensures octave closure.

    Returns 12 cents in canonical pitch-class order (C, C#, D, ..., B).
    """
    if len(alpha) != 12:
        raise ValueError(f"alpha must have 12 elements, got {len(alpha)}")

    cents_by_name: dict[str, float] = {"C": 0.0}
    current = 0.0
    for i in range(11):
        current = (current + PURE_FIFTH_CENTS - alpha[i]) % 1200.0
        cents_by_name[FIFTH_CIRCLE[i + 1]] = current

    closure_error = (current + PURE_FIFTH_CENTS - alpha[11]) % 1200.0
    if closure_error > 1e-3 and closure_error < 1200.0 - 1e-3:
        raise ValueError(
            f"Fifth circle does not close: residual {closure_error:.4f} cents. "
            f"sum(alpha) = {sum(alpha):.4f}, expected {PYTHAGOREAN_COMMA:.4f}."
        )

    return [cents_by_name[name] for name in PITCH_NAMES]


def cents_to_frequencies(cents: Sequence[float], a4_hz: float = 440.0) -> list[float]:
    """Build a 128-element frequency table for MIDI notes 0..127.

    The 12 cent values define one octave (C=0, ..., B); octaves above and below
    are powers of 2. A4 (MIDI 69) is pinned to a4_hz.
    """
    if len(cents) != 12:
        raise ValueError(f"cents must have 12 elements, got {len(cents)}")

    a_pc = 9
    cents_at_a = cents[a_pc]

    freqs: list[float] = []
    for midi_note in range(128):
        pc = midi_note % 12
        octave = midi_note // 12
        a4_octave = 69 // 12
        delta_cents = cents[pc] - cents_at_a + 1200.0 * (octave - a4_octave)
        freqs.append(a4_hz * (2.0 ** (delta_cents / 1200.0)))
    return freqs
