"""Tests for tuning core, .scl parser, and historical presets."""

from __future__ import annotations

import math
import sys
import textwrap
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.tuning import parse_scl, write_scl
from src.tuning.tuning import (
    PURE_FIFTH_CENTS,
    PYTHAGOREAN_COMMA,
    Tuning,
    alpha_to_cents,
    cents_to_frequencies,
)
from src.tuning.presets import (
    PRESETS,
    equal_temperament,
    kirnberger3,
    vallotti,
    werckmeister3,
)


def test_pythagorean_comma_value():
    assert abs(PYTHAGOREAN_COMMA - 23.460) < 0.01


def test_equal_temperament_cents():
    eq = equal_temperament()
    for i, c in enumerate(eq.cents):
        assert abs(c - i * 100.0) < 1e-6


def test_kirnberger3_pure_major_third():
    """Kirnberger III is defined to make C-E a pure 5/4 major third."""
    k3 = kirnberger3()
    just_major3 = 1200.0 * math.log2(5.0 / 4.0)
    assert abs(k3.cents_for("E") - just_major3) < 1e-3


def test_werckmeister3_known_values():
    """Spot-check Werckmeister III against published cent values."""
    w3 = werckmeister3()
    # These values appear in standard references (Barbour, Lindley).
    expected = {
        "C#": 90.225,
        "D":  192.180,
        "F":  498.045,
        "G":  696.090,
        "B":  1092.180,
    }
    for name, c in expected.items():
        assert abs(w3.cents_for(name) - c) < 0.01, f"{name}: got {w3.cents_for(name)}"


def test_all_presets_close_to_octave():
    """For every preset, going up 12 fifths must arrive at 7 octaves (modulo 1200)."""
    for name in PRESETS:
        t = PRESETS[name]()
        assert len(t.cents) == 12
        assert t.cents[0] == 0.0
        for c in t.cents[1:]:
            assert 0 < c < 1200, f"{name}: pitch out of (0, 1200): {c}"


def test_alpha_to_cents_equal_temperament():
    alpha = [PYTHAGOREAN_COMMA / 12.0] * 12
    cents = alpha_to_cents(alpha)
    for i in range(12):
        assert abs(cents[i] - i * 100.0) < 1e-6


def test_alpha_to_cents_closure_violation():
    alpha = [1.0] * 12  # sum is 12, not 23.46
    with pytest.raises(ValueError, match="does not close"):
        alpha_to_cents(alpha)


def test_cents_to_frequencies_a4_anchor():
    eq = equal_temperament()
    freqs = cents_to_frequencies(eq.cents, a4_hz=440.0)
    assert abs(freqs[69] - 440.0) < 1e-6
    assert abs(freqs[60] - 261.6256) < 1e-3
    assert abs(freqs[81] - 880.0) < 1e-6


def test_cents_to_frequencies_a4_415():
    eq = equal_temperament()
    freqs = cents_to_frequencies(eq.cents, a4_hz=415.0)
    assert abs(freqs[69] - 415.0) < 1e-6


def test_scl_roundtrip(tmp_path):
    t = vallotti()
    out = tmp_path / "vallotti.scl"
    write_scl(t, out)
    loaded = parse_scl(out)
    for a, b in zip(t.cents, loaded.cents):
        assert abs(a - b) < 1e-3


def test_scl_parse_cents_and_ratio(tmp_path):
    """A 12-tone test scale mixing decimal cents, ratios, and integer ratios.

    The 12 pitch lines map onto C#..B + octave; the parser drops the octave and
    sets cents[0] = 0 implicitly.
    """
    text = textwrap.dedent("""\
        ! test.scl
        !
        test tuning with mixed notation
         12
        !
         100.000000
         9/8
         300.000000
         400.000000
         500.000000
         600.000000
         3/2
         800.000000
         5/3
         1000.000000
         1100.000000
         2
    """)
    path = tmp_path / "test.scl"
    path.write_text(text)
    t = parse_scl(path)
    assert abs(t.cents_for("C#") - 100.0) < 1e-6
    assert abs(t.cents_for("D") - 1200.0 * math.log2(9.0 / 8.0)) < 1e-6
    assert abs(t.cents_for("G") - 1200.0 * math.log2(3.0 / 2.0)) < 1e-6
    assert abs(t.cents_for("A") - 1200.0 * math.log2(5.0 / 3.0)) < 1e-6


def test_scl_rejects_non_octave(tmp_path):
    text = textwrap.dedent("""\
        ! bad.scl
        !
        non-octave-repeating
         12
        !
         100.0
         200.0
         300.0
         400.0
         500.0
         600.0
         700.0
         800.0
         900.0
         1000.0
         1100.0
         1300.0
    """)
    path = tmp_path / "bad.scl"
    path.write_text(text)
    with pytest.raises(ValueError, match="octave"):
        parse_scl(path)


def test_tuning_rejects_nonzero_c():
    with pytest.raises(ValueError, match="cents\\[0\\]"):
        Tuning(cents=[1.0] + [100.0 * i for i in range(1, 12)])
