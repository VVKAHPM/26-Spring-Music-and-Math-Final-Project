"""Post-process a stereo WAV by collapsing it to a single mono signal and
duplicating that into both channels.

Workaround for SoundFonts (notably Cembalo_Mietke.sf2 in this project) whose
instrument-zone pan data is broken: stereo sample pairs both come out almost
entirely on the left channel even when the MIDI pan CC says centre. The fix
discards any real stereo information from the source but guarantees that the
result plays at equal level through both channels.

For a research project on tuning (where the cent values are the science and
harpsichord stereo image is incidental), this trade-off is fine.

Three collapse modes are offered. They differ when the input's L and R are
not identical:
  mix   - mono = (L + R) / 2.  Loudest, but vulnerable to comb filtering when
          L and R have small phase/timing differences (e.g. when one channel
          is a slightly delayed/different mic position of the same source).
          Notes can sound "muddy" if combs land on prominent partials.
  left  - mono = L.  No phase artefacts. Best when one channel is broken or
          obviously dominant (this project's case).
  right - mono = R.  Symmetric option.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np


BALANCE_MODES = ("mix", "left", "right")


def balance_wav(
    input_path: str | Path,
    output_path: str | Path,
    mode: str = "mix",
) -> Path:
    """Collapse a WAV to mono via the chosen mode, then write it as L=R stereo.

    Only 16-bit PCM is supported (the FluidSynth default). Mono input is
    passed through to both output channels.
    """
    if mode not in BALANCE_MODES:
        raise ValueError(f"mode must be one of {BALANCE_MODES}, got {mode!r}")

    input_path = Path(input_path)
    output_path = Path(output_path)

    with wave.open(str(input_path), "rb") as w:
        sample_width = w.getsampwidth()
        framerate = w.getframerate()
        channels = w.getnchannels()
        n_frames = w.getnframes()
        raw = w.readframes(n_frames)

    if sample_width != 2:
        raise ValueError(
            f"{input_path}: only 16-bit PCM is supported, got {sample_width * 8}-bit"
        )

    arr = np.frombuffer(raw, dtype=np.int16)
    if channels == 2:
        arr = arr.reshape(-1, 2)
        if mode == "mix":
            mono = (arr[:, 0].astype(np.int32) + arr[:, 1].astype(np.int32)) // 2
        elif mode == "left":
            mono = arr[:, 0].astype(np.int32)
        else:
            mono = arr[:, 1].astype(np.int32)
    elif channels == 1:
        mono = arr.astype(np.int32)
    else:
        raise ValueError(f"{input_path}: unsupported channel count {channels}")

    mono16 = np.clip(mono, -32768, 32767).astype(np.int16)
    stereo = np.column_stack([mono16, mono16])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(framerate)
        w.writeframes(stereo.tobytes())

    return output_path
