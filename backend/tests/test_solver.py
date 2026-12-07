import pytest

from app import music_theory as mt
from app.examples import EXAMPLES
from app.solver import best_alternatives, solve, validate_melody


def romans(measures):
    return [mt.CHORDS[i].roman for i in solve(validate_melody(measures)).chord_indices]


def test_ode_to_joy():
    ode = next(e for e in EXAMPLES if e["id"] == "ode_to_joy")["measures"]
    assert romans(ode) == ["I", "V", "I", "V"]


def test_arpeggiated_progression_is_recovered():
    melody = [["C4", "E4", "G4", "C5"], ["F4", "A4", "C5", "A4"], ["G4", "B4", "D5", "B4"], ["C5", "G4", "E4", "C4"]]
    assert romans(melody) == ["I", "IV", "V", "I"]


def test_exactly_one_chord_per_measure_and_valid_triads():
    for e in EXAMPLES:
        sol = solve(validate_melody(e["measures"]))
        assert len(sol.chord_indices) == mt.MEASURES
        assert all(0 <= i < 7 for i in sol.chord_indices)


def test_deterministic():
    m = EXAMPLES[1]["measures"]
    assert len({tuple(romans(m)) for _ in range(5)}) == 1


def test_alternatives_never_beat_the_optimum():
    for e in EXAMPLES:
        mel = validate_melody(e["measures"])
        best = solve(mel)
        for m, alt in enumerate(best_alternatives(mel, best)):
            assert alt is not None
            assert alt[0] != best.chord_indices[m]
            assert alt[1] <= best.score


@pytest.mark.parametrize(
    "measures",
    [
        [["C4"] * 4] * 3,
        [["C4"] * 3] * 4,
        [["F#4", "C4", "C4", "C4"]] + [["C4"] * 4] * 3,
    ],
)
def test_validation_errors(measures):
    with pytest.raises(ValueError):
        validate_melody(measures)
