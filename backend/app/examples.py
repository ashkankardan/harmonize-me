"""Real melodies used for testing and the 'Load example' button.

Ode to Joy (Beethoven, Symphony No. 9, 1824; public domain): opening phrase,
transposed from D major to C major, with the rhythm simplified to quarter notes
(the dotted-quarter/eighth/half figure in measure 4 becomes four quarter notes).
"""

EXAMPLES = [
    {
        "id": "ode_to_joy",
        "title": "Ode to Joy (Beethoven)",
        "description": "Opening phrase, transposed to C major, rhythm simplified to quarter notes.",
        "measures": [
            ["E4", "E4", "F4", "G4"],
            ["G4", "F4", "E4", "D4"],
            ["C4", "C4", "D4", "E4"],
            ["E4", "D4", "D4", "D4"],
        ],
    },
    {
        "id": "twinkle",
        "title": "Twinkle, Twinkle, Little Star (traditional)",
        "description": "Opening phrase in C major, already in quarter notes (the half notes are split into two quarters).",
        "measures": [
            ["C4", "C4", "G4", "G4"],
            ["A4", "A4", "G4", "G4"],
            ["F4", "F4", "E4", "E4"],
            ["D4", "D4", "C4", "C4"],
        ],
    },
]
