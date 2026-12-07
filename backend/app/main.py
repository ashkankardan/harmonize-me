"""FastAPI app for Harmonize Me."""

from __future__ import annotations

import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import music_theory as mt
from . import rules as R
from .examples import EXAMPLES
from .explain import explain
from .schemas import ExampleOut, HarmonizeRequest, HarmonizeResponse
from .solver import best_alternatives, build_encoding, solve, validate_melody

app = FastAPI(title="Harmonize Me API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/knowledge")
def knowledge() -> dict:
    """Expose the encoded knowledge base so the UI can show what the reasoner knows."""
    return {
        "key": mt.KEY_NAME,
        "scale": list(mt.SCALE),
        "input_range": mt.input_range(),
        "measures": mt.MEASURES,
        "beats_per_measure": mt.BEATS_PER_MEASURE,
        "chords": [
            {
                "roman": c.roman,
                "name": c.name,
                "quality": c.quality,
                "function": c.function,
                "notes": list(c.notes),
            }
            for c in mt.CHORDS
        ],
        "beat_weights": {str(k): v for k, v in R.BEAT_WEIGHTS.items()},
        "progressions": [
            {"from": p.from_roman, "to": p.to_roman, "weight": p.weight, "description": p.description}
            for p in R.PROGRESSION_PREFERENCES
        ],
        "phrase_rules": [
            {"id": "start_on_tonic", "description": "Phrase starts on I", "weight": R.START_ON_TONIC_WEIGHT},
            {"id": "end_on_stable", "description": "Phrase ends on I or V", "weight": R.END_ON_STABLE_WEIGHT},
            {"id": "avoid_dim", "description": "Avoid vii° (per measure)", "weight": R.AVOID_DIMINISHED_WEIGHT},
        ],
        "tie_breaker": "Prefer primary chords I, IV, V (lower-priority objective)",
    }


@app.get("/api/examples", response_model=list[ExampleOut])
def examples() -> list[dict]:
    return EXAMPLES


@app.post("/api/harmonize", response_model=HarmonizeResponse)
def harmonize(req: HarmonizeRequest) -> dict:
    try:
        melody = validate_melody(req.measures)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    started = time.perf_counter()
    best = solve(melody)
    if best is None:  # cannot happen with the current rules, but never return a half answer
        raise HTTPException(status_code=500, detail="No harmonization satisfies the hard constraints.")
    alternatives = best_alternatives(melody, best)
    solve_ms = (time.perf_counter() - started) * 1000

    enc = build_encoding(melody)  # only used for stats
    chords = []
    for m, idx in enumerate(best.chord_indices):
        c = mt.CHORDS[idx]
        chords.append(
            {
                "measure": m + 1,
                "roman": c.roman,
                "name": c.name,
                "quality": c.quality,
                "function": c.function,
                "notes": list(c.notes),
                "voicing": c.voicing(),
            }
        )
    satisfied_ids = {r.id for r in best.satisfied}
    trace = [
        {
            "id": r.id,
            "kind": r.kind,
            "description": r.description,
            "weight": r.weight,
            "satisfied": r.id in satisfied_ids,
            "measure": r.measure,
        }
        for r in sorted(best.satisfied + best.violated, key=lambda r: (r.measure, r.id))
    ]
    return {
        "key": mt.KEY_NAME,
        "melody": melody,
        "chords": chords,
        "total_score": best.score,
        "explanations": explain(melody, best, alternatives),
        "trace": trace,
        "stats": {
            "boolean_variables": mt.MEASURES * len(mt.CHORDS),
            "hard_constraints": len(enc.optimizer.assertions()),
            "soft_constraints": len(enc.rules),
            "solve_ms": round(solve_ms, 1),
        },
    }
