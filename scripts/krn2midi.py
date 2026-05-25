"""Convert all .krn files in bach-wtc/kern/ to MIDI via music21."""

import sys
import os
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

KERN_DIR = PROJECT_ROOT / "bach-wtc" / "kern"
OUT_DIR = PROJECT_ROOT / "data" / "midi" / "kern"


def strip_repeat_barlines(text: str) -> str:
    """Replace Humdrum repeat barline notations with plain barlines.

    music21's expandRepeats() chokes on some legitimate Humdrum repeat
    syntax (e.g. =17:|!|: for first-ending repeats).  Removing these
    markers is acceptable here because we are converting for audio
    rendering, not for score playback that needs literal repeats.
    """
    # ==:|!  -> == (final double barline with end-repeat)
    text = re.sub(r"==:\|!", r"==", text)
    # =17:|!|:  -> =17 (first ending, then repeat)
    text = re.sub(r"=(\w+):\|!\|:", r"=\1", text)
    # =:|!|:  -> = (first ending, no bar number) — do this after the numbered variant
    text = re.sub(r"=:\|!\|:", r"=", text)
    # =17b:|!  -> =17b (letter-suffixed bar, end-repeat)
    text = re.sub(r"=(\w+):\|!", r"=\1", text)
    # =49!|:  -> =49 (start-repeat)
    text = re.sub(r"=(\w+)!:\|", r"=\1", text)
    text = re.sub(r"=(\w+)!\|:", r"=\1", text)
    # =17:!!:  -> =17 (double repeat)
    text = re.sub(r"=(\w+):!!:", r"=\1", text)
    # =17:|!!:  -> =17
    text = re.sub(r"=(\w+):\|!!:", r"=\1", text)
    # =17:!|:  -> =17
    text = re.sub(r"=(\w+):!\|:", r"=\1", text)
    # =17:|:  -> =17 (plain end-repeat)
    text = re.sub(r"=(\w+):\|:", r"=\1", text)
    return text


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    from music21 import converter

    krn_paths = sorted(KERN_DIR.glob("*.krn"))
    print(f"Found {len(krn_paths)} .krn files in {KERN_DIR}")

    ok = 0
    fail = 0

    for i, krn_path in enumerate(krn_paths):
        stem = krn_path.stem
        midi_path = OUT_DIR / f"{stem}.mid"
        try:
            with open(krn_path) as f:
                raw = f.read()
            cleaned = strip_repeat_barlines(raw)
            # Only touch disk if we actually changed something
            if cleaned != raw:
                tmp_path = OUT_DIR / f".{stem}_clean.krn"
                tmp_path.write_text(cleaned)
                score = converter.parse(str(tmp_path), format="humdrum")
                tmp_path.unlink()
            else:
                score = converter.parse(str(krn_path), format="humdrum")
            score.write("midi", fp=str(midi_path))
            ok += 1
        except Exception as e:
            print(f"  FAIL {stem}: {e}", file=sys.stderr)
            fail += 1
            continue
        if (i + 1) % 20 == 0:
            print(f"  {i + 1}/{len(krn_paths)} ...")

    print(f"Done. {ok} OK, {fail} failed. Files in {OUT_DIR}")


if __name__ == "__main__":
    main()
