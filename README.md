# Harmonize Me

A knowledge-based melody harmonizer, built as my final project for CPSC 583 (Knowledge
Representation and Reasoning) at CSUF.

You enter a short melody in C major, and a Z3 constraint solver picks one chord per
measure using music theory rules that are written out by hand. The app then explains
why it picked each chord and plays the result back. There's no LLM, no ML model and no
dataset involved, all the "knowledge" is explicit Python and all the "reasoning" is Z3.

## The problem

Choosing chords for a melody takes some music theory. The tricky part is that not
every melody note has to be in the chord: a note on a weak beat can just pass through
(like the F in E-F-G over a C chord). So "find a chord that contains every note"
doesn't work. Instead the rules are weighted, and the solver looks for the chords
that satisfy the most total weight.

## Scope

- Key: C major only (C D E F G A B, no sharps or flats), notes from C4 to C6
- 4 measures, 4 quarter notes each (16 notes), no rests
- One chord per measure, from the 7 triads of C major: C, Dm, Em, F, G, Am, Bdim (I, ii, iii, IV, V, vi, vii°)

## Quick music theory

Just enough to follow the rules below:

- **Measure**: a group of beats. Here every measure has 4 beats.
- **Strong / weak beats**: beats 1 and 3 are felt more than 2 and 4, so they count more.
- **Triad**: 3 notes played together, built by stacking every other note of the scale (C-E-G).
- **Roman numerals**: the chord built on each step of the scale. Upper case = major, lower case = minor, ° = diminished.
- **Function**: tonic (I) feels like home, subdominant (IV) moves away, dominant (V) creates tension that wants to go back to I.
- **Passing / neighbor tone**: a melody note that isn't in the chord but just steps between notes (E-F-G) or steps away and back (E-F-E).
- **Cadence**: how a phrase ends. Ending on I sounds final, ending on V sounds open.

## How to use it

1. Click cells in the grid to enter a melody (rows are pitches, columns are the 16 beats). Clicking a note plays it, clicking it again clears it. Or just load one of the examples (Ode to Joy, Twinkle Twinkle).
2. Once all 16 beats have a note, click **Harmonize**.
3. The chords show up above each measure and in the colored strip (blue = tonic, green = subdominant, red = dominant).
4. Each measure gets a card explaining the choice: which notes fit the chord, which ones are passing/neighbor tones, which rules were satisfied, and the next-best chord with its score.
5. Open **Reasoning trace** to see every rule the solver checked, and **Knowledge base** to see everything the solver knows.
6. Use **▶ Melody** and **▶ Melody + chords** to hear the difference.

Changing any note clears the old result, so you never see chords for a melody that's no longer there.

## How it works

```
React UI  ->  POST /api/harmonize  ->  FastAPI  ->  validate melody
                                                ->  build Z3 problem + solve
                                                ->  re-solve for next-best chords
                                                ->  build explanations
          <-  chords, explanations, rule trace, stats (JSON)
```

### Knowledge base (`backend/app/music_theory.py`, `backend/app/rules.py`)

`music_theory.py` holds the facts: the scale, semitone steps, and the 7 triads. The
triads aren't typed in, they're built by stacking thirds on each scale note, and the
chord quality comes from the interval sizes (4+3 semitones = major, 3+4 = minor,
3+3 = diminished).

`rules.py` holds the preferences and their weights: beat weights, progression
preferences, phrase rules and the tie-break order. Nothing is stored in a database.
`GET /api/knowledge` returns the same knowledge base so the UI can show it.

### Constraints (`backend/app/solver.py`)

There are 28 Boolean variables, `x[m][c]` = "measure m uses chord c" (4 measures x 7 chords).

| Type | Rule | Formula | Weight | Count |
|---|---|---|---|---|
| Hard | Exactly one chord per measure | `PbEq(x[m][0..6], 1)` | must hold | 4 |
| Soft | Chord contains the melody note | `Or(chords that have that note)` | beat 1 = 4, beat 2 = 1, beat 3 = 3, beat 4 = 1 | 16 |
| Soft | Preferred progression (V→I, IV→V, ii→V, ...) | `And(x[m][a], x[m+1][b])` | 1 to 3 | 27 |
| Soft | Phrase starts on I | `x[0][I]` | 2 | 1 |
| Soft | Phrase ends on I or V | `Or(x[3][I], x[3][V])` | 3 | 1 |
| Soft | Avoid the unstable vii° | `Not(x[m][vii°])` | 1 | 4 |

That's 4 hard constraints and 49 scored soft constraints. The beat weights are what
allow non-chord tones: missing a note on beat 1 costs 4 points, missing one on a weak
beat only costs 1.

### Solving

Z3's `Optimize` maximizes the total weight of satisfied soft constraints (weighted
MaxSAT). It has two lower-priority objectives that only matter when scores tie: prefer
the primary chords I, IV and V, then a fixed chord order. That way the same melody
always gets the same answer.

After `check()`, the model gives a true/false value for every variable. The backend
reads off the chosen chord per measure and evaluates every soft rule against the model
to get the satisfied/violated lists and the total score. Then it re-solves once per
measure with the chosen chord forbidden, which gives the next-best chord and how many
points behind it is.

A new Z3 context is created for every solve, since FastAPI handles requests in a thread
pool and Z3's default context isn't thread-safe.

### Explanations (`backend/app/explain.py`)

The explanations only use the solver's answer and the rules it evaluated, there's no
text generation. Each melody note is labeled as a chord tone, passing tone, neighbor
tone or non-chord tone based on its neighbors. Each measure then gets its melody-fit
points, the rules it satisfied or missed, the next-best chord and a short summary
built from those facts.

Example, Ode to Joy measure 1 (E E F G): the solver picks C. F on beat 3 isn't in C,
but it's a passing tone between E and G, so it's allowed. The runner-up was Em, 3
points lower.

## Results

| Melody | Chords | Notes |
|---|---|---|
| Ode to Joy (transposed to C, quarter notes) | C G C G (I V I V) | total score 36 |
| Arpeggios C-E-G / F-A-C / G-B-D / C-G-E | C F G C (I IV V I) | recovers the progression exactly |
| Twinkle Twinkle | C G C G | same answer on every run |

A request takes about 60-90 ms, including all 5 solves.

## Project structure

```
backend/
  app/
    music_theory.py   scale, notes, triads (facts)
    rules.py          weights and preferences
    solver.py         Z3 encoding and solving
    explain.py        turns the solution into explanations
    schemas.py        request/response models
    examples.py       example melodies
    main.py           API routes
  tests/              pytest tests
frontend/
  src/
    App.tsx           page layout and state
    components/       melody editor, explanation cards, rule trace, knowledge panel
    lib/              API calls, audio playback (Tone.js), melody helpers, types
```

## Tech stack

- Frontend: React 19 + TypeScript, Vite, Tone.js (only for playing sound)
- Backend: Python, FastAPI, Pydantic
- Reasoner: Z3 (`z3-solver`)
- Tests: pytest, oxlint for the frontend

## Run it

You need Python 3.11+ and Node 20.19+ (or 22.12+).

Backend (terminal 1):

    cd backend
    python3 -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements-dev.txt
    pytest                           # expect: 24 passed
    uvicorn app.main:app --reload --port 8000

Frontend (terminal 2):

    cd frontend
    npm install
    npm run dev                      # open http://localhost:5173

Both need to be running. The frontend calls `/api/...` and Vite forwards it to the
backend on port 8000. API docs are at http://127.0.0.1:8000/docs.

## Limitations

- Only C major, quarter notes and one triad per measure.
- When two chords tie, a fixed order decides. For example in Twinkle measure 2, G and F
  score the same and G wins, even though F probably sounds more natural there.
- The weights are picked by hand from common music practice, they aren't tuned on data.

Some things I'd add next: locking a chord for a measure (just one more hard
constraint), sliders for the weights, and more keys.
