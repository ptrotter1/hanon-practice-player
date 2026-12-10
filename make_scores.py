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


# ---- Nos. 31 on: written measure by measure ------------------------------
# From No. 31 the exercises leave the shape of Nos. 1-30: other time
# signatures, a first measure to repeat several times, 8va passages, held
# notes, halves that end separately. Each is built by a function below as a
# list of measures, each with the right hand's and the left hand's notes.
# A note is a dict:
#   step:   diatonic step (step_of), or None for a rest; a list for a chord
#   dur:    length in divisions (a sixteenth = 1); type, dot: as printed
#   staff:  1 treble, 2 bass
#   finger: the printed finger, or (finger, "above"/"below") to place it
#   place:  where the measure's fingers are printed ("above"/"below")
#   beam:   MusicXML beam states for levels 1 and 2, e.g. ("begin", "begin")
#   before, after: directions written before or after the note
# A measure is a dict: R, L (notes), first (directions at its start),
# right (its right barline), left (its left barline), attributes (extra
# <attributes> content, e.g. a new time signature).

def beams(n, group, sub):
    """Beam states for n sixteenths in groups of `group`, second beam in `sub`."""
    def st(k, g):
        if g == 1:
            return None
        return "begin" if k % g == 0 else "end" if k % g == g - 1 else "continue"
    return [(st(i, group), st(i, sub)) for i in range(n)]


def figure(steps, fingers, staves, place, beam=(12, 4), dur=1, typ="16th"):
    """A measure's notes for one hand: steps, the printed fingers (_ = none),
    staves as a string of t/b, where its fingers are printed."""
    fingers = list(fingers) + [None] * (len(steps) - len(fingers))
    staves = staves if len(staves) == len(steps) else staves[0] * len(steps)
    bs = beams(len(steps), *beam)
    return [{"step": s, "dur": dur, "type": typ, "staff": 1 if t == "t" else 2,
             "finger": f, "place": place, "beam": b}
            for s, f, t, b in zip(steps, fingers, staves, bs)]


def note2_xml(n, hand):
    voice, stem = ("1", "up") if hand == "R" else ("5", "down")
    voice = n.get("voice", voice)
    out = list(n.get("before", []))
    steps = n["step"] if isinstance(n["step"], list) else [n["step"]]
    for j, st in enumerate(steps):
        # A key held down without striking it (No. 37) sounds at velocity 0.
        x = ('      <note dynamics="0">' if n.get("silent") else "      <note>") + ("<chord/>" if j else "")
        x += "<rest/>" if st is None else pitch_xml(st)
        x += f"<duration>{n['dur']}</duration>"
        if n.get("tie") and st is not None:
            x += "".join(f'<tie type="{t}"/>' for t in n["tie"])
        x += f"<voice>{voice}</voice><type>{n['type']}</type>" + "<dot/>" * n.get("dot", 0)
        if st is not None and n.get("stem", stem):
            x += f"<stem>{n.get('stem', stem)}</stem>"
        x += f"<staff>{n['staff']}</staff>"
        if not j and n.get("beam"):
            x += "".join(f'<beam number="{k}">{b}</beam>' for k, b in enumerate(n["beam"], 1) if b)
        nots = ""
        if n.get("tie") and st is not None:
            nots += "".join(f'<tied type="{t}"/>' for t in n["tie"])
        if not j and n.get("finger") is not None:
            f, place = n["finger"], n.get("place", "above")
            if isinstance(f, tuple):
                f, place = f
            nots += f'<technical><fingering placement="{place}">{f}</fingering></technical>'
        if n.get("chord_fingers"):
            # Printed beside the chord, as the book does: no placement.
            nots += f'<technical><fingering>{n["chord_fingers"][j]}</fingering></technical>'
        if nots:
            x += f"<notations>{nots}</notations>"
        out.append(x + "</note>")
    out.extend(n.get("after", []))
    return out


def part2_xml(ex):
    out = ['  <part id="P1">']
    for m, meas in enumerate(ex["measures"], 1):
        out.append(f'    <measure number="{m}">')
        if meas.get("left"):
            out.append(f'      <barline location="left">{meas["left"]}</barline>')
        if m == 1:
            out.append("      <attributes>"
                       f"<divisions>{DIVISIONS}</divisions>"
                       "<key><fifths>0</fifths></key>"
                       f"{ex['time']}"
                       "<staves>2</staves>"
                       '<clef number="1"><sign>G</sign><line>2</line></clef>'
                       '<clef number="2"><sign>F</sign><line>4</line></clef>'
                       "</attributes>")
        elif meas.get("attributes"):
            out.append(f"      <attributes>{meas['attributes']}</attributes>")
        out.extend(meas.get("first", []))
        r_len = sum(n["dur"] for n in meas["R"])
        l_len = sum(n["dur"] for n in meas["L"])
        assert r_len == l_len == meas.get("length", ex["length"]), (ex["number"], m, r_len, l_len)
        for n in meas["R"]:
            out.extend(note2_xml(n, "R"))
        out.append(f"      <backup><duration>{r_len}</duration></backup>")
        for n in meas["L"]:
            out.extend(note2_xml(n, "L"))
        for hand in ("R", "L"):
            if meas.get(hand + "2"):
                out.append(f"      <backup><duration>{l_len}</duration></backup>")
                for n in meas[hand + "2"]:
                    out.extend(note2_xml(n, hand))
        if meas.get("right"):
            out.append(f'      <barline location="right">{meas["right"]}</barline>')
        out.append("    </measure>")
    out.append("  </part>")
    return "\n".join(out)


def musicxml2(ex):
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
        part2_xml(ex),
        "</score-partwise>", "",
    ])


def mm_mark(lo, hi, parens=True):
    """The book's metronome mark, as text (see TEMPO_MARK); playback starts at lo."""
    text = f"M.M. ♩ = {lo} to {hi}."
    return ('      <direction placement="above"><direction-type>'
            f"<words>{'(' + text + ')' if parens else text}</words>"
            f'</direction-type><staff>1</staff><sound tempo="{lo}"/></direction>')


def rest(dur, typ, staff, dot=0):
    return {"step": None, "dur": dur, "type": typ, "staff": staff, "dot": dot}


FINAL_BAR = "<bar-style>light-heavy</bar-style>"
DOUBLE_BAR = "<bar-style>light-light</bar-style>"


def no31():
    """Book pp. 42-43. Two halves, each ending on its own: 14 measures up and
    a dotted half note, then 14 down and a final chord. 3/4 in sixteenths; the
    right hand a tenth above the left. Each figure is an octave and the notes
    under (going up) or over (coming down) its upper (lower) note."""
    up = [0, 7, 6, 7, 5, 7, 4, 7, 3, 7, 2, 7]
    down = [-o for o in up]
    rh0, lh0 = step_of(3, 2), step_of(2, 0)          # E3, C2
    rh1, lh1 = step_of(6, 2), step_of(5, 0)          # E6, C5
    R_UP = {1: [1, 5, 4, 5, 3, 5, 2, 5, 1, 5, 1, 5], 2: [1, 5, 4, 5, 3, 5, 2, 5, 1, 5, 1, 5],
            **each(span(3, 4), [_, _, 4, _, 3, _, 2, _, 1, _, 1]),
            **each(span(5, 11), [1, _, 4, _, 3, _, 2, _, 1, _, 1]),
            **each(span(12, 14), [1])}
    R_UP_BELOW = span(3, 8)
    L_UP = {1: [5, 1, 2, 1, 3, _, 4, _, 5, _, 5], **each(span(2, 7), [5, 1, 2, _, 3, _, 4, _, 5, _, 5]),
            **each(span(8, 11), [5, _, 2, _, 3, _, 4, _, 5, _, 5]), **each(span(12, 14), [5])}
    L_UP_BELOW = {*span(1, 7), *span(12, 14)}
    R_UP_STAVES = {1: "btttttttbtbt", 2: "btttttttttbt", 3: "bttttttttttt", 4: "bttttttttttt"}
    L_UP_STAVES = {12: "bttttttttttt", 13: "bttttttttttt", 14: "t"}
    measures = []
    for k in range(14):
        m = k + 1
        measures.append({
            "R": figure([rh0 + k + o for o in up], R_UP.get(m, []), R_UP_STAVES.get(m, "t"),
                        "below" if m in R_UP_BELOW else "above"),
            "L": figure([lh0 + k + o for o in up], L_UP.get(m, []), L_UP_STAVES.get(m, "b"),
                        "below" if m in L_UP_BELOW else "above"),
        })
    measures[0]["first"] = [mm_mark(60, 108)]
    # The first half ends on C: the hands' dotted half notes on the treble staff.
    measures.append({"R": [{"step": step_of(5, 0), "dur": 12, "type": "half", "dot": 1, "staff": 1}],
                     "L": [{"step": step_of(4, 0), "dur": 12, "type": "half", "dot": 1, "staff": 1}],
                     "right": DOUBLE_BAR})
    R_DOWN = {16: [5, 1, 2, _, 3, _, 4, _, 5, _, 5], 17: [5, 1, 2, _, 3, _, 4, _, 5, _, 5],
              18: [5, _, 2, _, 3, _, 4, _, 5, _, 5], 19: [5, 1, 2, _, 3, _, 4, _, 5, _, 5],
              **each(span(20, 23), [5, _, 2, _, 3, _, 4, _, 5, _, 5]),
              **each(span(24, 28), [5, _, _, _, _, _, _, _, 5, _, 5]),
              29: [5, _, _, _, _, _, _, _, 5, _, 5, 2]}
    L_DOWN = {**each(span(16, 23), [1, 5, 4, _, 3, _, 2, _, 1, _, 1]),
              **each(span(24, 28), [1, _, _, _, _, _, _, _, 1, _, 1]),
              29: [_, _, _, _, _, _, _, _, _, _, 1, 4]}
    L_DOWN_ABOVE = {24, 25, 27}
    R_DOWN_STAVES = {28: "tbbbbbbbbbbb", 29: "tbbbbbbbbbbb"}
    L_DOWN_STAVES = {16: "t", 17: "t", 18: "tbbbbbbbbbbb"}
    for k in range(14):
        m = 16 + k
        measures.append({
            "R": figure([rh1 - k + o for o in down], R_DOWN[m], R_DOWN_STAVES.get(m, "t"), "above"),
            "L": figure([lh1 - k + o for o in down], L_DOWN[m], L_DOWN_STAVES.get(m, "b"),
                        "above" if m in L_DOWN_ABOVE else "below"),
        })
    # The final chord: the octaves the exercise began with, on the bass staff.
    measures.append({"R": [{"step": [step_of(3, 2), step_of(4, 2)], "dur": 8, "type": "half", "staff": 2},
                           rest(4, "quarter", 2)],
                     "L": [{"step": [step_of(3, 0), step_of(2, 0)], "dur": 8, "type": "half", "staff": 2},
                           rest(4, "quarter", 2)],
                     "right": FINAL_BAR})
    return {"number": 31, "time": "<time><beats>3</beats><beat-type>4</beat-type></time>",
            "length": 12, "measures": measures}


def words2(text, staff=1, placement="above", italic=False, size=None):
    style = ' font-style="italic"' if italic else ""
    fs = f' font-size="{size}"' if size else ""
    return (f'      <direction placement="{placement}"><direction-type>'
            f"<words{style}{fs}>{text}</words></direction-type>"
            f"<staff>{staff}</staff></direction>")


def ottava(kind, staff, number=1, placement="above"):
    """An 8va line over a staff: "start" before its first note, "stop" after
    its last. The notes keep their sounding pitch; the line shows them an
    octave lower (and the score library keeps their pitch for the player)."""
    t = "down" if kind == "start" else "stop"
    return (f'      <direction placement="{placement}"><direction-type>'
            f'<octave-shift type="{t}" size="8" number="{number}"/>'
            f"</direction-type><staff>{staff}</staff></direction>")


SIX_EIGHT = {"time": "<time><beats>6</beats><beat-type>8</beat-type></time>", "length": 12,
             "beam": (12, 6), "final": (12, "half", 1)}
TWO_FOUR = {"time": "<time><beats>2</beats><beat-type>4</beat-type></time>", "length": 8,
            "beam": (8, 4), "final": (8, "half", 0)}
THREE_FOUR = {"time": "<time><beats>3</beats><beat-type>4</beat-type></time>", "length": 12,
              "beam": (12, 4), "final": (12, "half", 1)}


def thumb_under(number, first_times, starts, figs, fingers, staves, l_above, ottava_span,
                tempo, meter=SIX_EIGHT, r_below=(), final_fingers=True):
    """Nos. 32-36 (in sixteenths): measure 1 played `first_times` times,
    then the rest repeated and a final C (first_times None: the whole
    exercise repeated, and the tempo mark the editor's, in parentheses). starts: each measure's first note,
    right hand (the left plays an octave lower); figs: its figure as steps
    from that note; fingers, staves: per hand and measure (staves default to
    treble for the right hand, bass for the left); l_above: measures whose
    left-hand fingers are printed above, r_below those whose right-hand
    fingers are printed below; ottava_span: the measures under 8va, where both
    hands are on the treble staff, or None."""
    measures = []
    last = max(starts)
    for m in span(1, last):
        meas = {}
        for hand, octave in (("R", 0), ("L", -7)):
            st = staves[hand].get(m, "t" if hand == "R" else "b")
            if hand == "R":
                place = "below" if m in r_below else "above"
            else:
                place = "above" if m in l_above else "below"
            meas[hand] = figure([starts[m] + octave + o for o in figs[m]], fingers[hand].get(m, []),
                                st, place, beam=meter["beam"])
        measures.append(meas)
    # The book draws an 8va line for each hand; one line over the staff says
    # the same.
    if ottava_span:
        a, b = ottava_span
        measures[a - 1]["R"][0]["before"] = [ottava("start", 1)]
        measures[b - 1]["R"][-1]["after"] = [ottava("stop", 1)]
    if first_times is None:
        measures[0]["first"] = [mm_mark(*tempo)]
    else:
        measures[0]["first"] = [mm_mark(*tempo, parens=False),
                                words2(f"Repeat this measure {first_times} times.", staff=1,
                                       placement="below")]
        measures[0]["right"] = ('<bar-style>light-heavy</bar-style>'
                                f'<repeat direction="backward" times="{first_times}"/>')
        measures[1]["left"] = '<bar-style>heavy-light</bar-style><repeat direction="forward"/>'
    measures[-1]["right"] = '<bar-style>light-heavy</bar-style><repeat direction="backward"/>'
    c3, c2 = step_of(3, 0), step_of(2, 0)
    dur, typ, dot = meter["final"]
    f = 1 if final_fingers else None
    measures.append({"R": [{"step": c3, "dur": dur, "type": typ, "dot": dot, "staff": 2,
                            "finger": f, "place": "above"}],
                     "L": [{"step": c2, "dur": dur, "type": typ, "dot": dot, "staff": 2,
                            "finger": f, "place": "below"}],
                     "right": FINAL_BAR})
    return {"number": number, "time": meter["time"], "length": meter["length"], "measures": measures}


def no32():
    """Book p. 43. Measure 1 four times, then measures 2-12 twice and the
    final C. The figure climbs in groups of six, each two steps above the
    last, four steps a measure; it comes down the same way from measure 8,
    and measure 12 turns down at its end to lead to C."""
    one = [0, 1, 0, -1] * 3                                   # C D C B
    up = [0, 1, 2, 3, 2, 1, 2, 3, 4, 5, 4, 3]                 # C D E F E D E F G A G F
    down = [0, -1, 0, 1, 0, -1, -2, -3, -2, -1, -2, -3]       # G F G A G F E D E F E D
    last = [0, -1, 0, 1, 0, -1, -2, -3, -2, -3, -4, -5]       # B A B C B A G F G F E D
    c3 = step_of(3, 0)
    starts = {1: c3, **{m: c3 + 4 * (m - 2) for m in span(2, 7)},
              **{m: step_of(6, 1) - 4 * (m - 8) for m in span(8, 12)}}   # D6 down to B3
    figs = {1: one, **{m: up for m in span(2, 7)}, **{m: down for m in span(8, 11)}, 12: last}
    all12 = [1, 2] * 6
    odd = [1, _] * 6
    fingers = {
        "R": {1: all12, 2: all12, 3: all12, 4: all12[:7] + [_, 1, _, 1], **each(span(5, 12), odd)},
        "L": {1: all12, 2: all12, 3: all12, 4: all12[:7] + [_, 1, _, 1], **each(span(5, 10), odd),
              **each(span(11, 12), [1, _, _, _, 1, _, 1, _, _, _, 1])},
    }
    staves = {"R": {m: "b" for m in (1, 2, 3, 12)}, "L": {m: "t" for m in span(6, 9)}}
    return thumb_under(32, 4, starts, figs, fingers, staves, {10, 11}, (7, 8), (40, 72))


def no33():
    """Book p. 44. Measure 1 four times, then measures 2-24 twice and the
    final C. The figure climbs in groups of six, each a step above the last,
    two steps a measure, from C3 to measure 13; from measure 14 it comes down
    the same way, and measure 24 leads back to C."""
    one = [0, 1, 2, 3, 2, 1] * 2                              # C D E F E D
    up = [0, 1, 2, 3, 2, 1, 1, 2, 3, 4, 3, 2]                 # C D E F E D D E F G F E
    down = [-o for o in up]                                   # F E D C D E E D C B C D
    c3 = step_of(3, 0)
    starts = {1: c3, **{m: c3 + 2 * (m - 2) for m in span(2, 13)},
              **{m: step_of(6, 3) - 2 * (m - 14) for m in span(14, 24)}}   # F6 down to G3
    figs = {1: one, **{m: up for m in span(2, 13)}, **{m: down for m in span(14, 24)}}
    r_all, l_all = [1, 2, 3, 1, 3, 2] * 2, [1, 3, 2, 1, 2, 3] * 2
    fingers = {
        "R": {1: r_all, 2: r_all, **each(span(3, 4), [1, _, _, 1, 3, 2, 1, _, _, 1, 3, 2]),
              **each(span(5, 12), [1, _, _, 1, 3, _, 1, _, _, 1, 3]), 7: [1, _, _, 1, 3, 2, 1, _, _, 1, 3],
              13: [1, _, _, 1, 3, _, 1, _, _, 1, 3, 2],
              14: [1, 3, 2, 1, 2, 3, 1, 3, _, 1, 2, 3],
              **each(span(15, 24), [1, 3, _, _, _, _, 1, 3])},
        "L": {1: l_all, 2: l_all, **each(span(3, 4), [1, 3, 2, 1, _, _, 1, 3, 2, 1]),
              **each(span(5, 12), [1, 3, _, 1, _, _, 1, 3, _, 1]),
              13: [1, 3, _, 1, _, _, 1, 3, _, 1, 2, 3],
              14: [1, 2, 3, 1, 3, 2, 1, _, _, 1, 3, 2],
              **each(span(15, 24), [1, _, _, 1, 3, 2, 1, _, _, 1, 3, 2])},
    }
    staves = {"R": {**{m: "b" for m in (1, 2, 3, 4, 22, 23, 24)}, 5: "bbtttttttttt"},
              "L": {m: "t" for m in span(9, 18)}}
    return thumb_under(33, 4, starts, figs, fingers, staves, set(), (12, 14), (40, 72))


def no34():
    """Book p. 45. 2/4 in sixteenths. Measure 1 ten times, then measures
    2-29 twice and the final C. Each measure a step above the last up to
    measure 15 (C5); from measure 16 (C5 again) each a step below, the figure
    turning on a repeated note where the thumb takes over from the 4th finger."""
    up = [0, 1, 2, 3, 4, 3, 2, 1]                             # C D E F G F E D
    down = [0, 1, 2, 3, 3, 2, 1, 0]                           # C D E F F E D C
    c3 = step_of(3, 0)
    starts = {**{m: c3 + (m - 1) for m in span(1, 15)},
              **{m: step_of(5, 0) - (m - 16) for m in span(16, 29)}}       # C5 down to D3
    figs = {**{m: up for m in span(1, 15)}, **{m: down for m in span(16, 29)}}
    fingers = {
        "R": {1: [1, 2, 3, 4, 1, 4, 3, 2], 2: [1, 2, 3, 4, 1, 4, 3, 2], 3: [1, 2, 3, 4, 1, 4, _, 2],
              **each(span(4, 8), [1, _, _, _, 1, 4, _, 2]), **each(span(9, 15), [1, _, _, _, 1, 4]),
              **each(span(16, 17), [1, _, _, _, 1, 4, 3, 2]), **each(span(18, 29), [1, _, _, _, 1, 4])},
        "L": {1: [1, 4, 3, 2, 1, 2, 3, 4], **each(span(2, 3), [1, 4, 3, 2, 1, _, _, 4]),
              4: [1, 4, _, _, 1, _, _, 4], **each(span(5, 15), [1, 4, _, _, _, _, _, 4]),
              **each(span(16, 29), [1, 4, _, 2, 1])},
    }
    fingers["L"].update(each(span(16, 17), [1, 4, _, 2, 1, _, _, 4]))
    staves = {"R": {m: "b" for m in (*span(1, 6), *span(25, 29))},
              "L": {14: "bbtttttt", **{m: "t" for m in span(15, 17)}}}
    return thumb_under(34, 10, starts, figs, fingers, staves, {*span(7, 13), *span(18, 24)}, None,
                       (60, 108), meter=TWO_FOUR, r_below={*span(7, 13), *span(20, 24)})


def no35():
    """Book p. 46. 3/4 in sixteenths. Measure 1 ten times, then measures
    2-29 twice and the final C. Each measure a step above the last up to
    measure 15 (C5); from measure 16 (G5) each a step below, the figure
    turned upside down."""
    up = [0, 1, 0, 1, 2, 3, 4, 5, 4, 3, 2, 1]                 # C D C D E F G A G F E D
    down = [-o for o in up]                                   # G F G F E D C B C D E F
    c3 = step_of(3, 0)
    starts = {**{m: c3 + (m - 1) for m in span(1, 15)},
              **{m: step_of(5, 4) - (m - 16) for m in span(16, 29)}}       # G5 down to A3
    figs = {**{m: up for m in span(1, 15)}, **{m: down for m in span(16, 29)}}
    r_up = [1, _, _, _, _, _, 5, 1, 5, 4, 3, 2]
    r_mid = [1, _, _, _, _, _, _, 1, 5, _, _, 2]
    fingers = {
        "R": {1: [1, 2, _, _, 3, 4, 5, 1, 5, 4, 3, 2], 2: [1, 2, _, _, _, _, 5, 1, 5, 4, 3, 2],
              **each(span(3, 5), r_up), 6: [1, _, _, _, _, _, _, 1, 5, 4, 3, 2],
              7: [A(1), _, _, _, _, _, _, 1, 5, _, _, 2], **each(span(8, 14), r_mid),
              15: [1, _, _, _, _, _, _, 1, 5],
              16: [1, 5, 1, 5, 4, 3, 2, 1, 2, 3, 4, 5],
              **each(span(17, 19), [1, 5, 1, 5, 4, 3, 2, 1, _, _, _, 5]),
              **each(span(20, 29), [1, 5, 1, 5, 4, _, _, _, _, _, _, 5])},
        "L": {1: [1, 5, 1, 5, 4, 3, 2, 1, 2, 3, 4, 5],
              **each(span(2, 6), [1, 5, 1, 5, 4, 3, 2, 1, _, _, _, 5]),
              **each(span(7, 13), [1, 5, 1, 5, 4, _, _, _, _, _, _, 5]),
              14: [1, 5, 1, 5, B(4), _, _, _, _, _, _, B(5)],
              15: [1, 5, 1, 5, 4],
              16: [1, 2, _, _, _, _, 5, 1, 5, _, _, 2],
              **each(span(17, 29), [1, _, _, _, _, _, 5, 1, 5, _, _, 2])},
    }
    staves = {"R": {**{m: "b" for m in (*span(1, 6), *span(26, 29))}, 7: "bbbbtttttttt",
                    25: "ttttbbbbbbbb"},
              "L": {14: "bbbbtttttttt", **{m: "t" for m in span(15, 18)}}}
    return thumb_under(35, 10, starts, figs, fingers, staves, {*span(10, 14), *span(19, 24)}, None,
                       (40, 72), meter=THREE_FOUR, r_below=span(7, 12), final_fingers=False)


def no36():
    """Book p. 47. 2/4 in sixteenths, the whole repeated. Groups of four,
    each a step above the last, from C3 up to D5 (measure 9), then each a
    step below, from C5 down to D3. Measures 1 and 9 turn the figure."""
    c3 = step_of(3, 0)
    up, down = [0, 2, 1, 0, 1, 3, 2, 1], [0, -2, -1, 0, -1, -3, -2, -1]
    starts = {1: c3, **{m: c3 + 2 * m - 3 for m in span(2, 8)}, 9: c3 + 15,
              **{m: c3 + 14 - 2 * (m - 10) for m in span(10, 16)}}
    figs = {1: [0, 1, 0, -1, 0, 2, 1, 0], **{m: up for m in span(2, 8)},
            9: [0, 2, 1, 0, -1, 0, -1, -2], **{m: down for m in span(10, 16)}}
    fingers = {
        "R": {**each(span(1, 2), [1, 4, 3, 2] * 2), **each(span(3, 8), [1, 4, _, _, 1, 4]),
              9: [1, 4, _, _, 1, 4, 3, 2], 10: [1, 2, 3, 4] * 2, **each(span(11, 16), [1, 2, _, _, 1, 2])},
        "L": {**each(span(1, 2), [1, 2, 3, 4] * 2), **each(span(3, 8), [1, 2, _, _, 1, 2]),
              9: [1, 2, 3, 4] * 2, 10: [1, 4, 3, 2] * 2, **each(span(11, 16), [1, 4, _, _, 1, 4])},
    }
    staves = {"R": {m: "b" for m in (*span(1, 4), *span(14, 16))}, "L": {}}
    return thumb_under(36, None, starts, figs, fingers, staves, span(9, 13), None, (60, 108),
                       meter=TWO_FOUR, r_below={*span(5, 7), *span(10, 13)})


def no37():
    """Book p. 47. Common time, thumbs only: each hand holds three keys
    down without striking them, right hand D5 F5 A5 and left hand B2 D3 F3,
    while the thumb plays C, E and G under them. Every measure is repeated."""
    C, E, G = step_of(5, 0), step_of(5, 2), step_of(5, 4)
    q, e, h, w = (4, "quarter"), (2, "eighth"), (8, "half"), (16, "whole")
    rows = {
        1: [(C, q), (E, q), (C, q), (E, q)],
        2: [(G, q), (E, q), (G, q), (E, q)],
        3: [(C, q), (E, e), (E, e), (C, q), (E, e), (E, e)],
        4: [(G, q), (E, e), (E, e), (G, q), (E, e), (E, e)],
        5: [(E, e), (E, e), (G, e), (G, e)] * 2,
        6: [(G, e), (G, e), (E, e), (E, e)] * 2,
        7: [(G, e), (G, e), (E, e), (E, e), (C, e), (C, e), (E, e), (E, e)],
        8: [(G, e), (E, e), (C, e), (E, e)] * 2,
        9: [(G, q), (E, e), (E, e), (G, q), (E, e), (E, e)],
        10: [(C, q), (E, q), (C, q), (E, q)],
        11: [(C, h), (C, h)],
        12: [(C, w)],
    }
    fingers = {1: [1, 1, 1, 1], 2: [1, 1, 1, 1], 3: [1, 1]}

    def notes(m, octave, staff):
        out, eighths = [], [k for k, (_s, (d, _t)) in enumerate(rows[m]) if d == 2]
        for k, (st, (d, typ)) in enumerate(rows[m]):
            n = {"step": st + octave, "dur": d, "type": typ, "staff": staff, "stem": None}
            if d == 2:
                # Eighths beamed in the book's groups: pairs beside quarters, else fours.
                group = 2 if len(eighths) < len(rows[m]) else 4
                i = eighths.index(k) % group
                n["beam"] = ("begin" if i == 0 else "end" if i == group - 1 else "continue",)
            f = fingers.get(m, [])
            if k < len(f):
                n["finger"], n["place"] = f[k], "above"
            out.append(n)
        return out

    measures = []
    for m in span(1, 12):
        meas = {"R": notes(m, 0, 1), "L": notes(m, -14, 2)}
        if 2 <= m <= 11:
            meas["left"] = '<bar-style>heavy-light</bar-style><repeat direction="forward"/>'
        if m <= 11:
            meas["right"] = '<bar-style>light-heavy</bar-style><repeat direction="backward"/>'
        measures.append(meas)
    measures[-1]["right"] = FINAL_BAR
    held = {"dur": 16, "type": "whole", "silent": True, "stem": None}
    measures[0]["R2"] = [{**held, "step": [step_of(5, 1), step_of(5, 3), step_of(5, 5)], "staff": 1,
                          "voice": "2", "chord_fingers": [2, 4, 5],
                          "before": [words2("(1)", staff=1)]}]
    measures[0]["L2"] = [{**held, "step": [step_of(2, 6), step_of(3, 1), step_of(3, 3)], "staff": 2,
                          "voice": "6", "chord_fingers": [5, 4, 2],
                          "before": [words2("(1)", staff=2)]}]
    # The book's "Play this whole exercise with the two thumbs only." is in
    # the exercise text: over the staff the renderer runs it into the "(1)".
    measures[0]["first"] = [mm_mark(60, 108)]
    return {"number": 37, "time": "<time><beats>4</beats><beat-type>4</beat-type></time>",
            "length": 16, "measures": measures}


def no38():
    """Book pp. 48-49. 2/4 in sixteenths: scales of an octave, each measure
    a step from the last, in four sections of fifteen measures and a closing
    half note. A: both hands up, from C (right hand C3, left C2) to C an
    octave and a half above. B: both down, from C6 and C5. Then, repeated
    apart from A and B, contrary motion: C, out from C4 and C3; D, back in
    from C7 (under 8va) and C4."""
    up, down = list(range(8)), [-k for k in range(8)]
    c = {o: step_of(o, 0) for o in range(2, 8)}
    secs = [  # first measure, right-hand start and way, left-hand start and way, each later measure's move
        (1, c[3], up, c[2], up, +1),
        (17, c[6], down, c[5], down, -1),
        (33, c[4], up, c[3], down, +1),
        (49, c[7], down, c[4], up, -1),
    ]
    # Each section's closing half note: the last measure's first notes.
    finals = {16: (c[5], 1, c[4], 1), 32: (c[4], 2, c[3], 2), 48: (c[6], 1, c[5], 2), 64: (c[5], 1, c[2], 2)}
    final_fingers = {16: (1, 5), 32: (5, 1), 48: (1, (1, "above")), 64: (5, 5)}
    fingers = {
        "R": {**each(span(1, 2), [1, 2, 3, 1, 2, 3, 4, 5]), **each(span(3, 15), [1, _, _, 1]),
              17: [5, 4, 3, 2, 1, 3, 2, 1], **each(span(18, 31), [5, _, _, _, _, 3]),
              33: [_, _, _, 1], **each(span(34, 47), [1, _, _, 1]),
              **each(span(49, 63), [5, _, _, _, _, 3]), 54: [5, _, _, _, _, B(3)]},
        "L": {**each(span(1, 2), [5, 4, 3, 2, 1, 3, 2, 1]), **each(span(3, 15), [5, _, _, _, _, 3]),
              12: [5, _, _, _, _, B(3)],
              17: [1, 2, 3, 1, 2, 3, 4, 5], **each(span(18, 31), [1, _, _, 1]),
              **each(span(33, 47), [1, _, _, 1]),
              **each(span(49, 63), [5, _, _, _, _, 3])},
    }
    r_below = {*span(8, 11), *span(33, 36), *span(61, 63)}
    l_above = {*span(8, 12), *span(23, 26), *span(38, 47), *span(49, 58)}
    staves = {
        "R": {**{m: "b" for m in (*span(1, 4), 30, 31)}, 5: "bbbbtttt", 6: "bbbttttt",
              27: "ttttbbbb", 28: "tttbbbbb", 29: "ttbbbbbb"},
        "L": {**{m: "t" for m in (14, 15, 17, 18, 19)}, 12: "bbbbtttt", 13: "bbbttttt",
              20: "ttttbbbb", 21: "ttttbbbb", 22: "ttbbbbbb"},
    }
    measures = []
    for first, r0, rfig, l0, lfig, move in secs:
        for k in range(15):
            m = first + k
            meas = {}
            for hand, start, fig in (("R", r0, rfig), ("L", l0, lfig)):
                # In C the left hand's start rises as its scale falls; in D it
                # falls as its scale rises.
                st = staves[hand].get(m, "t" if hand == "R" else "b")
                if hand == "R":
                    place = "below" if m in r_below else "above"
                else:
                    place = "above" if m in l_above else "below"
                meas[hand] = figure([start + move * k + o for o in fig], fingers[hand].get(m, []), st, place,
                                    beam=TWO_FOUR["beam"])
            measures.append(meas)
        m = first + 15
        rs, rst, ls, lst = finals[m]
        rf, lf = final_fingers[m]
        measures.append({"R": [{"step": rs, "dur": 8, "type": "half", "staff": rst, "finger": rf,
                                "place": "above"}],
                         "L": [{"step": ls, "dur": 8, "type": "half", "staff": lst, "finger": lf,
                                "place": "below"}]})
    measures[0]["first"] = [mm_mark(60, 108)]
    measures[15]["right"] = DOUBLE_BAR
    measures[31]["right"] = '<bar-style>light-heavy</bar-style><repeat direction="backward"/>'
    measures[32]["left"] = '<bar-style>heavy-light</bar-style><repeat direction="forward"/>'
    measures[47]["right"] = DOUBLE_BAR
    measures[63]["right"] = '<bar-style>light-heavy</bar-style><repeat direction="backward"/>'
    # One 8va line, as the book's runs on from measure 45 over the line
    # break to the end of measure 54.
    measures[44]["R"][0]["before"] = [ottava("start", 1)]
    measures[53]["R"][-1]["after"] = [ottava("stop", 1)]
    return {"number": 38, "time": TWO_FOUR["time"], "length": 8, "measures": measures}


EXERCISES2 = [no31, no32, no33, no34, no35, no36, no37, no38]


def main(outdir):
    scores = Path(outdir) / "scores"
    scores.mkdir(exist_ok=True)
    for build in EXERCISES2:
        ex = build()
        name = f"Hanon-{ex['number']:02d}.musicxml"
        data = musicxml2(ex).encode("utf-8")
        (scores / name).write_bytes(data)
        print(f"wrote scores/{name} ({len(data)} bytes)")
    for ex in EXERCISES:
        name = f"Hanon-{ex['number']:02d}.musicxml"
        data = musicxml(ex).encode("utf-8")
        (scores / name).write_bytes(data)
        print(f"wrote scores/{name} ({len(data)} bytes)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
