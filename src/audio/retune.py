"""Apply a Tuning to a MIDI file via per-pitch-class channel and pitch bend.

Strategy
--------
MIDI's pitch wheel is per-channel: a single bend value applies to every note
sounding on that channel. To realize a 12-tone unequal temperament, each
pitch class is routed to its own MIDI channel (0..11), with a one-shot
pitch-bend message at the start setting that channel's offset from equal
temperament.

This means the retuned MIDI will use channels 0-11 regardless of how the
input is organised. The original `program_change` messages are discarded;
the caller specifies a single instrument that is applied to all 12 channels.
For Bach's WTC (single keyboard) this is the right assumption.

Channel 9 is the General MIDI percussion channel. Routing pitched notes
there usually produces drum sounds in GM-compatible synthesisers. The
default channel mapping skips channel 9 by remapping pitch class 9 (A)
to channel 12 instead.
"""

from __future__ import annotations

import math
from typing import Sequence

import mido

from ..tuning import Tuning


DEFAULT_BEND_RANGE_SEMITONES = 4
DEFAULT_INSTRUMENT_PROGRAM = 6


def _default_channel_map() -> list[int]:
    """Skip GM channel 9 (percussion) by sending pitch class A to channel 12."""
    return [0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 10, 11]


def _cents_to_bend(cents_offset: float, bend_range_cents: float) -> int:
    """Convert a cent offset to a signed mido pitchwheel value."""
    if bend_range_cents <= 0:
        raise ValueError("bend_range_cents must be positive")
    raw = round(cents_offset / bend_range_cents * 8192.0)
    return max(-8192, min(8191, int(raw)))


def _emit_bend_range_rpn(channel: int, semitones: int) -> list[mido.Message]:
    """RPN sequence to set channel pitch-bend sensitivity to N semitones."""
    return [
        mido.Message("control_change", channel=channel, control=101, value=0, time=0),
        mido.Message("control_change", channel=channel, control=100, value=0, time=0),
        mido.Message("control_change", channel=channel, control=6,   value=semitones, time=0),
        mido.Message("control_change", channel=channel, control=38,  value=0, time=0),
        mido.Message("control_change", channel=channel, control=101, value=127, time=0),
        mido.Message("control_change", channel=channel, control=100, value=127, time=0),
    ]


def retune_midi(
    midi: mido.MidiFile,
    tuning: Tuning,
    a4_hz: float = 440.0,
    instrument_program: int = DEFAULT_INSTRUMENT_PROGRAM,
    bend_range_semitones: int = DEFAULT_BEND_RANGE_SEMITONES,
    channel_map: Sequence[int] | None = None,
) -> mido.MidiFile:
    """Produce a new MidiFile whose notes play under the given Tuning.

    Parameters
    ----------
    midi
        Source MidiFile (typically a Bach WTC piece).
    tuning
        12-tone tuning to apply.
    a4_hz
        Absolute pitch anchor. Bach's keyboard music is historically A4=415
        (Cammerton); A4=440 is the modern default. The deviation from 440 is
        absorbed as a global pitch-bend offset.
    instrument_program
        General MIDI program number applied to all 12 channels. Default 6
        is Harpsichord; use 0 for piano.
    bend_range_semitones
        Channel pitch-bend sensitivity to request (via RPN). Default 4 leaves
        comfortable headroom for tuning offsets plus the A4=415 shift
        (~101 cents below 440).
    channel_map
        Mapping pitch_class -> MIDI channel. Defaults to a 12-channel layout
        that skips channel 9 (GM percussion).
    """
    if not (0 <= instrument_program <= 127):
        raise ValueError(f"instrument_program out of range: {instrument_program}")

    cmap = list(channel_map) if channel_map is not None else _default_channel_map()
    if len(cmap) != 12 or len(set(cmap)) != 12:
        raise ValueError(f"channel_map must list 12 distinct MIDI channels, got {cmap}")
    if any(ch < 0 or ch > 15 for ch in cmap):
        raise ValueError(f"channel_map values must be in 0..15, got {cmap}")

    bend_range_cents = bend_range_semitones * 100.0
    global_offset = 1200.0 * math.log2(a4_hz / 440.0)

    out = mido.MidiFile(type=midi.type if midi.type != 0 else 1, ticks_per_beat=midi.ticks_per_beat)

    setup = mido.MidiTrack()
    for pc in range(12):
        ch = cmap[pc]
        setup.extend(_emit_bend_range_rpn(ch, bend_range_semitones))
        setup.append(mido.Message("program_change", channel=ch, program=instrument_program, time=0))
        # Force channel master volume to GM default (100) and expression to
        # full. The source MIDI's per-track CC7/CC11 values do not survive
        # the per-pitch-class channel merge sensibly (last-broadcast wins,
        # so a single low-volume track in the source mutes everything).
        # Pinning to 100 (not 127) avoids over-driving the synth into
        # clipping on top of louder SoundFonts. Per-note dynamics still
        # come through via velocity.
        setup.append(mido.Message("control_change", channel=ch, control=7, value=100, time=0))
        setup.append(mido.Message("control_change", channel=ch, control=11, value=127, time=0))
        offset = tuning.offset_from_equal(pc) + global_offset
        bend = _cents_to_bend(offset, bend_range_cents)
        setup.append(mido.Message("pitchwheel", channel=ch, pitch=bend, time=0))
    out.tracks.append(setup)

    for track in midi.tracks:
        new_track = mido.MidiTrack()
        for msg in track:
            if msg.type in ("note_on", "note_off", "polytouch"):
                new_track.append(msg.copy(channel=cmap[msg.note % 12]))
            elif msg.type == "control_change":
                if msg.control in (7, 11):
                    # Volume and Expression are pinned to 127 in the setup
                    # track; per-source-channel values conflict in the
                    # pitch-class layout. Drop them but preserve timing.
                    if msg.time > 0:
                        new_track.append(mido.MetaMessage("text", text=f"(CC{msg.control} dropped)", time=msg.time))
                    continue
                # Broadcast other CCs (sustain, reverb, modulation, ...) to all 12 channels.
                new_track.append(msg.copy(channel=cmap[0], time=msg.time))
                for pc in range(1, 12):
                    new_track.append(msg.copy(channel=cmap[pc], time=0))
            elif msg.type == "aftertouch":
                new_track.append(msg.copy(channel=cmap[0], time=msg.time))
                for pc in range(1, 12):
                    new_track.append(msg.copy(channel=cmap[pc], time=0))
            elif msg.type in ("program_change", "pitchwheel"):
                if msg.time > 0:
                    new_track.append(mido.MetaMessage("text", text="(dropped)", time=msg.time))
                continue
            else:
                new_track.append(msg)
        if new_track:
            out.tracks.append(new_track)

    return out
