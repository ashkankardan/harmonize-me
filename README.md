# Harmonize Me

A knowledge-based melody harmonizer. Enter a 4-measure melody in C major, and a Z3
constraint solver picks one diatonic chord per measure from explicitly encoded music
theory rules, explains its reasoning, and plays the result. No LLM is used.

## Run it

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

## How it works

- 28 Boolean variables x[measure][chord]; hard constraint: exactly one chord per measure.
- 49 weighted soft constraints: melody fit weighted by beat strength, progression
  preferences (V→I, IV→V, ...), phrase start/end rules, avoid vii°.
- Z3 Optimize maximizes satisfied weight; two lower-priority tie-breakers make the
  answer unique and deterministic.
- Explanations come from evaluating every rule against the solver's model, plus a
  re-solve per measure to find the next-best chord.
