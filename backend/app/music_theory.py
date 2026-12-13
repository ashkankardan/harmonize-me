"""Music theory knowledge base for Harmonize Me.

Everything the reasoner knows about notes, scales and chords is defined here
explicitly. No external music library is used: chords are *derived* from the
scale by stacking thirds, and chord quality is *derived* from interval sizes.
"""

from __future__ import annotations

from dataclasses import dataclass

KEY_NAME = "C major"

# The C major scale as letter names, tonic first.
SCALE: tuple[str, ...] = ("C", "D", "E", "F", "G", "A", "B")

# Semitones above C for each scale letter (the major-scale step pattern W W H W W W H).
SEMITONES: dict[str, int] = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# Melody input range (inclusive), expressed as scientific pitch names.
MIN_NOTE = "C4"
MAX_NOTE = "C6"

# Melody shape is fixed: 4 measures of 4 quarter notes (16 notes total).
MEASURES = 4
BEATS_PER_MEASURE = 4

ROMAN_NUMERALS: tuple[str, ...] = ("I", "ii", "iii", "IV", "V", "vi", "vii°")

# Harmonic function of each scale degree (index 0 = degree 1).
FUNCTIONS: tuple[str, ...] = (
    "tonic",
    "subdominant",
    "tonic",
    "subdominant",
    "dominant",
    "tonic",
    "dominant",
)


@dataclass(frozen=True)
class Chord:
    index: int  # 0..6, scale degree minus one
    roman: str  # e.g. "IV"
    name: str  # e.g. "F", "Dm", "Bdim"
    quality: str  # "major" | "minor" | "diminished"
    notes: tuple[str, str, str]  # root, third, fifth as letters
    function: str  # "tonic" | "subdominant" | "dominant"

    # Only the letter matters here (E4 and E5 are both "E"), octave doesn't change harmony.
    def contains(self, letter: str) -> bool:
        return letter in self.notes

    def voicing(self) -> list[str]:
        """Close-position voicing for playback: root in octave 3, bass an octave lower."""
        root, third, fifth = self.notes
        octave = 3
        pitches: list[str] = []
        prev = -1
        for letter in (root, third, fifth):
            midi = (octave + 1) * 12 + SEMITONES[letter]
            # bump up an octave if needed so each note sits above the previous one
            while midi <= prev:
                midi += 12
            pitches.append(midi_to_name(midi))
            prev = midi
        bass = midi_to_name((2 + 1) * 12 + SEMITONES[root])
        return [bass, *pitches]


def interval_semitones(lower: str, upper: str) -> int:
    """Ascending interval in semitones from one letter to the next (0..11)."""
    return (SEMITONES[upper] - SEMITONES[lower]) % 12


# Quality comes from the two stacked thirds:
# 4+3 semitones = major, 3+4 = minor, 3+3 = diminished.
def chord_quality(root: str, third: str, fifth: str) -> str:
    lower_third = interval_semitones(root, third)
    upper_third = interval_semitones(third, fifth)
    if (lower_third, upper_third) == (4, 3):
        return "major"
    if (lower_third, upper_third) == (3, 4):
        return "minor"
    if (lower_third, upper_third) == (3, 3):
        return "diminished"
    raise ValueError(f"Unsupported triad {root}-{third}-{fifth}")


_SUFFIX = {"major": "", "minor": "m", "diminished": "dim"}


def build_diatonic_triads() -> tuple[Chord, ...]:
    """Build the seven diatonic triads by stacking scale thirds on each degree."""
    chords = []
    for i in range(7):
        # root, then skip a scale note for the third, skip another for the fifth (C -> E -> G)
        root, third, fifth = SCALE[i], SCALE[(i + 2) % 7], SCALE[(i + 4) % 7]
        quality = chord_quality(root, third, fifth)
        chords.append(
            Chord(
                index=i,
                roman=ROMAN_NUMERALS[i],
                name=root + _SUFFIX[quality],
                quality=quality,
                notes=(root, third, fifth),
                function=FUNCTIONS[i],
            )
        )
    return tuple(chords)


# The 7 chords the solver can pick from: C, Dm, Em, F, G, Am, Bdim (I to vii°).
# Index 0..6 is what the solver uses for x[measure][chord].
CHORDS: tuple[Chord, ...] = build_diatonic_triads()
CHORD_BY_ROMAN: dict[str, Chord] = {c.roman: c for c in CHORDS}


# ---------------------------------------------------------------- note helpers


def parse_note(note: str) -> tuple[str, int]:
    """Parse 'E4' -> ('E', 4). Raises ValueError for anything outside the key or range."""
    if not isinstance(note, str):
        raise ValueError(f"Invalid note {note!r}.")
    if "#" in note or (len(note) == 3 and note[1] == "b"):
        raise ValueError(f"Note '{note}' is not in {KEY_NAME} (no sharps or flats).")
    if len(note) != 2:
        raise ValueError(f"Invalid note '{note}'. Use a letter A-G and an octave, e.g. 'E4'.")
    letter, octave_char = note[0].upper(), note[1]
    if letter not in SEMITONES:
        raise ValueError(f"Note '{note}' is not in {KEY_NAME}.")
    if not octave_char.isdigit():
        raise ValueError(f"Invalid octave in note '{note}'.")
    octave = int(octave_char)
    midi = note_to_midi(letter + str(octave))
    if not note_to_midi(MIN_NOTE) <= midi <= note_to_midi(MAX_NOTE):
        raise ValueError(f"Note '{note}' is outside the range {MIN_NOTE}-{MAX_NOTE}.")
    return letter, octave


# MIDI number (C4 = 60). Used for the range check and for building playback voicings.
def note_to_midi(note: str) -> int:
    return (int(note[1]) + 1) * 12 + SEMITONES[note[0].upper()]


# Only used to turn MIDI numbers back into note names for Tone.js.
_SHARP_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def midi_to_name(midi: int) -> str:
    return f"{_SHARP_NAMES[midi % 12]}{midi // 12 - 1}"


def diatonic_position(note: str) -> int:
    """Position on the staff (letter steps), used to measure melodic steps and leaps."""
    letter, octave = note[0].upper(), int(note[1])
    return octave * 7 + SCALE.index(letter)


def input_range() -> list[str]:
    """All selectable melody notes from MIN_NOTE to MAX_NOTE, low to high."""
    lo, hi = diatonic_position(MIN_NOTE), diatonic_position(MAX_NOTE)
    return [f"{SCALE[p % 7]}{p // 7}" for p in range(lo, hi + 1)]
