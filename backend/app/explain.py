"""Turn a Z3 solution into human-readable reasoning.

Explanations are derived only from (a) the chords Z3 chose and (b) which
encoded rules those chords satisfy. Nothing here is free-form text generation.
"""

from __future__ import annotations

from . import music_theory as mt
from . import rules as R
from .solver import Solution, SoftRule


def _flat_melody(measures: list[list[str]]) -> list[str]:
    return [note for measure in measures for note in measure]


def classify_note(flat: list[str], i: int, in_chord: bool) -> str:
    """Label a melody note relative to its chord and its melodic neighbours."""
    if in_chord:
        return "chord tone"
    cur = mt.diatonic_position(flat[i])
    prev = mt.diatonic_position(flat[i - 1]) if i > 0 else None
    nxt = mt.diatonic_position(flat[i + 1]) if i + 1 < len(flat) else None
    if prev is not None and nxt is not None:
        # passing tone: step in and step out in the same direction, e.g. E F G
        if abs(cur - prev) == 1 and abs(nxt - cur) == 1 and (cur - prev) == (nxt - cur):
            return "passing tone"
        # neighbor tone: step away and come right back, e.g. E F E
        if abs(cur - prev) == 1 and nxt == prev:
            return "neighbor tone"
    return "non-chord tone"


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


# One explanation per measure: what each beat is doing, melody-fit points, which
# phrase/progression rules fired, the next-best chord, and a short summary.
def explain(
    measures: list[list[str]],
    solution: Solution,
    alternatives: list[tuple[int, int] | None],
) -> list[dict]:
    # melody as one list of 16 notes, so we can look at neighbors across bar lines
    flat = _flat_melody(measures)
    satisfied_ids = {r.id for r in solution.satisfied}
    # group every evaluated rule by the measure it belongs to
    by_measure: dict[int, list[SoftRule]] = {}
    for r in solution.satisfied + solution.violated:
        by_measure.setdefault(r.measure, []).append(r)

    out: list[dict] = []
    for m, chord_idx in enumerate(solution.chord_indices):
        chord = mt.CHORDS[chord_idx]
        measure_no = m + 1
        # beat by beat: is the note in the chord, how much it's worth, and its role
        beats = []
        earned = possible = 0
        for b, note in enumerate(measures[m], start=1):
            i = m * mt.BEATS_PER_MEASURE + (b - 1)
            in_chord = chord.contains(note[0])
            weight = R.BEAT_WEIGHTS[b]
            possible += weight
            earned += weight if in_chord else 0
            prev_note = flat[i - 1] if i > 0 else None
            next_note = flat[i + 1] if i + 1 < len(flat) else None
            beats.append(
                {
                    "beat": b,
                    "note": note,
                    "beat_strength": "strong" if b in (1, 3) else "weak",
                    "weight": weight,
                    "in_chord": in_chord,
                    "role": classify_note(flat, i, in_chord),
                    "prev_note": prev_note,
                    "next_note": next_note,
                }
            )

        # Melody-fit rules are already covered by the beat table, so only list the
        # progression and phrase rules here. Missed progressions are left out on purpose,
        # most of them are false in any answer so listing them would just be noise.
        rules_here = by_measure.get(measure_no, [])
        applied = [
            {"id": r.id, "description": r.description, "weight": r.weight}
            for r in rules_here
            if r.kind in ("progression", "start", "end") and r.id in satisfied_ids
        ]
        missed = [
            {"id": r.id, "description": r.description, "weight": r.weight}
            for r in rules_here
            if r.kind in ("start", "end", "avoid_dim") and r.id not in satisfied_ids
        ]

        # next-best chord from the re-solve in best_alternatives(), and how far behind it is
        alt = alternatives[m]
        alternative = None
        if alt is not None:
            alt_chord = mt.CHORDS[alt[0]]
            alternative = {
                "roman": alt_chord.roman,
                "name": alt_chord.name,
                "total_score": alt[1],
                "score_difference": solution.score - alt[1],
            }

        out.append(
            {
                "measure": measure_no,
                "melody_points": {"earned": earned, "possible": possible},
                "beats": beats,
                "rules_applied": applied,
                "rules_missed": missed,
                "alternative": alternative,
                "summary": _summary(measure_no, chord, beats, earned, possible, applied, missed, alternative),
            }
        )
    return out


# Turns the facts above into a few sentences. It's fixed templates filled in with
# the data, nothing is generated.
def _summary(measure_no, chord, beats, earned, possible, applied, missed, alternative) -> str:
    parts = []
    strong = [f"{b['note'][0]} (beat {b['beat']})" for b in beats if b["in_chord"]
              and b["beat_strength"] == "strong"]
    weak = [f"{b['note'][0]} (beat {b['beat']})" for b in beats if b["in_chord"]
            and b["beat_strength"] == "weak"]
    head = f"Measure {measure_no}: {chord.name} ({chord.roman}, {chord.quality}, {chord.function} function)."
    parts.append(head)
    if strong:
        parts.append(
            f"It supports the strong-beat note{'s' if len(strong) > 1 else ''} {_join(strong)}.")
    else:
        parts.append(
            "None of the strong-beat notes are in this chord, so the choice is driven by other rules.")
    if weak:
        parts.append(f"It also contains {_join(weak)}.")
    parts.append(f"Melody fit: {earned} of {possible} beat-weighted points.")

    for b in beats:
        if b["in_chord"]:
            continue
        where = f"{b['note'][0]} on beat {b['beat']}"
        if b["role"] == "passing tone":
            parts.append(
                f"{where} is a passing tone between {b['prev_note'][0]} and {b['next_note'][0]}, so it does not need to be in the chord.")
        elif b["role"] == "neighbor tone":
            parts.append(
                f"{where} is a neighbor tone that steps away from {b['prev_note'][0]} and back, so it does not need to be in the chord.")
        elif b["beat_strength"] == "weak":
            parts.append(
                f"{where} is a non-chord tone on a weak beat, which costs only {b['weight']} point.")
        else:
            parts.append(
                f"{where} is a non-chord tone on a strong beat (cost {b['weight']} points), accepted because no other chord scores higher overall.")

    for r in applied:
        parts.append(f"Rule satisfied (+{r['weight']}): {r['description']}.")
    for r in missed:
        parts.append(
            f"Rule not satisfied (-{r['weight']}): {r['description']}.")

    if alternative is not None:
        diff = alternative["score_difference"]
        if diff == 0:
            parts.append(
                f"{alternative['name']} ({alternative['roman']}) would score the same overall; "
                f"{chord.name} was kept by the tie-breaker that prefers the primary chords I, IV and V."
                if chord.roman in R.PRIMARY_CHORDS and alternative["roman"] not in R.PRIMARY_CHORDS
                else f"{alternative['name']} ({alternative['roman']}) would score the same overall, so both are equally valid here."
            )
        else:
            parts.append(
                f"Best alternative: {alternative['name']} ({alternative['roman']}), "
                f"{diff} point{'s' if diff != 1 else ''} lower overall."
            )
    return " ".join(parts)
