"""Historical well-temperaments, defined parametrically.

Each preset specifies how the Pythagorean comma (~23.46 cents) is distributed
across the 12 fifths in the circle of fifths
(FIFTH_CIRCLE = C, G, D, A, E, B, F#, C#, G#, D#, A#, F).

The dictionary value at index i is the amount (cents) by which the fifth
starting at FIFTH_CIRCLE[i] is narrowed from a pure fifth (701.955 cents).
All values must sum to PYTHAGOREAN_COMMA for octave closure.

These values follow the most common modern presentation; for a serious paper,
each preset's cent values should be cross-checked against authoritative
sources such as Barbour's *Tuning and Temperament* or the Scala scale archive.
"""

from __future__ import annotations

from .tuning import (
    PYTHAGOREAN_COMMA,
    SCHISMA,
    SYNTONIC_COMMA,
    Tuning,
    alpha_to_cents,
)


def equal_temperament() -> Tuning:
    """12-TET: every fifth narrowed by 1/12 Pythagorean comma."""
    alpha = [PYTHAGOREAN_COMMA / 12.0] * 12
    return Tuning(
        cents=alpha_to_cents(alpha),
        name="equal",
        description="12-tone equal temperament (1/12 Pythagorean comma per fifth)",
    )


def werckmeister3() -> Tuning:
    """Werckmeister III (1691).

    Four fifths narrowed by 1/4 Pythagorean comma each: C-G, G-D, D-A, B-F#.
    All other fifths are pure.
    """
    q = PYTHAGOREAN_COMMA / 4.0
    alpha = [q, q, q, 0.0, 0.0, q, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    return Tuning(
        cents=alpha_to_cents(alpha),
        name="werckmeister3",
        description="Werckmeister III (1691) - 4 fifths x 1/4 Pythagorean comma",
    )


def kirnberger3() -> Tuning:
    """Kirnberger III (1779).

    Four fifths narrowed by 1/4 syntonic comma each: C-G, G-D, D-A, A-E
    (producing a pure C-E major third). F#-C# absorbs the schisma to close
    the circle.
    """
    q = SYNTONIC_COMMA / 4.0
    alpha = [q, q, q, q, 0.0, 0.0, SCHISMA, 0.0, 0.0, 0.0, 0.0, 0.0]
    return Tuning(
        cents=alpha_to_cents(alpha),
        name="kirnberger3",
        description="Kirnberger III (1779) - 4 fifths x 1/4 syntonic comma + schisma on F#-C#",
    )


def vallotti() -> Tuning:
    """Vallotti (1779).

    Six consecutive fifths narrowed by 1/6 Pythagorean comma each:
    F-C, C-G, G-D, D-A, A-E, E-B. All other fifths are pure.
    """
    s = PYTHAGOREAN_COMMA / 6.0
    alpha = [s, s, s, s, s, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, s]
    return Tuning(
        cents=alpha_to_cents(alpha),
        name="vallotti",
        description="Vallotti (1779) - 6 fifths x 1/6 Pythagorean comma",
    )


def lehman2() -> Tuning:
    """Bradley Lehman's 'Bach squiggle' temperament II (2005).

    Derived from the calligraphic title page of WTC I.  Not defined
    parametrically — the cent values are the published specification.
    """
    return Tuning(
        cents=[
            0.0, 98.045, 196.090, 298.045, 392.180, 501.955,
            596.090, 698.045, 798.045, 894.135, 998.045, 1094.135,
        ],
        name="lehman2",
        description="Bradley Lehman Bach-squiggle temperament II (2005)",
    )


PRESETS = {
    "equal": equal_temperament,
    "werckmeister3": werckmeister3,
    "kirnberger3": kirnberger3,
    "vallotti": vallotti,
    "lehman2": lehman2,
}


def get(name: str) -> Tuning:
    if name not in PRESETS:
        raise KeyError(f"Unknown preset: {name!r}. Available: {sorted(PRESETS)}")
    return PRESETS[name]()
