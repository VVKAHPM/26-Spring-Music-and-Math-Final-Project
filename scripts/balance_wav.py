"""CLI: mix a stereo WAV to mono and write it as L=R stereo.

Workaround for SoundFonts whose stereo sample pairs are not properly panned
(see src/audio/balance.py). Use this after `scripts/render.py` if the rendered
audio sounds heavily biased to one channel.

Example
-------
    python scripts/balance_wav.py \\
        data/output/bwv846_werckmeister3.wav \\
        data/output/bwv846_werckmeister3_balanced.wav
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.audio import balance_wav


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collapse a WAV to mono, write as L=R stereo.")
    parser.add_argument("input", type=Path, help="Input WAV file (16-bit PCM)")
    parser.add_argument("output", type=Path, help="Output WAV file")
    parser.add_argument(
        "--mode",
        choices=["mix", "left", "right"],
        default="mix",
        help="How to collapse to mono. 'mix' = (L+R)/2 (loudest, but can be muddy); "
             "'left' = use L only (recommended for the project's Cembalo_Mietke.sf2); "
             "'right' = use R only.",
    )
    args = parser.parse_args(argv)

    if not args.input.exists():
        print(f"Error: input not found: {args.input}", file=sys.stderr)
        return 1

    try:
        balance_wav(args.input, args.output, mode=args.mode)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(f"Wrote {args.output} (mode={args.mode})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
