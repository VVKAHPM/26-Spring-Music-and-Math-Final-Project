"""Reader and writer for Scala .scl tuning files.

Format reference: http://www.huygens-fokker.org/scala/scl_format.html

Layout:
  - Lines beginning with '!' are comments.
  - First non-comment line: description (free-form, may be empty).
  - Second non-comment line: pitch count (integer).
  - Following N lines: pitch values, each one of:
        decimal cents (must contain '.')         e.g. 100.5
        ratio (numerator/denominator)            e.g. 5/4
        integer ratio (implicit /1)              e.g. 2

The first pitch in the file is the first step ABOVE the 1/1 reference (i.e.,
0.0 cents is implicit and not listed). The last pitch is the period (1200.0
cents for octave-repeating scales).

For 12-tone tunings, a .scl file has 12 pitch lines; this module converts them
into a Tuning whose `cents` field has 12 entries with cents[0] == 0 (C as the
implicit reference) and the final octave (1200) dropped, since it is redundant
with the C of the next octave.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from .tuning import Tuning


_RATIO_RE = re.compile(r"^\s*(\d+)\s*/\s*(\d+)\s*$")
_INT_RE = re.compile(r"^\s*(\d+)\s*$")
_DEC_RE = re.compile(r"^\s*([+-]?\d+\.\d*|\.\d+)\s*([eE][+-]?\d+)?\s*$")


def _parse_pitch_token(token: str) -> float:
    """Parse one Scala pitch line into cents.

    Trailing comments (anything after whitespace) are tolerated.
    """
    head = token.split()[0] if token.strip() else ""
    if not head:
        raise ValueError(f"Empty pitch token in line: {token!r}")

    if "/" in head:
        m = _RATIO_RE.match(head)
        if not m:
            raise ValueError(f"Malformed ratio: {head!r}")
        num, den = int(m.group(1)), int(m.group(2))
        if num <= 0 or den <= 0:
            raise ValueError(f"Ratio must be positive: {head!r}")
        return 1200.0 * math.log2(num / den)

    if "." in head:
        if not _DEC_RE.match(head):
            raise ValueError(f"Malformed decimal cents: {head!r}")
        return float(head)

    if _INT_RE.match(head):
        n = int(head)
        if n <= 0:
            raise ValueError(f"Integer ratio must be positive: {head!r}")
        return 1200.0 * math.log2(n)

    raise ValueError(f"Cannot parse pitch token: {head!r}")


def parse_scl(path: str | Path) -> Tuning:
    """Read a .scl file and return a Tuning.

    For 12-tone scales, the parser maps the 12 pitch lines onto the 12 pitch
    classes C#..B (the last entry, expected to be 1200 cents, is checked but
    not stored; C=0 is implicit). For other sizes, the parser raises ValueError
    since the project assumes 12-tone temperaments.
    """
    path = Path(path)
    raw_lines = path.read_text(encoding="utf-8").splitlines()

    significant: list[str] = []
    for line in raw_lines:
        stripped = line.strip()
        if stripped.startswith("!"):
            continue
        significant.append(line)

    if len(significant) < 2:
        raise ValueError(f"{path}: not enough content (need description + count + pitches)")

    description = significant[0].strip()

    count_line = significant[1].strip().split()
    if not count_line:
        raise ValueError(f"{path}: missing pitch count")
    try:
        count = int(count_line[0])
    except ValueError as e:
        raise ValueError(f"{path}: invalid pitch count {count_line[0]!r}") from e

    if count != 12:
        raise ValueError(
            f"{path}: expected 12-tone scale, got {count}. This project only supports 12-tone temperaments."
        )

    pitch_tokens = significant[2:]
    if len(pitch_tokens) < count:
        raise ValueError(f"{path}: expected {count} pitches, found {len(pitch_tokens)}")

    pitch_cents = [_parse_pitch_token(tok) for tok in pitch_tokens[:count]]

    if abs(pitch_cents[-1] - 1200.0) > 1e-3:
        raise ValueError(
            f"{path}: last pitch must be the octave (1200 cents), got {pitch_cents[-1]:.4f}. "
            "Non-octave-repeating scales are not supported."
        )

    cents = [0.0] + pitch_cents[:-1]

    return Tuning(cents=cents, name=path.stem, description=description)


def write_scl(tuning: Tuning, path: str | Path, description: str | None = None) -> None:
    """Write a Tuning to a .scl file."""
    path = Path(path)
    desc = description if description is not None else (tuning.description or tuning.name)
    pitch_lines = tuning.to_scl_lines()

    body = [
        f"! {path.name}",
        "!",
        desc,
        f" {len(pitch_lines)}",
        "!",
        *[f" {line}" for line in pitch_lines],
        "",
    ]
    path.write_text("\n".join(body), encoding="utf-8")
