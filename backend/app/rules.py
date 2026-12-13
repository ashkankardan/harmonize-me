"""Harmonization rules (the knowledge the solver reasons with).

Hard rules are always enforced. Soft rules carry a weight; Z3 maximizes the
total weight of satisfied soft rules.
"""

from __future__ import annotations

from dataclasses import dataclass

# Beat importance: strong beats (1 and 3) count more than weak beats (2 and 4).
# Beat 1 is the downbeat, so it is the strongest.
BEAT_WEIGHTS: dict[int, int] = {1: 4, 2: 1, 3: 3, 4: 1}

BEAT_LABELS: dict[int, str] = {
    1: "strong beat (downbeat)",
    2: "weak beat",
    3: "strong beat",
    4: "weak beat",
}


# A chord move from one measure to the next, and how much we reward it.
@dataclass(frozen=True)
class ProgressionPreference:
    from_roman: str
    to_roman: str
    weight: int
    description: str


# Simple, common progressions in a major key.
PROGRESSION_PREFERENCES: tuple[ProgressionPreference, ...] = (
    ProgressionPreference("V", "I", 3, "Dominant resolves to tonic (authentic motion)"),
    ProgressionPreference("IV", "V", 2, "Subdominant moves to dominant"),
    ProgressionPreference("ii", "V", 2, "Supertonic moves to dominant"),
    ProgressionPreference("IV", "I", 1, "Subdominant returns to tonic (plagal motion)"),
    ProgressionPreference("I", "IV", 1, "Tonic moves to subdominant"),
    ProgressionPreference("I", "V", 1, "Tonic moves to dominant"),
    ProgressionPreference("vi", "IV", 1, "Submediant moves to subdominant"),
    ProgressionPreference("vi", "ii", 1, "Submediant moves to supertonic"),
    ProgressionPreference("vii°", "I", 1, "Leading-tone chord resolves to tonic"),
)

# Phrase-level preferences.
START_ON_TONIC_WEIGHT = 2  # first measure is I
END_ON_STABLE_WEIGHT = 3  # last measure is I (authentic cadence) or V (half cadence)
AVOID_DIMINISHED_WEIGHT = 1  # vii° is unstable; use it only when the melody really wants it

# Tie-breaker (second, lower-priority objective): prefer the primary chords I, IV, V.
PRIMARY_CHORDS: tuple[str, ...] = ("I", "IV", "V")

# Final deterministic tie-breaker: a fixed preference order over all seven chords
# (most common first). Only matters when everything else is exactly tied.
STABLE_ORDER: tuple[str, ...] = ("I", "V", "IV", "vi", "ii", "iii", "vii°")
