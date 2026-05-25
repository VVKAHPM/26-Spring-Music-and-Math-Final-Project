"""Render a retuned MIDI file to WAV via FluidSynth.

FluidSynth must be installed and available on PATH. On macOS:
    brew install fluid-synth

A SoundFont (.sf2) is required. Suggested free harpsichord SoundFonts:
  - Sonatina Symphonic Orchestra (general)
  - Salamander Grand (piano, fallback)
  - Search "harpsichord sf2" for Baroque-style alternatives
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import mido

from ..tuning import Tuning
from .balance import balance_wav
from .retune import retune_midi


class RenderError(RuntimeError):
    """Raised when FluidSynth rendering fails."""


def _check_fluidsynth() -> str:
    path = shutil.which("fluidsynth")
    if path is None:
        raise RenderError(
            "fluidsynth executable not found. Install it (e.g. `brew install fluid-synth`) "
            "and ensure it is on your PATH."
        )
    return path


def render_audio(
    midi_path: str | Path,
    tuning: Tuning,
    soundfont_path: str | Path,
    output_path: str | Path,
    a4_hz: float = 440.0,
    sample_rate: int = 44100,
    gain: float = 0.7,
    instrument_program: int = 6,
    keep_tuned_midi: str | Path | None = None,
    balance: bool = False,
    balance_mode: str = "mix",
) -> Path:
    """Render a MIDI file with custom tuning to a WAV file.

    Parameters
    ----------
    midi_path
        Source MIDI file.
    tuning
        Tuning to apply.
    soundfont_path
        Path to a .sf2 SoundFont.
    output_path
        Destination .wav file.
    a4_hz
        A4 reference frequency. 415 for historical Cammerton, 440 for modern.
    sample_rate, gain
        FluidSynth render settings.
    instrument_program
        GM program number for the harpsichord (or other) sound.
    keep_tuned_midi
        If given, the intermediate retuned MIDI is saved here. Useful for
        debugging or for loading into another synth/DAW.
    balance
        If True, post-process the rendered WAV so both channels carry the
        same signal. Workaround for SoundFonts with broken sample-zone
        panning; see src/audio/balance.py.
    balance_mode
        How to collapse stereo to mono before duplicating: 'mix' (L+R)/2,
        'left' (use L), or 'right' (use R). 'left' avoids the comb-filter
        muddiness that 'mix' can introduce when L and R differ in phase.
    """
    midi_path = Path(midi_path)
    soundfont_path = Path(soundfont_path)
    output_path = Path(output_path)

    if not midi_path.exists():
        raise FileNotFoundError(f"MIDI file not found: {midi_path}")
    if not soundfont_path.exists():
        raise FileNotFoundError(f"SoundFont not found: {soundfont_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fluidsynth = _check_fluidsynth()

    source_midi = mido.MidiFile(str(midi_path))
    tuned = retune_midi(source_midi, tuning, a4_hz=a4_hz, instrument_program=instrument_program)

    if keep_tuned_midi is not None:
        keep_path = Path(keep_tuned_midi)
        keep_path.parent.mkdir(parents=True, exist_ok=True)
        tuned.save(str(keep_path))
        tmp_midi_path = keep_path
        cleanup_tmp = False
    else:
        tmp = tempfile.NamedTemporaryFile(suffix=".mid", delete=False)
        tmp.close()
        tmp_midi_path = Path(tmp.name)
        tuned.save(str(tmp_midi_path))
        cleanup_tmp = True

    cmd = [
        fluidsynth,
        "-ni",
        "-g", f"{gain:.3f}",
        "-r", str(sample_rate),
        "-F", str(output_path),
        str(soundfont_path),
        str(tmp_midi_path),
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
    finally:
        if cleanup_tmp:
            tmp_midi_path.unlink(missing_ok=True)

    if result.returncode != 0:
        raise RenderError(
            f"FluidSynth failed (exit {result.returncode}):\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )

    if not output_path.exists():
        raise RenderError(f"FluidSynth reported success but no output at {output_path}")

    if balance:
        balance_wav(output_path, output_path, mode=balance_mode)

    return output_path
