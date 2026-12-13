"""Z3 encoding of the harmonization problem.

Propositional encoding: one Boolean variable x[m][c] per (measure, chord),
meaning "measure m is harmonized with chord c".

Hard constraints : exactly one chord per measure (pseudo-Boolean equality).
Soft constraints : weighted melody-fit, progression and phrase rules.
Objective        : maximize total satisfied weight (Z3 Optimize / MaxSAT),
                   then, as a lower-priority tie-breaker, prefer I, IV, V.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import z3

from . import music_theory as mt
from . import rules as R


# Each soft rule keeps its Z3 formula plus some metadata, so after solving we can
# check it against the model and use it in the explanations / rule trace.
@dataclass(eq=False)
class SoftRule:
    id: str
    kind: str  # "melody" | "progression" | "start" | "end" | "avoid_dim"
    weight: int
    description: str
    formula: z3.BoolRef
    measure: int  # 1-based measure the rule is "about" (the later measure for progressions)
    beat: int | None = None
    note: str | None = None
    from_roman: str | None = None
    to_roman: str | None = None


@dataclass
class Encoding:
    optimizer: z3.Optimize
    x: list[list[z3.BoolRef]]  # x[m][c] is true when measure m uses chord c (both 0-based)
    rules: list[SoftRule] = field(default_factory=list)


def validate_melody(measures: list[list[str]]) -> list[list[str]]:
    """Return a normalized melody (upper-case letters) or raise ValueError."""
    if len(measures) != mt.MEASURES:
        raise ValueError(f"Melody must have exactly {mt.MEASURES} measures.")
    normalized: list[list[str]] = []
    for i, measure in enumerate(measures, start=1):
        if len(measure) != mt.BEATS_PER_MEASURE:
            raise ValueError(f"Measure {i} must have exactly {mt.BEATS_PER_MEASURE} notes.")
        row = []
        for note in measure:
            letter, octave = mt.parse_note(note)
            row.append(f"{letter}{octave}")
        normalized.append(row)
    return normalized


def build_encoding(
    measures: list[list[str]],
    exclude: tuple[int, int] | None = None,
) -> Encoding:
    """Build the Z3 problem. `exclude=(measure_idx, chord_idx)` forbids one choice (0-based).

    A fresh z3.Context per call keeps solving thread-safe (FastAPI runs sync
    endpoints in a thread pool) and makes results independent of earlier calls.
    """
    ctx = z3.Context()
    opt = z3.Optimize(ctx=ctx)
    x = [[z3.Bool(f"m{m + 1}_{c.roman}", ctx=ctx) for c in mt.CHORDS] for m in range(mt.MEASURES)]
    enc = Encoding(optimizer=opt, x=x)

    # ---- hard constraints: exactly one diatonic triad per measure
    # PbEq = pseudo-Boolean equality: the number of true variables in x[m] must be exactly 1
    for m in range(mt.MEASURES):
        opt.add(z3.PbEq([(v, 1) for v in x[m]], 1))

    # only used by best_alternatives(): forbid the chord we already picked for one measure
    if exclude is not None:
        em, ec = exclude
        opt.add(z3.Not(x[em][ec]))

    # All scored rules go through here so we keep our own list of them for the explanations.
    # They share id="harmony", which is the main objective Z3 optimizes first.
    def soft(rule: SoftRule) -> None:
        enc.rules.append(rule)
        opt.add_soft(rule.formula, rule.weight, id="harmony")

    # ---- soft: chord should contain the melody note, weighted by beat strength
    # 16 rules (one per note). The formula is "one of the chords that has this note is picked".
    # Missing a note on beat 1 costs 4 points but only 1 on a weak beat, which is what
    # lets passing tones and other non-chord tones through.
    for m, measure in enumerate(measures):
        for b, note in enumerate(measure, start=1):
            letter = note[0]
            containing = [x[m][c.index] for c in mt.CHORDS if c.contains(letter)]
            soft(
                SoftRule(
                    id=f"melody_m{m + 1}_b{b}",
                    kind="melody",
                    weight=R.BEAT_WEIGHTS[b],
                    description=(
                        f"Measure {m + 1}, beat {b} ({R.BEAT_LABELS[b]}): "
                        f"chord should contain {letter}"
                    ),
                    formula=z3.Or(containing),
                    measure=m + 1,
                    beat=b,
                    note=note,
                )
            )

    # ---- soft: progression preferences between consecutive measures
    # 9 preferences x 3 transitions (1->2, 2->3, 3->4) = 27 rules
    for m in range(mt.MEASURES - 1):
        for p in R.PROGRESSION_PREFERENCES:
            a = mt.CHORD_BY_ROMAN[p.from_roman].index
            b = mt.CHORD_BY_ROMAN[p.to_roman].index
            soft(
                SoftRule(
                    id=f"prog_m{m + 1}_{p.from_roman}_{p.to_roman}",
                    kind="progression",
                    weight=p.weight,
                    description=f"{p.from_roman} → {p.to_roman}: {p.description}",
                    formula=z3.And(x[m][a], x[m + 1][b]),
                    measure=m + 2,
                    from_roman=p.from_roman,
                    to_roman=p.to_roman,
                )
            )

    # ---- soft: phrase-level rules (start on I, end on I or V, avoid vii° in every measure)
    tonic = mt.CHORD_BY_ROMAN["I"].index
    dominant = mt.CHORD_BY_ROMAN["V"].index
    dim = mt.CHORD_BY_ROMAN["vii°"].index
    last = mt.MEASURES - 1
    soft(
        SoftRule(
            id="start_on_tonic",
            kind="start",
            weight=R.START_ON_TONIC_WEIGHT,
            description="Phrase starts on the tonic chord (I)",
            formula=x[0][tonic],
            measure=1,
        )
    )
    soft(
        SoftRule(
            id="end_on_stable",
            kind="end",
            weight=R.END_ON_STABLE_WEIGHT,
            description="Phrase ends on I (authentic cadence) or V (half cadence)",
            formula=z3.Or(x[last][tonic], x[last][dominant]),
            measure=mt.MEASURES,
        )
    )
    for m in range(mt.MEASURES):
        soft(
            SoftRule(
                id=f"avoid_dim_m{m + 1}",
                kind="avoid_dim",
                weight=R.AVOID_DIMINISHED_WEIGHT,
                description="Avoid the unstable diminished chord (vii°)",
                formula=z3.Not(x[m][dim]),
                measure=m + 1,
            )
        )

    # ---- tie-breaker 1 (second objective): prefer primary chords I, IV, V
    primary = [mt.CHORD_BY_ROMAN[r].index for r in R.PRIMARY_CHORDS]
    for m in range(mt.MEASURES):
        opt.add_soft(z3.Or([x[m][c] for c in primary]), 1, id="primary_chords")

    # ---- tie-breaker 2 (third objective): a fixed total order so the optimum is unique.
    # Weight = rank_value * 8**(MEASURES-1-m); rank values are 1..7 and 8 > 7, so this
    # compares measure 1 first, then measure 2, etc. Same input -> same output, always.
    for m in range(mt.MEASURES):
        place = 8 ** (mt.MEASURES - 1 - m)
        for rank, roman in enumerate(R.STABLE_ORDER):
            value = len(R.STABLE_ORDER) - rank  # 7 for the most preferred chord
            opt.add_soft(x[m][mt.CHORD_BY_ROMAN[roman].index], value * place, id="stable_order")

    return enc


@dataclass
class Solution:
    chord_indices: list[int]  # one per measure, 0..6
    score: int
    satisfied: list[SoftRule]
    violated: list[SoftRule]


# Solve once and read the answer back: the chord picked in each measure, plus which
# soft rules hold in that model (that's where the score comes from).
def solve(measures: list[list[str]], exclude: tuple[int, int] | None = None) -> Solution | None:
    enc = build_encoding(measures, exclude)
    # check() on an Optimize runs the weighted MaxSAT search, not just a plain SAT check
    if enc.optimizer.check() != z3.sat:
        return None
    model = enc.optimizer.model()
    # read off the one true variable per measure
    chord_indices = []
    for m in range(mt.MEASURES):
        chosen = [c for c in range(len(mt.CHORDS)) if z3.is_true(model.eval(enc.x[m][c], model_completion=True))]
        assert len(chosen) == 1, "hard constraint violated: exactly one chord per measure"
        chord_indices.append(chosen[0])
    # evaluate every scored rule against the model to split them into satisfied / violated
    satisfied, violated = [], []
    for rule in enc.rules:
        (satisfied if z3.is_true(model.eval(rule.formula, model_completion=True)) else violated).append(rule)
    return Solution(
        chord_indices=chord_indices,
        score=sum(r.weight for r in satisfied),
        satisfied=satisfied,
        violated=violated,
    )


def best_alternatives(measures: list[list[str]], best: Solution) -> list[tuple[int, int] | None]:
    """For each measure, re-solve with the chosen chord forbidden.

    Returns (alternative_chord_index, alternative_total_score) per measure.
    """
    out: list[tuple[int, int] | None] = []
    for m, chosen in enumerate(best.chord_indices):
        alt = solve(measures, exclude=(m, chosen))
        out.append(None if alt is None else (alt.chord_indices[m], alt.score))
    return out
