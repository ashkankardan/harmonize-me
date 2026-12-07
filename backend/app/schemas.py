"""Request/response models (FastAPI + Pydantic v2)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class HarmonizeRequest(BaseModel):
    # 4 measures x 4 quarter notes, e.g. [["E4","E4","F4","G4"], ...]
    measures: list[list[str]] = Field(..., min_length=4, max_length=4)


class ChordOut(BaseModel):
    measure: int
    roman: str
    name: str
    quality: Literal["major", "minor", "diminished"]
    function: Literal["tonic", "subdominant", "dominant"]
    notes: list[str]  # letters, root first, e.g. ["C","E","G"]
    voicing: list[str]  # playback pitches, e.g. ["C2","C3","E3","G3"]


class BeatOut(BaseModel):
    beat: int
    note: str
    beat_strength: Literal["strong", "weak"]
    weight: int
    in_chord: bool
    role: Literal["chord tone", "passing tone", "neighbor tone", "non-chord tone"]
    prev_note: str | None
    next_note: str | None


class RuleRef(BaseModel):
    id: str
    description: str
    weight: int


class AlternativeOut(BaseModel):
    roman: str
    name: str
    total_score: int
    score_difference: int


class MelodyPoints(BaseModel):
    earned: int
    possible: int


class MeasureExplanation(BaseModel):
    measure: int
    melody_points: MelodyPoints
    beats: list[BeatOut]
    rules_applied: list[RuleRef]
    rules_missed: list[RuleRef]
    alternative: AlternativeOut | None
    summary: str


class TraceRule(BaseModel):
    id: str
    kind: Literal["melody", "progression", "start", "end", "avoid_dim"]
    description: str
    weight: int
    satisfied: bool
    measure: int


class SolverStats(BaseModel):
    boolean_variables: int
    hard_constraints: int
    soft_constraints: int
    solve_ms: float


class HarmonizeResponse(BaseModel):
    key: str
    melody: list[list[str]]
    chords: list[ChordOut]
    total_score: int
    explanations: list[MeasureExplanation]
    trace: list[TraceRule]
    stats: SolverStats


class ExampleOut(BaseModel):
    id: str
    title: str
    description: str
    measures: list[list[str]]
