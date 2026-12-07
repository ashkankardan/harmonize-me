import pytest

from app import music_theory as mt


def test_diatonic_triads_are_derived_correctly():
    got = [(c.roman, c.name, c.quality, c.notes) for c in mt.CHORDS]
    assert got == [
        ("I", "C", "major", ("C", "E", "G")),
        ("ii", "Dm", "minor", ("D", "F", "A")),
        ("iii", "Em", "minor", ("E", "G", "B")),
        ("IV", "F", "major", ("F", "A", "C")),
        ("V", "G", "major", ("G", "B", "D")),
        ("vi", "Am", "minor", ("A", "C", "E")),
        ("vii°", "Bdim", "diminished", ("B", "D", "F")),
    ]


def test_voicing_is_ascending_with_bass():
    assert mt.CHORD_BY_ROMAN["I"].voicing() == ["C2", "C3", "E3", "G3"]
    assert mt.CHORD_BY_ROMAN["vi"].voicing() == ["A2", "A3", "C4", "E4"]
    assert mt.CHORD_BY_ROMAN["V"].voicing() == ["G2", "G3", "B3", "D4"]


def test_input_range():
    r = mt.input_range()
    assert r[0] == "C4" and r[-1] == "C6" and len(r) == 15


@pytest.mark.parametrize("bad", ["F#4", "Bb4", "H4", "C3", "D6", "C", "C44", ""])
def test_parse_note_rejects_invalid(bad):
    with pytest.raises(ValueError):
        mt.parse_note(bad)


def test_parse_note_accepts_lowercase():
    assert mt.parse_note("e4") == ("E", 4)
