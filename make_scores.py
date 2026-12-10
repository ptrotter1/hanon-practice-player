#!/usr/bin/env python3
"""Hanon, The Virtuoso-Pianist, as MusicXML: one score per exercise.

Writes scores/Hanon-NN.musicxml, laid out like the book: one grand staff, the
right hand written on the bass staff where the book has it there, and the
printed finger numbers on the same side of the notes as printed. The browser
player (index.html) loads them; notation programs such as MuseScore open them.

Each exercise is described as data in EXERCISES below, transcribed from the
book. Only what the book prints is included; editorial suggestions are
always in parentheses and explained in scores/exercises.json.

Standard library only. Usage: python3 make_scores.py [output-dir]  (default: this folder)
"""
import sys
from pathlib import Path

COMPOSER = "C. L. Hanon"
DIVISIONS = 4               # MusicXML divisions per quarter: a sixteenth = 1
BPM = 60                    # Part I: begin at 60, work up to 108

# ---- pitches --------------------------------------------------------------
STEP_NAMES = "CDEFGAB"


def step_of(octave, degree):
    """Diatonic step index of a C-major note (C4 -> 35)."""
    return (octave + 1) * 7 + degree


def pitch_xml(step):
    octave, degree = divmod(step, 7)
    return f"<pitch><step>{STEP_NAMES[degree]}</step><octave>{octave - 1}</octave></pitch>"


RH_START = step_of(3, 0)    # C3
LH_START = step_of(2, 0)    # C2: the hands play an octave apart


# ---- helpers for describing an exercise ----------------------------------
def each(measures, fingers):
    """The same printed fingering on each of the given measures."""
    return {m: list(fingers) for m in measures}


def span(a, b):
    return range(a, b + 1)


# ---- the exercises, as printed --------------------------------------------
# Part I, Nos. 1-20 share a shape: 2/4 in sixteenths; measures 1-14 climb a
# step at a time from C, then the hands come down a step at a time (No. 1 for
# 15 measures, most others for 14), a repeat, and a final half-note C. Each
# measure is one 8-note figure, given as diatonic steps from the measure's
# first note: "up" for the climb, "down" for the descent.
#   up_start:   steps from C up to the climb's first note (default 0)
#   up_count:   measures in the climb (default 14)
#   down_top:   steps from C up to the descent's first note (default 18, G)
#   down_count: measures in the descent (default 14)
#   fingers:    {hand: {measure: [finger for note 1, note 2, ...]}}, _ = none;
#               (finger, "below") or (finger, "above") where one number is
#               printed on the other side from the rest of its measure
#   below:      {hand: measures whose finger numbers are printed below the notes}
#   rh_staff:   {measure: staff per note} where the right hand isn't simply on
#               the treble staff (2 = bass staff)
#   lh_staff:   the same for the left hand, where it isn't on the bass staff
#   measure_notes: {measure: steps from its first note} where a measure leaves
#               the pattern (the last measures of Part II lead back to C)
#   at:         {(measure, note index): [direction, ...]} within a measure
#   first:      directions at the start of measure 1, in order
#   words:      {measure: [direction, ...]} elsewhere
#   final:      the final measure's notes if not the hands' C (steps from C,
#               a chord if several), its printed fingering, margin note and
#               editorial fingering, if any
_ = None


def A(finger):
    """A finger number printed above the note, in a measure printed below."""
    return (finger, "above")


def B(finger):
    """A finger number printed below the note, in a measure printed above."""
    return (finger, "below")


def rh_staves(bass, mixed):
    """Right hand on the bass staff for the measures in `bass`; in `mixed`,
    each measure's notes as a string, b = bass staff and t = treble."""
    staves = {m: [2] * 16 for m in bass}
    staves.update({m: [2 if c == "b" else 1 for c in s] for m, s in mixed.items()})
    return staves


def lh_staves(treble, mixed):
    """Left hand on the treble staff for the measures in `treble`; in `mixed`,
    each measure's notes as a string, b = bass staff and t = treble."""
    staves = {m: [1] * 16 for m in treble}
    staves.update({m: [2 if c == "b" else 1 for c in s] for m, s in mixed.items()})
    return staves


def spans(*pairs):
    """The measures in several ranges, e.g. spans((7, 11), (18, 23))."""
    return {m for a, b in pairs for m in range(a, b + 1)}


def words(text, placement, staff, italic=True):
    style = ' font-style="italic"' if italic else ""
    return (f'      <direction placement="{placement}"><direction-type>'
            f"<words{style}>{text}</words></direction-type>"
            f"<staff>{staff}</staff></direction>")


def marker(n, placement="above", staff=1):
    """A reference mark the book prints in the music, like "(1)"."""
    return words(f"({n})", placement, staff, italic=False)


TEMPO_MARK = ('      <direction placement="above"><direction-type>'
              # The book's double metronome mark, "(M.M. quarter = 60 to 108.)".
              # Written as text: a <metronome> mark can't hold a range, and the
              # score library drops everything after the first number.
              # Playback starts at the lower tempo.
              # The book prints it only at No. 1; repeated at the others, as
              # the Part I text says each exercise has it.
              f"<words>(M.M. ♩ = {BPM} to 108.)</words>"
              f'</direction-type><staff>1</staff><sound tempo="{BPM}"/></direction>')
MF = ('      <direction placement="above"><direction-type>'
      "<dynamics><mf/></dynamics></direction-type>"
      '<staff>2</staff><sound dynamics="88.89"/></direction>')

UP5, DOWN5 = [1, 2, 3, 4, 5], [5, 4, 3, 2, 1]

EXERCISES = [
    {   # Book pp. 2-3.
        "number": 1,
        "up": [0, 2, 3, 4, 5, 4, 3, 2],          # C E F G A G F E
        "down": [0, -2, -3, -4, -5, -4, -3, -2],  # G E D C B C D E
        "down_count": 15,
        "fingers": {
            "R": {1: UP5, 2: UP5, **each(span(3, 11), [1, 2]),
                  15: DOWN5, **each(span(16, 29), [5, 4])},
            "L": {1: DOWN5, 2: DOWN5, **each(span(3, 11), [5, 4]),
                  15: UP5, **each(span(16, 29), [1, 2])},
        },
        "below": {"R": spans((7, 11), (18, 23)), "L": spans((1, 6), (24, 29))},
        "rh_staff": rh_staves(spans((1, 5), (24, 29)), {6: "bbtttttt", 23: "tttbbbbb"}),
        "first": [TEMPO_MARK, MF, words("ascending", "below", 1)],
        "words": {15: [words("descending", "above", 1)]},
        "final": {
            # Printed in the margin beside the final note (book p. 3). MusicXML
            # has no margin text, so it's an ordinary direction (other programs
            # show it above the bar) with an id the player looks for: it takes
            # the text out and sets it in the margin. See placeMarginNotes()
            # in player/app.js.
            "margin_note": "As soon as Ex. 1 is mastered, go on to Ex. 2 without stopping on this note.",
            # The book leaves the final note unfingered. Suggested in
            # parentheses: the move the book fingers at the repeat (29 into 1),
            # and how No. 2 begins. Explained in scores/exercises.json.
            "editorial_fingers": {"R": 1, "L": 5},
        },
    },
    {   # Book p. 3. Footnote (1) is marked at measures 1 and 15.
        "number": 2,
        "up": [0, 2, 5, 4, 3, 4, 3, 2],          # C E A G F G F E
        "down": [0, -3, -5, -4, -3, -4, -3, -2],  # G D B C D C D E
        "fingers": {
            "R": {1: [1, 2, 5, 4, 3, 4, 3, 2], 2: [1, 2, 5], 3: [1, 2, 5],
                  **each(span(4, 14), [1, 2]),
                  15: [5, 2, 1, 2, 3, 2, 3, 4], **each(span(16, 23), [5, 2, 1]),
                  **each(span(24, 28), [5, 2])},
            "L": {1: [5, 3, 1, 2, 3, 2, 3, 4], **each(span(2, 4), [5, 3, 1]),
                  **each(span(5, 14), [5, 3]),
                  15: [1, 3, 5, 4, 3, 4, 3, 2], **each(span(16, 23), [1, 3, 5]),
                  **each(span(24, 28), [1, 3])},
        },
        "below": {"R": spans((7, 11), (18, 22)), "L": spans((1, 6), (23, 28))},
        "rh_staff": rh_staves(spans((1, 5), (24, 28)), {6: "bbtttttt", 23: "ttbbbbbb"}),
        "first": [TEMPO_MARK, marker(1)],
        "words": {15: [marker(1)]},
    },
    {   # Book p. 4.
        "number": 3,
        "up": [0, 2, 5, 4, 3, 2, 3, 4],          # C E A G F E F G
        "down": [0, -3, -5, -4, -3, -2, -3, -4],  # G D B C D E D C
        "fingers": {
            "R": {1: [1, 2, 5, 4, 3, 2, 3, 4], 2: [1, 2, 5, 4, 3, 2],
                  **each(span(3, 8), [1, 2, 5]), **each(span(9, 14), [1, 2]),
                  15: [5, 2, 1, 2, 3, 4, 3, 2], **each(span(16, 20), [5, 2, 1]),
                  **each(span(21, 28), [5, 2])},
            "L": {1: [5, 3, 1, 2, 3, 4, 3, 2], 2: [5, 3, 1, 2, 3, 4],
                  **each(span(3, 8), [5, 3, 1]), **each(span(9, 14), [5, 3]),
                  15: [1, 3, 5, 4, 3, 2, 3, 4], **each(span(16, 19), [1, 3, 5]),
                  **each(span(20, 28), [1, 3])},
        },
        "below": {"R": spans((7, 11), (18, 23)), "L": spans((1, 6), (23, 28))},
        "rh_staff": rh_staves(spans((1, 5), (24, 28)), {6: "bbtttttt", 23: "ttbbbbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 5. The "(1)" in the text points to the (1) marks in measures 1 and 15.
        "number": 4,
        "up": [0, 1, 0, 2, 5, 4, 3, 2],          # C D C E A G F E
        "down": [0, -1, 0, -3, -5, -4, -3, -2],   # G F G D B C D E
        "fingers": {
            "R": {1: [1, 2, 1, 2, 5], 2: [1, 2, _, 2, 5], **each(span(3, 14), [1]),
                  **each(span(15, 16), [5, 4, 5, 2, 1]), **each(span(17, 28), [5])},
            "L": {**each(span(1, 2), [5, 4, 5, 3, 1]), **each(span(3, 14), [5]),
                  **each(span(15, 16), [1, 2, 1, 3, 5]), **each(span(17, 28), [1])},
        },
        "below": {"R": spans((7, 11), (20, 23)), "L": spans((1, 6), (24, 28))},
        "rh_staff": rh_staves(spans((1, 5), (24, 28)), {6: "bbbbtttt", 23: "ttttbbbb"}),
        "first": [TEMPO_MARK, marker(1, "below", 2)],
        "words": {15: [marker(1)]},
    },
    {   # Book p. 6. Footnote (1) is marked at measure 1.
        "number": 5,
        "up": [0, 5, 4, 5, 3, 4, 2, 3],          # C A G A F G E F
        "down": [0, 1, 0, 2, 1, 3, 2, 4],         # C D C E D F E G, from C down
        "down_top": 14,
        "fingers": {
            "R": {**each(span(1, 2), [1, 5, 4, 5, 3, 4, 2, 3]), **each(span(3, 14), [1]),
                  **each(span(15, 16), [1, 2, 1, 3, 2, 4, 3, 5]), **each(span(17, 28), [1])},
            "L": {**each(span(1, 2), [5, 1, 2, 1, 3, 2, 4, 3]), **each(span(3, 14), [5]),
                  **each(span(15, 16), [5, 4, 5, 3, 4, 2, 3, 1]), **each(span(17, 28), [5])},
        },
        "below": {"R": spans((7, 11), (18, 23)), "L": spans((1, 6), (24, 28))},
        "rh_staff": rh_staves(spans((1, 5), (24, 28)), {6: "bttttttt"}),
        "first": [TEMPO_MARK, marker(1, "above", 2)],
    },
    {   # Book p. 7.
        "number": 6,
        "up": [0, 5, 4, 5, 3, 5, 2, 5],          # C A G A F A E A
        "down": [0, -5, -4, -5, -3, -5, -2, -5],  # G B C B D B E B
        "fingers": {
            "R": {**each(span(1, 2), [1, 5, 4, 5, 3, 5, 2, 5]), **each(span(3, 14), [1]),
                  **each(span(15, 16), [5, 1, 2, 1, 3, 1, 4, 1]), 17: [5, 1],
                  **each(span(18, 28), [_, 1])},
            "L": {**each(span(1, 2), [5, 1, 2, 1, 3, 1, 4, 1]), **each(span(3, 14), [5]),
                  **each(span(15, 16), [1, 5, 4, 5, 3, 5, 2, 5]), 17: [1, 5],
                  **each(span(18, 28), [_, 5])},
        },
        "below": {"R": spans((7, 11), (18, 22)), "L": spans((1, 6), (23, 28))},
        "rh_staff": rh_staves(spans((1, 4), (25, 28)),
                              {5: "bttttttt", 6: "bttttttt", 23: "tbbbbbbb", 24: "tbbbbbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 8.
        "number": 7,
        "up": [0, 2, 1, 3, 2, 4, 3, 2],          # C E D F E G F E
        "down": [0, -2, -1, -3, -2, -4, -3, -2],  # G E F D E C D E
        "fingers": {
            "R": {**each(span(1, 2), [1, 3, 2, 4, 3, 5, 4, 3]),
                  **each(span(3, 7), [1, _, _, _, _, _, 4]),
                  **each(span(8, 9), [1, _, _, _, _, _, 4, 3]),
                  **each(span(10, 13), [1, _, _, _, _, _, 4]),
                  14: [1, _, _, _, _, _, 3],
                  15: [5, 3, 4, 2, 3, 1, 3, 4],
                  **each(span(16, 28), [5, _, _, _, _, _, 3])},
            "L": {**each(span(1, 2), [5, 3, 4, 2, 3, 1, 3, 4]),
                  **each(span(3, 7), [5, _, _, _, _, _, 3]),
                  **each(span(8, 9), [5, _, _, _, _, _, 3, 4]),
                  **each(span(10, 14), [5, _, _, _, _, _, 3]),
                  15: [1, 3, 2, 4, 3, 5, 4, 3],
                  16: [1, _, _, _, _, 5, 4],
                  **each(span(17, 27), [1]),
                  28: [1, _, _, _, _, _, 3]},
        },
        "below": {"R": spans((8, 11), (18, 23)), "L": spans((1, 7), (24, 28))},
        "rh_staff": rh_staves(spans((1, 6), (25, 28)), {7: "bttttttt", 24: "tttttbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 9.
        "number": 8,
        "up": [0, 2, 4, 5, 3, 4, 2, 3],          # C E G A F G E F
        "down": [0, -2, -4, -5, -3, -4, -2, -3],  # G E C B D C E D
        "fingers": {
            "R": {1: [1, 2, 4, 5, 3, 4, 2, 3], 2: [1, 2, 4, 5, 3],
                  **each(span(3, 10), [1, 2, 4]), **each(span(11, 14), [1]),
                  **each(span(15, 16), [5, 4, 2, 1, 3, 2, 4, 3]),
                  **each(span(17, 18), [5, 4, 2, 1]), **each(span(19, 28), [5])},
            "L": {1: [5, 4, 2, 1, 3, 2, 4, 3], 2: [5, 4, 2, 1, 3],
                  **each(span(3, 10), [5, 4, 2]), **each(span(11, 14), [5]),
                  **each(span(15, 16), [1, 2, 4, 5, 3, 4, 2, 3]),
                  **each(span(17, 18), [1, 2, 4, 5]), **each(span(19, 28), [1])},
        },
        "below": {"R": spans((8, 11), (18, 22)), "L": spans((1, 7), (23, 28))},
        "rh_staff": rh_staves(spans((1, 5), (24, 28)), {6: "bbtttttt", 23: "ttbbbbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 10.
        "number": 9,
        "up": [0, 2, 3, 2, 4, 3, 5, 4],          # C E F E G F A G
        "down": [0, -2, -3, -2, -4, -3, -5, -4],  # G E D E C D B C
        "fingers": {
            "R": {**each(span(1, 2), [1, 2, 3, 2, 4, 3, 5, 4]), **each(span(3, 14), [1, 2]),
                  **each(span(15, 16), [5, 4, 3, 4, 2, 3, 1, 2]), **each(span(17, 28), [5, 4])},
            "L": {**each(span(1, 2), [5, 4, 3, 4, 2, 3, 1, 2]), **each(span(3, 14), [5, 4]),
                  **each(span(15, 16), [1, 2, 3, 2, 4, 3, 5, 4]), **each(span(17, 28), [1, 2])},
        },
        "below": {"R": spans((7, 11), (18, 24)), "L": spans((1, 6), (23, 28))},
        "rh_staff": rh_staves(spans((1, 5), (25, 28)), {6: "bbbbtttt", 24: "ttttbbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 11. The "(1)" and "(2)" in the text point to the marks in
        # measures 1 and 15.
        "number": 10,
        "up": [0, 5, 4, 3, 2, 3, 2, 3],          # C A G F E F E F
        "down": [0, -5, -4, -3, -2, -3, -2, -3],  # G B C D E D E D
        "fingers": {
            "R": {**each(span(1, 2), [1, 5, 4, 3, 2, 3, 2, 3]), **each(span(3, 14), [1, 5]),
                  **each(span(15, 28), [5, 1])},
            "L": {**each(span(1, 2), [5, 1, 2, 3, 4, 3, 4, 3]), **each(span(3, 14), [5, 1]),
                  **each(span(15, 28), [1, 5])},
        },
        "below": {"R": spans((8, 11), (18, 22)), "L": spans((1, 7), (23, 28))},
        "rh_staff": rh_staves(spans((1, 5), (25, 28)),
                              {6: "bttttttt", 7: "bttttttt", 23: "tbbbbbbb", 24: "tbbbbbbb"}),
        "first": [TEMPO_MARK, marker(1, "below", 2)],
        "words": {15: [marker(2)]},
    },
    {   # Book p. 12.
        "number": 11,
        "up": [0, 2, 5, 4, 5, 4, 3, 4],          # C E A G A G F G
        "down": [0, -3, -5, -4, -5, -4, -3, -4],  # G D B C B C D C
        "fingers": {
            "R": {1: [1, 2, 5, 4, 5, 4, 3, 4], **each(span(2, 5), [1, 2, 5]),
                  **each(span(6, 14), [1, 2]),
                  15: [5, 2, 1, 2, 1, 2, 3, 2], **each(span(16, 19), [5, 2, 1]),
                  **each(span(20, 28), [5, 2])},
            "L": {1: [5, 3, 1, 2, 1, 2, 3, 2], **each(span(2, 5), [5, 3, 1]),
                  **each(span(6, 14), [5, 3]),
                  15: [1, 3, 5, 4, 5, 4, 3, 4], **each(span(16, 19), [1, 3, 5]),
                  **each(span(20, 28), [1, 3])},
        },
        "below": {"R": spans((8, 11), (18, 23)), "L": spans((1, 7), (22, 28))},
        "rh_staff": rh_staves(spans((1, 4), (25, 28)),
                              {5: "bbtttttt", 6: "bbtttttt", 7: "bttttttt",
                               23: "ttbbbbbb", 24: "tbbbbbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 13. Starts on G; the descent starts on B and runs 15 measures.
        "number": 12,
        "up_start": 4,
        "up": [0, -4, -2, -3, -4, -3, -2, -4],    # G C E D C D E C
        "down": [0, 5, 3, 4, 5, 4, 3, 5],         # B G E F G F E G, from B down
        "down_top": 13,
        "down_count": 15,
        "fingers": {
            "R": {1: [5, 1, 3, 2, 1, 2, 3, 1], 2: [5, 1, 3, 2, 1],
                  **each(span(3, 5), [5, 1, 3]), **each(span(6, 14), [5, 1]),
                  15: [1, 5, 3, 4, 5, 4, 3, 5], **each(span(16, 17), [1, 5, 3]),
                  **each(span(18, 29), [1, 5])},
            "L": {1: [1, 5, 3, 4, 5, 4, 3, 5], 2: [1, 5, 3, 4, 5],
                  **each(span(3, 5), [1, 5, 3]), **each(span(6, 14), [1, 5]),
                  15: [5, 1, 3, 2, 1, 2, 3, 1], **each(span(16, 19), [5, 1, 3]),
                  20: [5, 1], 21: [5, 1, 3], **each(span(22, 29), [5, 1])},
        },
        "below": {"R": spans((7, 11), (18, 23)), "L": spans((1, 6), (24, 29))},
        "rh_staff": rh_staves(spans((1, 5), (25, 29)), {6: "tbbbbbbb", 24: "bttttttt"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 14. Starts on E; the descent starts on E.
        "number": 13,
        "up_start": 2,
        "up": [0, -2, 1, -1, 2, 0, 1, 2],         # E C F D G E F G
        "down": [0, 2, -1, 1, 0, -2, -1, 0],      # E G D F E C D E
        "down_top": 16,
        "fingers": {
            "R": {**each(span(1, 2), [3, 1, 4, 2, 5, 3, 4, 5]), 3: [3, 1, 4, 2, 5],
                  **each(span(4, 14), [3, 1]),
                  **each(span(15, 16), [3, 5, 2, 4, 3, 1, 3, 4]),
                  **each(span(17, 19), [3, 5, _, _, _, 1, 3, 4]),
                  **each(span(20, 28), [_, _, _, _, _, 1, 3, 4])},
            "L": {**each(span(1, 2), [3, 5, 2, 4, 1, 3, 2, 1]), 3: [3, 5, 2, 4, 1],
                  **each(span(4, 14), [3, 5]),
                  **each(span(15, 16), [3, 1, 4, 2, 3, 5, 3, 2]),
                  **each(span(17, 19), [3, 1, _, _, _, 5, 3, 2]),
                  **each(span(20, 28), [_, _, _, _, _, 5, 3, 2])},
        },
        "below": {"R": spans((7, 11), (18, 23)), "L": spans((1, 6), (24, 28))},
        "rh_staff": rh_staves(spans((1, 5), (25, 28)), {6: "bbbbtttt", 24: "tttttbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 15.
        "number": 14,
        "up": [0, 1, 3, 2, 3, 2, 4, 3],          # C D F E F E G F
        "down": [0, -1, -3, -2, -3, -2, -4, -3],  # G F D E D E C D
        "fingers": {
            "R": {**each(span(1, 2), [1, 2, 4, 3, 4, 3, 5, 4]), 3: [1, 2, 4, 3, _, _, 5, 4],
                  **each(span(4, 13), [1, _, _, _, _, _, 5, 4]),
                  14: [1, _, _, _, _, _, 5, 3],
                  15: [5, 4, 2, 3, 2, 3, 1, 3], 16: [5, 4, 2, _, _, _, 1, 3],
                  **each(span(17, 23), [5, _, _, _, _, _, 1, 3]),
                  24: [(5, "below"), _, _, _, _, _, 1, 3],
                  **each(span(25, 28), [5, _, _, _, _, _, 1, 3])},
            "L": {**each(span(1, 2), [5, 4, 2, 3, 2, 3, 1, 3]), 3: [5, 4, 2, _, _, _, 1, 3],
                  **each(span(4, 14), [5, _, _, _, _, _, 1, 3]),
                  15: [1, 2, 4, 3, 4, 3, 5, 4], 16: [1, 2, 4, _, _, _, 5, 4],
                  **each(span(17, 27), [1, _, _, _, _, _, 5, 4]),
                  28: [1, _, _, _, _, _, 5, 3]},
        },
        "below": {"R": spans((8, 11), (18, 23)), "L": spans((1, 7), (24, 28))},
        "rh_staff": rh_staves(spans((1, 6), (25, 28)), {7: "bbtttttt", 24: "ttttttbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 16.
        "number": 15,
        "up": [0, 2, 1, 3, 2, 4, 3, 5],          # C E D F E G F A
        "down": [0, -2, -1, -3, -2, -4, -3, -5],  # G E F D E C D B
        "fingers": {
            "R": {**each(span(1, 2), [1, 2, 1, 3, 2, 4, 3, 5]), 3: [1, 2, 1, 3, 2, 4],
                  4: [1, 2, 1, 3, 2], **each(span(5, 13), [1, 2, 1, 3]),
                  14: [1, 2, 1, 3, _, _, 3, 4],
                  **each(span(15, 16), [5, 3, 4, 2, 3, 1, 2, 1]),
                  17: [5, _, _, _, 3, 1, 2, 1],
                  **each(span(18, 27), [_, _, _, _, _, _, 2, 1]),
                  28: [_, _, _, _, 3, 1, 3, 2]},
            "L": {**each(span(1, 3), [5, 3, 4, 2, 3, 1, 2, 1]),
                  **each(span(4, 6), [5, _, _, _, 3, 1, 2, 1]),
                  **each(span(7, 13), [_, _, _, _, 3, 1, 2, 1]),
                  14: [_, _, _, _, 3, 1, 3, 2],
                  **each(span(15, 16), [1, 2, 1, 3, 2, 4, 3, 5]), 17: [1, 2, 1, 3, 2],
                  **each(span(18, 27), [1, 2, 1, 3]),
                  28: [1, 2, 1, 3, _, _, 3, 4]},
        },
        "below": {"R": spans((7, 11), (18, 23)), "L": spans((1, 6), (24, 28))},
        "rh_staff": rh_staves(spans((1, 5), (25, 28)), {6: "bbbbbttt", 24: "tttttbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 17.
        "number": 16,
        "up": [0, 2, 1, 2, 5, 4, 3, 4],          # C E D E A G F G
        "down": [0, -3, -2, -3, -5, -4, -3, -4],  # G D E D B C D C
        "fingers": {
            "R": {1: [1, 3, 2, 3, 5, 4, 3, 4], **each(span(2, 3), [1, 3, 2, 3, 5]),
                  4: [1, 3, _, _, 5], **each(span(5, 14), [1, _, _, _, 5]),
                  **each(span(15, 16), [5, 2, 3, 2, 1, 2, 3, 2]),
                  **each(span(17, 18), [5, 2, _, _, 1]), **each(span(19, 28), [5, 2])},
            "L": {1: [5, 3, 4, 3, 1, 2, 3, 2], **each(span(2, 3), [5, 3, 4, 3, 1]),
                  **each(span(4, 5), [5, 3, _, _, 1]), **each(span(6, 14), [5, _, _, _, 1]),
                  **each(span(15, 16), [1, 3, 2, 3, 5, 4, 3, 4]),
                  **each(span(17, 21), [1, 3, _, _, 5]), **each(span(22, 28), [1, 3])},
        },
        "below": {"R": spans((7, 11), (18, 23)), "L": spans((1, 6), (24, 28))},
        "rh_staff": rh_staves(spans((1, 5), (24, 28)), {6: "bbbbtttt", 23: "ttttbbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 18. The descent runs 13 measures.
        "number": 17,
        "up": [0, 2, 5, 4, 6, 5, 4, 5],          # C E A G B A G A
        "down": [0, -3, -5, -4, -6, -5, -4, -6],  # G D B C A B C A
        "down_count": 13,
        "fingers": {
            "R": {**each(span(1, 2), [1, 2, 4, 3, 5, 4, 3, 4]),
                  **each(span(3, 13), [1, 2, 4, _, 5]),
                  14: [1, 2, 4, 3, 5, 4, 3, 2],
                  15: [5, 3, 2, 3, 1, 2, 3, 1], 16: [5, 3, 2, 3, 1],
                  **each(span(17, 27), [5, 3, 2, _, 1])},
            "L": {**each(span(1, 2), [5, 4, 2, 3, 1, 2, 3, 2]),
                  **each(span(3, 13), [5, 4, 2, _, 1]),
                  14: [5, 4, 2, _, 1, 2, 3, 4],
                  15: [1, 2, 4, 3, 5, 4, 3, 5], 16: [1, 2, 4, 3, 5],
                  **each(span(17, 27), [1, 2, 4, _, 5])},
        },
        "below": {"R": spans((7, 11), (18, 21)), "L": spans((1, 6), (22, 27))},
        "rh_staff": rh_staves(spans((1, 4), (25, 27)),
                              {5: "bbtttttt", 6: "bbtttttt", 22: "ttbbbbbb",
                               23: "tbbbbbbb", 24: "tbbbbbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 19. The book fingers the final note.
        "number": 18,
        "up": [0, 1, 3, 2, 4, 3, 1, 2],          # C D F E G F D E
        "down": [0, -1, -3, -2, -4, -3, -1, -2],  # G F D E C D F E
        "fingers": {
            "R": {1: [1, 2, 4, 3, 5, 4, 2, 3], **each(span(2, 4), [1, 2, 4, _, 5]),
                  **each(span(5, 13), [1, _, _, _, 5]), 14: [1, _, _, _, 5, _, 1, 2],
                  15: [5, 4, 2, 3, 1, 2, 4, 3], 16: [5, 4, 2, 3, 1, _, 4, 3],
                  17: [5, 4, 2, _, 1, _, 4, 3],
                  **each(span(18, 21), [5, 4, _, _, _, _, 4, 3]),
                  **each(span(22, 27), [5, _, _, _, _, _, 4, 3]),
                  28: [5, _, _, _, 1, 3, 5, 4]},
            "L": {1: [5, 4, 2, 3, 1, 2, 4, 3], **each(span(2, 4), [5, 4, 2, _, 1]),
                  **each(span(5, 6), [5, _, _, _, 1]), 7: [_, _, _, _, 1],
                  **each(span(8, 13), [5, _, _, _, 1]), 14: [5, _, _, _, 1, _, 5, 4],
                  **each(span(15, 16), [1, 2, 4, 3, 5, 4, 2, 3]),
                  17: [1, 2, 4, _, 5, _, 2, 3],
                  **each(span(18, 19), [1, 2, _, _, _, _, 2, 3]),
                  **each(span(20, 27), [1, _, _, _, _, _, 2, 3]),
                  28: [1, _, _, _, _, _, 1, 2]},
        },
        "below": {"R": spans((8, 11), (18, 23)), "L": spans((1, 7), (24, 28))},
        "rh_staff": rh_staves(spans((1, 6), (25, 28)), {7: "bbtttttt", 24: "ttbbbbbb"}),
        "first": [TEMPO_MARK],
        "final": {"fingers": {"R": 1, "L": 5}},
    },
    {   # Book p. 20.
        "number": 19,
        "up": [0, 5, 3, 4, 5, 3, 2, 4],          # C A F G A F E G
        "down": [0, -5, -3, -4, -5, -3, -2, -4],  # G B D C B D E C
        "fingers": {
            "R": {**each(span(1, 2), [1, 5, 3, 4, 5, 3, 2, 4]),
                  **each(span(3, 5), [1, 5, 3]), **each(span(6, 14), [1, 5]),
                  15: [5, 1, 3, 2, 1, 3, 4, 2], 16: [5, 1, 3, _, 1, 3, 4, 2],
                  **each(span(17, 18), [5, 1, _, _, 1, 3, 4, 2]),
                  **each(span(19, 28), [5, _, _, _, _, _, 4, 2])},
            "L": {**each(span(1, 2), [5, 1, 3, 2, 1, 3, 4, 2]),
                  **each(span(3, 5), [5, 1, 3]), **each(span(6, 14), [5, 1]),
                  **each(span(15, 16), [1, 5, 3, 4, 5, 3, 2, 4]),
                  **each(span(17, 18), [1, 5, _, _, 5, 3, 2, 4]),
                  **each(span(19, 28), [1, _, _, _, _, _, 2, 4])},
        },
        "below": {"R": spans((7, 11), (17, 22)), "L": spans((1, 6), (23, 28))},
        "rh_staff": rh_staves(spans((1, 4), (25, 28)),
                              {5: "bttttttt", 6: "bttttttt", 23: "tbbbbbbb", 24: "tbbbbbbb"}),
        "first": [TEMPO_MARK],
    },
    {   # Book p. 21, the last of Part I. Starts on E and climbs 15 measures to
        # E, two octaves up; the descent starts on E, two octaves above that,
        # and runs 15 measures. The left hand goes up to the treble staff, and
        # it ends on a chord: right hand E and C, left hand an octave of C.
        "number": 20,
        "up_start": 2,
        "up_count": 15,
        "up": [0, 2, 5, 7, 5, 4, 5, 3],          # E G C E C B C A
        "down": [0, -2, -5, -7, -5, -6, -5, -7],  # E C G E G F G E
        "down_top": 23,
        "down_count": 15,
        "fingers": {
            "R": {**each(span(1, 2), [1, 2, 4, 5, 4, 3, 4, 2]),
                  3: [1, 2, 4, 5, 4, _, _, 2], 4: [1, 2, 4, 5, 4],
                  **each(span(5, 6), [1, 2, 4, 5, 4, _, _, 2]), 7: [1, 2, 4, _, 4],
                  **each(span(8, 15), [1, 2, 4, _, _, _, _, 2]),
                  16: [5, 4, 2, 1, 3, 2, 3, 1], **each(span(17, 21), [5, 4, 2, 1, 3]),
                  **each(span(22, 23), [5, 4, 2, _, 3]),
                  **each(span(24, 26), [5, 4, 2, 1, 3]),
                  **each(span(27, 30), [5, 4, 2, _, 3])},
            "L": {**each(span(1, 2), [5, 4, 2, 1, 2, 3, 2, 4]),
                  3: [5, 4, 2, 1, 2, _, _, 4], 4: [5, 4, 2, 1, 2],
                  **each(span(5, 10), [5, 4, 2, 1, _, _, _, 4]),
                  **each(span(11, 15), [5, 4, 2, _, _, _, _, 4]),
                  16: [1, 2, 4, 5, 3, 4, 3, 5], **each(span(17, 30), [1, 2, 4, 5, 3])},
        },
        "below": {"R": spans((5, 7), (24, 26)), "L": spans((1, 4), (11, 23), (27, 30))},
        "rh_staff": rh_staves(spans((1, 2)), {3: "bbtttttt", 4: "bttttttt",
                                              **{m: "ttbbbbbb" for m in span(27, 30)}}),
        "lh_staff": lh_staves(spans((12, 20)),
                              {11: "bbtttttt", 21: "ttbbbbbb", 22: "ttbbbbbb",
                               23: "ttbbbbbb"}),
        "first": [TEMPO_MARK],
        "final": {"notes": {"R": [2, 7], "L": [0, 7]}},
    },

    # ---- Part II ------------------------------------------------------------
    # Nos. 21-30 keep Part I's plan (14 measures up a step at a time from C,
    # down again, a repeat, a final C) in common time: each measure is a
    # 16-note figure, beamed in eights as printed.
    {   # Book pp. 22-23. The (A) and (B) marks in measures 1 and 2 go with the
        # text at the head of Part II.
        "number": 21,
        "common_time": True, "beam": 8,
        "up": [0, 1, 2, 1, 0, 2, 3, 4, 5, 4, 3, 4, 5, 4, 3, 2],            # C D E D C E F G A G F G A G F E
        "down": [0, -1, -2, -1, 0, -2, -3, -4, -5, -4, -3, -4, -5, -4, -3, -2],  # G F E F G E D C B C D C B C D E
        "fingers": {
            "R": {1: [1, 2, 3, 2, 1, 2, 3, 4, 5, 4, 3, 4, 5],
                  **each(span(2, 3), [1, _, _, _, 1, 2, 3, 4, 5]),
                  **each(span(4, 14), [_, _, _, _, 1, 2]),
                  15: [5, 4, 3, 4, 5, 4, 3, 2, 1], 16: [5, _, _, _, 5, 4],
                  17: [5, _, _, _, 5, 4, _, _, 1], 18: [5, _, _, _, 5, 4],
                  **each(span(19, 28), [_, _, _, _, 5, 4])},
            "L": {1: [5, 4, 3, 4, 5, 4, 3, 2, 1, 2, 3, 2, 1],
                  **each(span(2, 3), [5, _, _, _, 5, 4, 3, 2, 1]),
                  **each(span(4, 14), [_, _, _, _, 5, 4]),
                  15: [1, 2, 3, 2, 1, 2, 3, 4, 5],
                  **each(span(16, 17), [1, _, _, _, 1, 2, _, _, 5]), 18: [1, _, _, _, 1, 2],
                  **each(span(19, 28), [_, _, _, _, 1, 2])},
        },
        "below": {"R": spans((7, 11), (18, 23)), "L": spans((1, 6), (24, 28))},
        "rh_staff": rh_staves(spans((1, 5), (24, 28)),
                              {6: "b" * 8 + "t" * 8, 23: "t" * 7 + "b" * 9}),
        "first": [TEMPO_MARK, marker("A", "below", 2)],
        "words": {2: [marker("A", "below", 2)]},
        "at": {(1, 8): [marker("B", "above", 2)], (2, 8): [marker("B", "above", 2)]},
        # The last note leads back to C for the repeat: D, not F.
        "measure_notes": {28: [0, -1, -2, -1, 0, -2, -3, -4, -5, -4, -3, -4, -5, -4, -3, -4]},
        "final": {
            # Printed in the margin beside the final note (book p. 23).
            "margin_note": "Having fully mastered this exercise, go on to the next without stopping on this note.",
        },
    },
    {   # Book pp. 24-25.
        "number": 22,
        "common_time": True, "beam": 8,
        "up": [0, 2, 1, 2, 0, 2, 3, 4, 5, 3, 4, 3, 5, 4, 3, 2],              # C E D E C E F G A F G F A G F E
        "down": [0, -2, -1, -2, 0, -2, -3, -4, -5, -3, -4, -3, -5, -4, -3, -2],  # G E F E G E D C B D C D B C D E
        # The last beat leads back to C for the repeat: C F E D.
        "measure_notes": {28: [0, -2, -1, -2, 0, -2, -3, -4, -5, -3, -4, -3, -5, -2, -3, -4]},
        "fingers": {
            "R": {1: [1, 3, 2, 3, 1, 2, 3, 4, 5, 3], 2: [1, 3, _, _, 1, 2, 3, 4, 5, 3, _, _, 5],
                  3: [1, 3, _, _, 1, 2, 3, _, 5, 3, _, _, 5], 4: [1, 3, _, _, 1, 2, 3, _, 5, 3],
                  5: [1, 3, _, _, 1, 2, _, _, B(5), B(3)],
                  6: [A(1), A(3), _, _, A(1), A(2), _, _, 5, 3, _, _, 5],
                  7: [1, 3, _, _, 1, 2, _, _, 5, 3], **each(span(8, 14), [1, 3, _, _, 1, 2]),
                  15: [5, 3, 4, 3, 5, 4, 3, 2, 1, 3, _, _, 1, 2, 3, 4],
                  16: [5, 3, 4, 3, 5, 4, 3, 2, 1, 3, _, _, 1],
                  17: [5, _, _, _, 5, 4, 3, 2, B(1), B(3), _, _, B(1)],
                  18: [5, _, _, _, 5, 4, 3, 2, 1, 3, _, _, 1],
                  **each(span(19, 21), [5, _, _, _, 5, 4, _, _, 1, _, _, _, 1]),
                  22: [5, _, _, _, 5, 4, _, _, 1], 23: [5, _, _, _, 5, 4, _, _, A(1)],
                  24: [5, _, _, _, 5, 4], **each(span(25, 27), [_, _, _, _, 5, 4]),
                  28: [_, _, _, _, 5, 4, _, _, _, _, _, _, _, 4]},
            "L": {1: [5, 3, 4, 3, 5, 4, 3, 2, 1, 3, 2, 3, 1, 2, 3, 4],
                  2: [5, 3, _, _, 5, 4, 3, 2, 1, 3, _, _, 1],
                  3: [5, 3, _, _, 5, 4, 3, _, 1, 3, _, _, 1], 4: [5, 3, _, _, 5, 4, 3, _, 1, 3],
                  5: [5, 3, _, _, 5, 4, _, _, 1, 3],
                  6: [5, 3, _, _, 5, 4, _, _, A(1), A(3), _, _, A(1)],
                  7: [5, 3, _, _, 5, 4, _, _, 1, 3], **each(span(8, 14), [5, 3, _, _, 5, 4]),
                  15: [1, 3, 2, 3, 1, 2, 3, 4, 5, 3, _, _, 5, 4, 3, 2],
                  16: [1, 3, 2, 3, 1, 2, 3, 4, 5, 3, _, _, 5],
                  **each(span(17, 18), [1, _, _, _, 1, 2, 3, 4, 5, 3, _, _, 5]),
                  **each(span(19, 21), [1, _, _, _, 1, 2, _, _, 5, _, _, _, 5]),
                  **each(span(22, 23), [1, _, _, _, 1, 2, _, _, B(5)]),
                  24: [1, _, _, _, 1, 2, _, _, 5], **each(span(25, 27), [_, _, _, _, 1, 2]),
                  28: [_, _, _, _, 1, 2, _, _, _, _, _, _, _, 2]},
        },
        "below": {"R": spans((6, 11), (18, 24)), "L": spans((1, 6), (24, 28))},
        "rh_staff": rh_staves(spans((1, 4), (25, 28)),
                              {5: "b" * 8 + "t" * 7 + "b", 6: "b" * 6 + "t" * 10,
                               23: "t" * 8 + "b" * 8, 24: "t" * 6 + "b" * 10}),
        "first": [TEMPO_MARK],
    },
    {   # Book pp. 26-27.
        "number": 23,
        "common_time": True, "beam": 8,
        "up": [0, 1, 2, 1, 0, 1, 2, 1, 0, 5, 4, 3, 2, 3, 4, 3],                # C D E D C D E D C A G F E F G F
        "down": [0, -1, -2, -1, 0, -1, -2, -1, 0, -5, -4, -3, -2, -3, -4, -3],  # G F E F G F E F G B C D E D C D
        "fingers": {
            "R": {1: [1, 2, 3, 2, 1, _, _, _, 1, 5, 4, 3, 2, 3, 4, 3],
                  2: [1, _, _, _, 1, _, _, _, 1, 5, _, _, 2], 3: [1, _, _, _, 1, _, _, _, 1, 5],
                  **each(span(4, 11), [1, _, _, _, _, _, _, _, 1, 5]),
                  12: [1, _, _, _, _, _, _, _, A(1), A(5)],
                  **each(span(13, 14), [1, _, _, _, _, _, _, _, 1, 5]),
                  15: [5, 4, 3, 4, 5, _, _, _, 5, 1, 2, 3, 4, 3, 2, 3],
                  16: [5, _, _, _, _, _, _, _, 5, 1, 2, 3, 4, 3, 2, 3],
                  17: [5, _, _, _, _, _, _, _, 5, 1], 18: [A(5), _, _, _, _, _, _, _, 5, 1],
                  **each(span(19, 22), [5, _, _, _, _, _, _, _, 5, 1]),
                  **each(span(23, 24), [5, _, _, _, _, _, _, _, A(5), A(1)]),
                  **each(span(25, 28), [5, _, _, _, _, _, _, _, 5, 1])},
            "L": {1: [5, 4, 3, 4, 5, _, _, _, 5, 1, 2, 3, 4, 3, 2, 3],
                  2: [5, _, _, _, 5, _, _, _, 5, 1, _, _, 4], 3: [5, _, _, _, 5, _, _, _, 5, 1],
                  **each(span(4, 6), [5, _, _, _, _, _, _, _, 5, 1]),
                  7: [5, _, _, _, _, _, _, _, A(5), A(1)],
                  **each(span(8, 9), [5, _, _, _, _, _, _, _, 5, 1]),
                  10: [5, _, _, _, _, _, _, _, 5],
                  **each(span(11, 14), [5, _, _, _, _, _, _, _, 5, 1]),
                  15: [1, 2, 3, 2, 1, _, _, _, 1, 5, 4, 3, 2, 3, 4, 3],
                  16: [1, _, _, _, _, _, _, _, 1, 5, 4, 3, 2, 3, 4, 3],
                  **each(span(17, 22), [1, _, _, _, _, _, _, _, 1, 5]),
                  23: [A(1), _, _, _, _, _, _, _, 1, 5], 24: [A(1), _, _, _, _, _, _, _, 1],
                  **each(span(25, 28), [1, _, _, _, _, _, _, _, 1, 5])},
        },
        "below": {"R": spans((7, 12), (18, 24)), "L": spans((1, 7), (23, 28))},
        "rh_staff": rh_staves(spans((1, 5), (25, 28)),
                              {6: "b" * 9 + "t" * 7, 23: "t" * 9 + "b" * 7, 24: "t" * 9 + "b" * 7}),
        # The book prints the fingers' name over the first measure.
        "first": [TEMPO_MARK, words("(3-4-5)", "above", 1, italic=False)],
        "final": {"fingers": {"R": 1, "L": 5}},
    },
    {   # Book pp. 28-29.
        "number": 24,
        "common_time": True, "beam": 8,
        "up": [2, 1, 2, 0, 2, 1, 2, 0, 2, 1, 2, 0, 6, 4, 5, 3],                # E D E C (x3) B G A F
        "down": [-2, 0, -1, 0, -2, 0, -1, 0, -2, 0, -1, 0, -5, -3, -4, -2],    # E G F G (x3) B D C E
        "fingers": {
            "R": {1: [3, 2, 3, 1, 3, _, _, _, 3, _, _, _, 5, 3, 4, 2],
                  **each(span(2, 3), [3, 2, 3, 1, _, _, _, _, _, _, _, _, 5, 3, 4, 2]),
                  4: [3, _, _, _, _, _, _, _, _, _, _, _, 5, 3, 4, 2],
                  **each(span(5, 14), [3, _, _, _, _, _, _, _, _, _, _, _, 5]),
                  6: [A(3), _, _, _, _, _, _, _, _, _, _, _, 5],
                  12: [3, _, _, _, _, _, _, _, _, _, _, _, A(5)],
                  **each(span(15, 16), [3, 5, 4, 5, _, _, _, _, _, _, _, _, 1, 3, 2, 4]),
                  17: [3, 5, _, _, _, _, _, _, _, _, _, _, 1, 3, 2, 4],
                  **each(span(18, 28), [3, 5, _, _, _, _, _, _, _, _, _, _, 1, 3]),
                  18: [A(3), A(5), _, _, _, _, _, _, _, _, _, _, 1, 3],
                  **each(span(23, 24), [3, 5, _, _, _, _, _, _, _, _, _, _, A(1), A(3)])},
            "L": {1: [3, 4, 3, 5, 3, _, _, _, 3, _, _, _, 1, 3, 2, 4],
                  **each(span(2, 3), [3, 4, 3, 5, _, _, _, _, _, _, _, _, 1, 3, 2, 4]),
                  4: [3, _, _, _, _, _, _, _, _, _, _, _, 1, 3, 2, 4],
                  **each(span(5, 14), [3, _, _, _, _, _, _, _, _, _, _, _, 1]),
                  **each(span(15, 16), [3, 1, 2, 1, _, _, _, _, _, _, _, _, 5, 3, 4, 2]),
                  17: [3, 1, _, _, _, _, _, _, _, _, _, _, 5, 3, 4, 2],
                  **each(span(18, 28), [3, 1, _, _, _, _, _, _, _, _, _, _, 5, 3]),
                  **each(span(23, 24), [A(3), A(1), _, _, _, _, _, _, _, _, _, _, 5, 3])},
        },
        "below": {"R": spans((6, 12), (18, 24)), "L": spans((1, 7), (23, 28))},
        "rh_staff": rh_staves(spans((1, 5), (25, 28)),
                              {6: "b" * 12 + "t" * 4, 23: "t" * 12 + "b" * 4, 24: "t" * 12 + "b" * 4}),
        "first": [TEMPO_MARK, words("(3-4-5)", "above", 1, italic=False)],
        "final": {"fingers": {"R": 1, "L": 5}},
    },
    {   # Book pp. 30-31.
        "number": 25,
        "common_time": True, "beam": 8,
        "up": [0, 1, 2, 0, 1, 2, 3, 1, 2, 3, 4, 3, 2, 4, 3, 2],                 # C D E C D E F D E F G F E G F E
        "down": [0, -1, -2, 0, -1, -2, -3, -1, -2, -3, -4, -2, -3, -4, -3, -2],  # G F E G F E D F E D C E D C D E
        "fingers": {
            "R": {1: [1, 2, 3, 1, 2, _, _, _, 3, _, _, _, 3, 5, 4, 3],
                  2: [1, _, _, _, 2, _, _, _, 3, _, _, _, 3, 5, 4, 3],
                  **each(span(3, 4), [1, _, _, _, 2, _, _, _, 3, _, _, _, _, 5, 4, 3]),
                  **each([5, 7], [1, _, _, _, 2, _, _, _, 3, _, _, _, _, _, 4, 3]),
                  6: [1, _, _, _, 2, _, _, _, B(3), _, _, _, _, _, B(4), B(3)],
                  **each(span(8, 13), [1, _, _, _, _, _, _, _, _, _, _, _, _, _, 4, 3]),
                  12: [1, _, _, _, _, _, _, _, _, _, _, _, _, _, A(4), A(3)],
                  14: [1, _, _, _, _, _, _, _, _, _, _, _, _, _, 3, 2],
                  15: [5, 4, 3, _, _, _, _, 4, _, _, _, 3, 2, 1, 3, 4],
                  16: [5, _, _, 5, _, _, _, 4, _, _, _, 3, _, 1, 3, 4],
                  17: [5, _, _, _, _, _, _, 4, _, _, _, 3, _, 1, 3, 4],
                  18: [A(5), _, _, _, _, _, _, _, _, _, _, _, _, 1, 3, 4],
                  19: [5, _, _, _, _, _, _, 4, _, _, _, _, _, 1, 3, 4],
                  **each(span(20, 28), [5, _, _, _, _, _, _, _, _, _, _, _, _, _, 3, 4]),
                  24: [5, _, _, _, _, _, _, _, _, _, _, _, _, _, A(3), A(4)]},
            "L": {1: [5, 4, 3, 5, 4, _, _, _, 3, _, _, _, 3, 1, 3, 4],
                  2: [5, _, _, _, 4, _, _, _, 3, _, _, _, 3, 1, 3, 4],
                  **each(span(3, 4), [5, _, _, _, 4, _, _, _, 3, _, _, _, _, 1, 3, 4]),
                  **each([5, 7], [5, _, _, _, 4, _, _, _, 3, _, _, _, _, _, 3, 4]),
                  6: [5, _, _, _, _, _, _, _, A(3), _, _, _, _, _, A(3), A(4)],
                  **each(span(8, 14), [5, _, _, _, _, _, _, _, _, _, _, _, _, _, 3, 4]),
                  15: [1, 2, 3, _, _, _, _, 2, _, _, _, _, 4, 5, 4, 3],
                  16: [1, _, _, 1, _, _, _, 2, _, _, _, 3, _, 5, 4, 3],
                  **each(span(17, 18), [1, _, _, _, _, _, _, 2, _, _, _, 3, _, 5, 4, 3]),
                  19: [1, _, _, _, _, _, _, 2, _, _, _, _, _, 5, 4, 3],
                  **each([20, 21, 22, 23, 24, 27], [1]),
                  28: [1, _, _, _, _, _, _, _, _, _, _, _, _, _, 3, 2]},
        },
        "below": {"R": spans((7, 12), (18, 24)), "L": spans((1, 6), (25, 28))},
        "rh_staff": rh_staves(spans((1, 5), (25, 28)), {6: "b" * 8 + "t" * 8, 24: "t" * 8 + "b" * 8}),
        "first": [TEMPO_MARK, words("(1-2-3-4-5)", "above", 1, italic=False)],
        "final": {"fingers": {"R": 1, "L": 5}},
    },
    {   # Book pp. 32-33.
        "number": 26,
        "common_time": True, "beam": 8,
        "up": [2, 3, 4, 2, 1, 2, 3, 1, 0, 1, 2, 0, 5, 4, 5, 4],                 # E F G E D E F D C D E C A G A G
        "down": [0, -2, -1, 0, -1, -3, -2, -1, -2, -4, -3, -2, -3, -4, -3, -4],  # G E F G F D E F E C D E D C D C
        "fingers": {
            "R": {1: [3, 4, 5, 3, 2, 3, 4, 2, 1, 2, 3, 1, 5, 4, 5, 4],
                  **each(span(2, 11), [3, _, _, _, 2, _, _, _, 1, _, _, _, 5]),
                  6: [3, _, _, _, 2, _, _, _, 1, _, _, _, B(5)],
                  12: [3, _, _, _, 2, _, _, _, 1],
                  **each(span(13, 14), [3, _, _, _, _, _, _, _, 1]),
                  15: [5, 3, 4, 5, 4, 2, _, _, 3, 1, _, _, 2, 1],
                  **each(span(16, 17), [5, 3, _, _, 4, 2, _, _, 3, 1, _, _, 2, 1]),
                  18: [A(5), A(3), _, _, A(4), A(2), _, _, 3, 1, _, _, 2, 1],
                  **each(span(19, 27), [5, _, _, _, 4, _, _, _, 3, _, _, _, 2]),
                  24: [5, _, _, _, 4, _, _, _, A(3), _, _, _, A(2)],
                  28: [5, _, _, _, 4, _, _, _, 3, _, _, _, 2, _, 3, 2]},
            "L": {1: [3, 2, 1, 3, 4, 3, 2, 4, 5, 4, 3, 5, 1, 2, 1, 2],
                  2: [3, _, _, _, 4, _, _, _, 5, 4, 3, _, 1],
                  **each(span(3, 11), [3, _, _, _, 4, _, _, _, 5, _, _, _, 1]),
                  12: [3, _, _, _, 4, _, _, _, 5],
                  **each(span(13, 14), [3, _, _, _, _, _, _, _, 5]),
                  15: [1, 3, 2, 1, 2, 4, 3, 2, 3, 5, _, _, 4, 5],
                  **each(span(16, 18), [1, 3, _, _, 2, 4, _, _, 3, 5, _, _, 4, 5]),
                  **each(span(19, 27), [1, _, _, _, 2, _, _, _, 3, _, _, _, 4]),
                  **each(span(23, 24), [A(1), _, _, _, A(2), _, _, _, 3, _, _, _, 4]),
                  28: [1, _, _, _, 2, _, _, _, 3, _, _, _, 4, _, 3, 4]},
        },
        "below": {"R": spans((7, 11), (18, 24)), "L": spans((1, 6), (23, 28))},
        "rh_staff": rh_staves(spans((1, 5), (25, 28)), {6: "b" * 12 + "t" * 4, 24: "t" * 8 + "b" * 8}),
        "first": [TEMPO_MARK, words("(1-2-3-4-5)", "above", 1, italic=False)],
        "final": {"fingers": {"R": 1, "L": 5}},
    },
    {   # Book pp. 34-35. The "(1-2-3-4-5)" is part of the text line above the music.
        "number": 27,
        "common_time": True, "beam": 8,
        "up": [2, 3, 1, 2, 0, 2, 3, 4, 5, 4, 5, 4, 5, 4, 3, 2],                 # E F D E C E F G A G A G A G F E
        "down": [0, -1, 0, -2, -1, -2, -3, -4, -5, -4, -5, -4, -5, -4, -3, -2],  # G F G E F E D C B C B C B C D E
        "fingers": {
            "R": {1: [3, 4, 2, 3, 1, 2, 3, 4, 5, 4, _, _, 5, 4, 3, 2],
                  2: [3, 4, 2, 3, 1, 2, _, _, 5, 4, _, _, 5],
                  3: [3, _, _, _, 1, 2, _, _, 5, 4],
                  **each(span(4, 14), [3, _, _, _, 1, 2, _, _, 5]),
                  6: [3, _, _, _, 1, 2, _, _, B(5), B(4)],
                  11: [3, _, _, _, 1, 2, _, _, A(5)],
                  15: [5, 4, 5, 3, 5, 4, 3, 2, 1],
                  16: [5, 4, 5, 3, 5, 4, _, _, 1],
                  17: [5, _, _, 3, 5, 4, _, _, B(1)],
                  18: [A(5), _, _, A(3), A(5), A(4), _, _, 1],
                  **each(span(19, 21), [5, _, _, 3, 5, 4, _, _, 1]),
                  **each(span(22, 28), [5, _, _, 3, 5, _, _, _, 1]),
                  23: [5, _, _, 3, 5, _, _, _, A(1)]},
            "L": {1: [3, 2, 4, 3, 5, 4, 3, 2, 1, 2, _, _, 1, 2, 3, 4],
                  2: [3, 2, 4, 3, 5, 4, 3, 2, 1, 2, _, _, 1],
                  3: [3, _, _, _, 5, 4, _, _, 1, 2],
                  **each(span(4, 14), [3, _, _, _, 5, 4, _, _, 1]),
                  15: [1, 2, 1, 3, 1, 2, 3, 4, 5],
                  16: [1, 2, 1, 3, 1, 2, _, _, 5],
                  **each(span(17, 20), [1, _, _, 3, 1, 2, _, _, 5]),
                  **each(span(21, 28), [1, _, _, 3, 1, _, _, _, 5]),
                  **each(span(22, 23), [1, _, _, 3, 1, _, _, _, B(5)])},
        },
        "below": {"R": spans((7, 11), (18, 23)), "L": spans((1, 6), (24, 28))},
        "rh_staff": rh_staves(spans((1, 5), (24, 28)), {6: "b" * 8 + "t" * 8, 23: "t" * 8 + "b" * 8}),
        "first": [TEMPO_MARK],
    },
    {   # Book pp. 36-37.
        "number": 28,
        "common_time": True, "beam": 8,
        "up": [0, 2, 1, 2, 0, 2, 1, 2, 0, 5, 4, 5, 3, 4, 2, 3],                 # C E D E (x2) C A G A F G E F
        "down": [0, -2, -1, -2, 0, -2, -1, -2, 0, -5, -4, -5, -3, -4, -2, -3],  # G E F E (x2) G B C B D C E D
        "fingers": {
            "R": {**each(span(1, 2), [1, 3, 2, 3, 1, _, _, _, 1, 5, 4, 5, 3, 4, 2, 3]),
                  3: [1, 3, _, _, 1, _, _, _, 1, 5, 4, 5, 3, 4, 2, 3],
                  4: [1, 3, _, _, _, _, _, _, 1, 5, _, _, 3, 4, 2, 3],
                  **each(span(5, 14), [1, 3, _, _, _, _, _, _, 1, 5]),
                  12: [1, 3, _, _, _, _, _, _, A(1), A(5)],
                  15: [5, 3, 4, 3, 5, _, _, _, 5, 1, 2, 1, 3, 2, 4, 3],
                  16: [5, 3, 4, 3, 5, _, _, _, 5, 1, 2, _, 3, _, 4],
                  17: [5, 3, _, _, _, _, _, _, 5, 1, 2, _, 3, _, 4],
                  **each(span(18, 28), [5, 3, _, _, _, _, _, _, 5, 1]),
                  18: [A(5), A(3), _, _, _, _, _, _, 5, 1],
                  20: [5, 3],
                  24: [5, 3, _, _, _, _, _, _, A(5), A(1)]},
            "L": {**each(span(1, 2), [5, 3, 4, 3, 5, _, _, _, 5, 1, 2, 1, 3, 2, 4, 3]),
                  3: [5, 3, _, _, 5, _, _, _, _, 1, 2, 1, 3, 2, 4, 3],
                  4: [5, 3, _, _, _, _, _, _, _, 1, _, _, 3, 2, 4, 3],
                  **each(span(5, 14), [5, 3, _, _, _, _, _, _, 5, 1]),
                  7: [5, 3, _, _, _, _, _, _, A(5), A(1)],
                  15: [1, 3, 2, 3, 1, _, _, _, 1, 5, 4, 5, 3, 4, 2, 3],
                  16: [1, 3, 2, 3, 1, _, _, _, 1, 5, 4, _, 3, _, 2],
                  17: [1, 3, _, _, _, _, _, _, 1, 5, 4, _, 3, _, 2],
                  **each(span(18, 28), [1, 3, _, _, _, _, _, _, 1, 5]),
                  23: [1, 3, _, _, _, _, _, _, B(1), B(5)],
                  24: [A(1), A(3), _, _, _, _, _, _, 1, 5]},
        },
        "below": {"R": spans((7, 12), (18, 24)), "L": spans((1, 7), (24, 28))},
        "rh_staff": rh_staves(spans((1, 5), (25, 28)), {6: "b" * 9 + "t" * 7, 24: "t" * 9 + "b" * 7}),
        "first": [TEMPO_MARK, words("(3-4-5)", "above", 1, italic=False)],
    },
    {   # Book pp. 38-39.
        "number": 29,
        "common_time": True, "beam": 8,
        "up": [0, 1, 0, 2, 1, 2, 1, 3, 2, 3, 2, 4, 3, 4, 3, 4],                     # C D C E D E D F E F E G F G F G
        "down": [0, -1, 0, -2, -1, -2, -1, -3, -2, -3, -2, -4, -3, -2, -3, -2],    # G F G E F E F D E D E C D E D E
        # The last bar ends on D, not E, to lead back to C for the repeat.
        "measure_notes": {28: [0, -1, 0, -2, -1, -2, -1, -3, -2, -3, -2, -4, -3, -2, -3, -4]},
        "fingers": {
            "R": {1: [1, 2, 1, 3, 2, 3, 2, 4, 3, _, 3, _, 4, 5],
                  **each(span(2, 11), [1, _, _, _, 2, _, _, _, 3, _, _, _, 4, 5]),
                  6: [1, _, _, _, 2, _, _, _, B(3), _, _, _, B(4), B(5)],
                  12: [B(1), _, _, _, B(2), _, _, _, 3, _, _, _, 4],
                  13: [1, _, _, _, 2, _, _, _, 3, _, _, _, 4],
                  14: [1, _, _, _, 2, _, _, _, 3, _, _, _, 3, 4, 3, 4],
                  **each(span(15, 28), [5, _, _, _, 4, _, _, _, 3, _, _, 1, 3, 4]),
                  17: [A(5), _, _, _, A(4), _, _, _, 3, _, _, 1, 3, 4],
                  23: [5, _, _, _, 4, _, _, _, A(3), _, _, A(1), A(3), A(4)]},
            "L": {1: [5, 4, 5, 3, 4, 3, 4, 2, 3, _, 3, _, 2, 1],
                  **each(span(2, 11), [5, _, _, _, 4, _, _, _, 3, _, _, _, 2, 1]),
                  12: [5, _, _, _, 4, _, _, _, 3, _, _, _, 2],
                  13: [5, _, _, _, 4, _, _, _, 3, _, _, _, 2],
                  14: [5, _, _, _, 4, _, _, _, 3, _, _, _, 3, 2, 3, 2],
                  **each(span(15, 27), [1, _, _, _, 2, _, _, _, 3, _, _, 5, 4, 3]),
                  **each(span(22, 23), [A(1), _, _, _, A(2), _, _, _, 3, _, _, 5, 4, 3]),
                  28: [1, _, _, _, 2, _, _, _, 3, _, _, 5, 3, 2]},
        },
        "below": {"R": spans((7, 11), (17, 23)), "L": spans((1, 6), (22, 28))},
        "rh_staff": rh_staves(spans((1, 5), (24, 28)), {6: "b" * 8 + "t" * 8, 23: "t" * 11 + "b" * 5}),
        "first": [TEMPO_MARK],
    },
    {   # Book pp. 40-41. The descent has 13 measures.
        "number": 30,
        "common_time": True, "beam": 8,
        "up": [0, 1, 0, 1, 0, 1, 0, 3, 6, 5, 6, 5, 6, 5, 6, 4],                     # C D (x3) C F B A (x3) B G
        "down": [0, -1, 0, -1, 0, -1, 0, -2, -5, -4, -5, -4, -5, -4, -5, -3],      # G F (x3) G E B C (x3) B D
        "down_count": 13,
        # The last bar ends on E, not F, to lead back to C for the repeat.
        "measure_notes": {27: [0, -1, 0, -1, 0, -1, 0, -2, -5, -4, -5, -4, -5, -4, -5, -4]},
        "fingers": {
            "R": {**each(span(1, 6), [1, 2, _, _, _, _, 1, 2, 5, 4, _, _, _, _, 5, 3]),
                  **each(span(5, 6), [1, 2, _, _, _, _, 1, 2, B(5), B(4), _, _, _, _, B(5), B(3)]),
                  7: [1, 2, _, _, _, _, 1, 2, 5, 4],
                  **each(span(8, 14), [1, _, _, _, _, _, _, _, 5]),
                  **each(span(10, 12), [1, _, _, _, _, _, _, _, A(5)]),
                  **each(span(15, 16), [5, 4, _, _, _, _, 5, 3, 1, 2, _, _, _, _, 1, 3]),
                  **each(span(17, 18), [5, _, _, _, _, _, 5, 3, B(1), _, _, _, _, _, B(1), B(3)]),
                  19: [5, _, _, _, _, _, 5, 3, B(1)],
                  **each(span(20, 21), [5, _, _, _, _, _, 5, 3, 1]),
                  **each(span(22, 26), [5, _, _, _, _, _, _, _, 1]),
                  **each(span(23, 24), [5, _, _, _, _, _, _, _, A(1)]),
                  27: [5, _, _, _, _, _, _, _, 1, _, _, _, _, _, 1, 3]},
            "L": {**each(span(1, 6), [5, 4, _, _, _, _, 5, 3, 1, 2, _, _, _, _, 1, 3]),
                  7: [5, 4, _, _, _, _, 5, 3, A(1), A(2)],
                  **each(span(8, 14), [5, _, _, _, _, _, _, _, 1]),
                  **each(span(15, 16), [1, 2, _, _, _, _, 1, 2, 5, 4, _, _, _, _, 5, 3]),
                  **each(span(17, 18), [1, _, _, _, _, _, 1, 2, 5, _, _, _, _, _, 5, 3]),
                  **each(span(19, 26), [1, _, _, _, _, _, 1, 2, 5]),
                  22: [A(1), _, _, _, _, _, A(1), A(2), 5],
                  27: [1, _, _, _, _, _, 1, 2, 5, _, _, _, _, _, 5, 3]},
        },
        "below": {"R": spans((7, 12), (20, 24)), "L": spans((1, 7), (22, 27))},
        "rh_staff": rh_staves(spans((1, 4), (25, 27)), {5: "b" * 8 + "t" * 8, 6: "b" * 8 + "t" * 8,
                                                        23: "t" * 8 + "b" * 8, 24: "t" * 8 + "b" * 8}),
        "first": [TEMPO_MARK],
        "final": {"fingers": {"R": 1, "L": 5}},
    },
]


# ---- MusicXML -------------------------------------------------------------
# One piano part on a grand staff: treble staff 1, bass staff 2. Right hand is
# voice 1 (stems up), left hand voice 5 (stems down, on the bass staff).
def body(ex, start):
    """The measures before the final note, for one hand (lists of diatonic steps)."""
    first = start + ex.get("up_start", 0)
    measures = [[first + k + o for o in ex["up"]] for k in range(ex.get("up_count", 14))]
    top = start + ex.get("down_top", 18)
    measures += [[top - k + o for o in ex["down"]] for k in range(ex.get("down_count", 14))]
    for m, steps in ex.get("measure_notes", {}).items():
        measures[m - 1] = [measures[m - 1][0] + o for o in steps]
    return measures


def beam_xml(i, group):
    """Beam a sixteenth in groups of `group` notes, the second beam in fours."""
    def state(k, n):
        return "begin" if k % n == 0 else "end" if k % n == n - 1 else "continue"
    return (f'<beam number="1">{state(i, group)}</beam>'
            f'<beam number="2">{state(i, 4)}</beam>')


def note_xml(ex, step, hand, m, i, finger, staff):
    voice, stem = ("1", "up") if hand == "R" else ("5", "down")
    fx = ""
    if finger:
        place = "below" if m in ex["below"][hand] else "above"
        if isinstance(finger, tuple):
            finger, place = finger
        fx = ("<notations><technical>"
              f'<fingering placement="{place}">{finger}</fingering>'
              "</technical></notations>")
    return (f"      <note>{pitch_xml(step)}<duration>1</duration>"
            f"<voice>{voice}</voice><type>16th</type><stem>{stem}</stem>"
            f"<staff>{staff}</staff>"
            f"{beam_xml(i, ex.get('beam', 4))}"
            f"{fx}</note>")


def part_xml(ex):
    rh, lh = body(ex, RH_START), body(ex, LH_START)
    fr, fl = ex["fingers"]["R"], ex["fingers"]["L"]
    back = f"      <backup><duration>{2 * DIVISIONS}</duration></backup>"
    time = ('<time symbol="common"><beats>4</beats><beat-type>4</beat-type></time>'
            if ex.get("common_time") else "<time><beats>2</beats><beat-type>4</beat-type></time>")
    out = ['  <part id="P1">']
    for m in range(1, len(rh) + 1):
        out.append(f'    <measure number="{m}">')
        if m == 1:
            out.append("      <attributes>"
                       f"<divisions>{DIVISIONS}</divisions>"
                       "<key><fifths>0</fifths></key>"
                       f"{time}"
                       "<staves>2</staves>"
                       '<clef number="1"><sign>G</sign><line>2</line></clef>'
                       '<clef number="2"><sign>F</sign><line>4</line></clef>'
                       "</attributes>")
            out.extend(ex["first"])
        out.extend(ex.get("words", {}).get(m, []))
        n = len(rh[m - 1])
        f = fr.get(m, [])
        staves = ex["rh_staff"].get(m, [1] * n)[:n]
        assert len(staves) == n and len(f) <= n, (ex["number"], m)
        for i, s in enumerate(rh[m - 1]):
            out.extend(ex.get("at", {}).get((m, i), []))
            out.append(note_xml(ex, s, "R", m, i, f[i] if i < len(f) else None, staves[i]))
        out.append(f"      <backup><duration>{n}</duration></backup>")
        f = fl.get(m, [])
        lstaves = ex.get("lh_staff", {}).get(m, [2] * n)[:n]
        assert len(lstaves) == n and len(f) <= n, (ex["number"], m)
        for i, s in enumerate(lh[m - 1]):
            out.append(note_xml(ex, s, "L", m, i, f[i] if i < len(f) else None, lstaves[i]))
        if m == ex.get("up_count", 14):
            out.append('      <barline location="right"><bar-style>light-light</bar-style></barline>')
        if m == len(rh):
            out.append('      <barline location="right"><bar-style>light-heavy</bar-style>'
                       '<repeat direction="backward"/></barline>')
        out.append("    </measure>")

    # Final measure, after the repeat: both hands' C as half notes on the bass
    # staff (in No. 20, a chord).
    final = ex.get("final", {})
    out.append(f'    <measure number="{len(rh) + 1}">')
    if final.get("margin_note"):
        out.append('      <direction placement="above" id="margin-note-1"><direction-type>'
                   f'<words font-size="8">{final["margin_note"]}</words>'
                   "</direction-type><staff>1</staff></direction>")

    def fingering(hand, place):
        printed = final.get("fingers")
        if printed:
            text = printed[hand]
        elif final.get("editorial_fingers"):
            text = f"({final['editorial_fingers'][hand]})"
        else:
            return ""
        return ("<notations><technical>"
                f'<fingering placement="{place}">{text}</fingering>'
                "</technical></notations>")

    def chord(hand, start, voice, stem, place):
        steps = final.get("notes", {}).get(hand, [0])
        return [f"      <note>{'<chord/>' if j else ''}{pitch_xml(start + o)}"
                f"<duration>{2 * DIVISIONS}</duration>"
                f"<voice>{voice}</voice><type>half</type><stem>{stem}</stem><staff>2</staff>"
                f"{'' if j else fingering(hand, place)}</note>"
                for j, o in enumerate(steps)]
    out.extend(chord("R", RH_START, 1, "up", "above"))
    out.append(back)
    out.extend(chord("L", LH_START, 5, "down", "below"))
    out.append('      <barline location="right"><bar-style>light-heavy</bar-style></barline>')
    out.append("    </measure>")
    out.append("  </part>")
    return "\n".join(out)


def musicxml(ex):
    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN"'
        ' "http://www.musicxml.org/dtds/partwise.dtd">',
        '<score-partwise version="4.0">',
        f"  <work><work-title>Hanon No. {ex['number']}</work-title></work>",
        f'  <identification><creator type="composer">{COMPOSER}</creator></identification>',
        "  <part-list>",
        '    <score-part id="P1"><part-name print-object="no">Piano</part-name>'
        '<score-instrument id="P1-I1"><instrument-name>Piano</instrument-name></score-instrument>'
        "</score-part>",
        "  </part-list>",
        part_xml(ex),
        "</score-partwise>", "",
    ])


def main(outdir):
    scores = Path(outdir) / "scores"
    scores.mkdir(exist_ok=True)
    for ex in EXERCISES:
        name = f"Hanon-{ex['number']:02d}.musicxml"
        data = musicxml(ex).encode("utf-8")
        (scores / name).write_bytes(data)
        print(f"wrote scores/{name} ({len(data)} bytes)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
