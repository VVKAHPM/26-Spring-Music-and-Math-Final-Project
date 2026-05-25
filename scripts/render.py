"""CLI: render a MIDI file with a custom tuning.

Examples
--------
Render with a Scala file:
    python scripts/render.py \\
        --midi data/midi/wtc1_no1_prelude.mid \\
        --scl data/scl/werckmeister3.scl \\
        --soundfont data/soundfonts/harpsichord.sf2 \\
        --output data/output/wtc1_no1_werckmeister3.wav \\
        --a4 415

Render with a named preset:
    python scripts/render.py \\
        --midi data/midi/wtc1_no1_prelude.mid \\
        --preset kirnberger3 \\
        --soundfont data/soundfonts/harpsichord.sf2 \\
        --output data/output/wtc1_no1_kirnberger3.wav
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.tuning import parse_scl
from src.tuning.presets import PRESETS, get as get_preset
from src.audio import render_audio, RenderError


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Render a MIDI file with a custom 12-tone tuning.")
    p.add_argument("--midi", required=True, type=Path, help="Input MIDI file")
    tuning_group = p.add_mutually_exclusive_group(required=True)
    tuning_group.add_argument("--scl", type=Path, help="Scala .scl tuning file")
    tuning_group.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        help="Name of a built-in historical preset",
    )
    p.add_argument("--soundfont", required=True, type=Path, help="SoundFont (.sf2) file")
    p.add_argument("--output", required=True, type=Path, help="Output .wav path")
    p.add_argument("--a4", type=float, default=440.0, help="A4 reference frequency in Hz (default 440)")
    p.add_argument(
        "--gain",
        type=float,
        default=0.1,
        help="FluidSynth render gain (default 0.1).",
    )
    p.add_argument(
        "--program",
        type=int,
        default=6,
        help="GM program number for the instrument applied to all 12 channels (default 6 = Harpsichord)",
    )
    p.add_argument(
        "--keep-tuned-midi",
        type=Path,
        default=None,
        help="Optional path to save the intermediate retuned MIDI file",
    )
    p.add_argument(
        "--balance",
        action="store_true",
        help="Post-process: collapse stereo to a single mono signal and write it as L=R. "
             "Use this with SoundFonts whose stereo panning is broken (e.g. Cembalo_Mietke.sf2).",
    )
    p.add_argument(
        "--balance-mode",
        choices=["mix", "left", "right"],
        default="left",
        help="How to collapse to mono when --balance is set. "
             "'mix' = (L+R)/2 (loudest but can cause comb-filter muddiness); "
             "'left' = use L only (recommended for this project's Cembalo_Mietke.sf2); "
             "'right' = use R only.",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.scl is not None:
        tuning = parse_scl(args.scl)
        tuning_label = f"{tuning.name} (from {args.scl.name})"
    else:
        tuning = get_preset(args.preset)
        tuning_label = f"preset {args.preset}"

    print(f"Tuning:     {tuning_label}")
    print(f"A4:         {args.a4} Hz")
    print(f"MIDI in:    {args.midi}")
    print(f"SoundFont:  {args.soundfont}")
    print(f"Output:     {args.output}")

    try:
        render_audio(
            midi_path=args.midi,
            tuning=tuning,
            soundfont_path=args.soundfont,
            output_path=args.output,
            a4_hz=args.a4,
            instrument_program=args.program,
            gain=args.gain,
            keep_tuned_midi=args.keep_tuned_midi,
            balance=args.balance,
            balance_mode=args.balance_mode,
        )
    except (FileNotFoundError, RenderError) as e:
        print(f"\nError: {e}", file=sys.stderr)
        return 1

    if args.balance:
        print(f"\nRendered: {args.output} (balanced, mode={args.balance_mode})")
    else:
        print(f"\nRendered: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
