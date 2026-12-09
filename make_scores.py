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
# 15 measures, the others for 14), a repeat, and a final half-note C. Each
# measure is one 8-note figure, given as diatonic steps from the measure's
# first note: "up" for the climb, "down" for the descent.
#   down_top:   steps from C up to the descent's first note (default 18, G)
#   down_count: measures in the descent (default 14)
#   fingers:    {hand: {measure: [finger for note 1, note 2, ...]}}, _ = none
#   below:      {hand: measures whose finger numbers are printed below the notes}
#   rh_staff:   {measure: staff per note} where the right hand isn't simply on
#               the treble staff (2 = bass staff)
#   first:      directions at the start of measure 1, in order
#   words:      {measure: [direction, ...]} elsewhere
#   final:      the final measure's margin note and editorial fingering, if any
_ = None


def rh_staves(bass, mixed):
    """Right hand on the bass staff for the measures in `bass`; in `mixed`,
    each measure's notes as a string, b = bass staff and t = treble."""
    assert all(len(s) == 8 for s in mixed.values()), mixed
    staves = {m: [2] * 8 for m in bass}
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
]


# ---- MusicXML -------------------------------------------------------------
# One piano part on a grand staff: treble staff 1, bass staff 2. Right hand is
# voice 1 (stems up), left hand voice 5 (stems down, on the bass staff).
def body(ex, start):
    """The measures before the final note, for one hand (lists of diatonic steps)."""
    measures = [[start + k + o for o in ex["up"]] for k in range(14)]       # C .. B up
    top = start + ex.get("down_top", 18)
    measures += [[top - k + o for o in ex["down"]] for k in range(ex.get("down_count", 14))]
    return measures


def note_xml(ex, step, hand, m, i, finger, staff):
    voice, stem = ("1", "up") if hand == "R" else ("5", "down")
    beam = ("begin", "continue", "continue", "end")[i % 4]
    fx = ""
    if finger:
        place = "below" if m in ex["below"][hand] else "above"
        fx = ("<notations><technical>"
              f'<fingering placement="{place}">{finger}</fingering>'
              "</technical></notations>")
    return (f"      <note>{pitch_xml(step)}<duration>1</duration>"
            f"<voice>{voice}</voice><type>16th</type><stem>{stem}</stem>"
            f"<staff>{staff}</staff>"
            f'<beam number="1">{beam}</beam><beam number="2">{beam}</beam>'
            f"{fx}</note>")


def part_xml(ex):
    rh, lh = body(ex, RH_START), body(ex, LH_START)
    fr, fl = ex["fingers"]["R"], ex["fingers"]["L"]
    back = f"      <backup><duration>{2 * DIVISIONS}</duration></backup>"
    out = ['  <part id="P1">']
    for m in range(1, len(rh) + 1):
        out.append(f'    <measure number="{m}">')
        if m == 1:
            out.append("      <attributes>"
                       f"<divisions>{DIVISIONS}</divisions>"
                       "<key><fifths>0</fifths></key>"
                       "<time><beats>2</beats><beat-type>4</beat-type></time>"
                       "<staves>2</staves>"
                       '<clef number="1"><sign>G</sign><line>2</line></clef>'
                       '<clef number="2"><sign>F</sign><line>4</line></clef>'
                       "</attributes>")
            out.extend(ex["first"])
        out.extend(ex.get("words", {}).get(m, []))
        f = fr.get(m, [])
        staves = ex["rh_staff"].get(m, [1] * 8)
        for i, s in enumerate(rh[m - 1]):
            out.append(note_xml(ex, s, "R", m, i, f[i] if i < len(f) else None, staves[i]))
        out.append(back)
        f = fl.get(m, [])
        for i, s in enumerate(lh[m - 1]):
            out.append(note_xml(ex, s, "L", m, i, f[i] if i < len(f) else None, 2))
        if m == 14:
            out.append('      <barline location="right"><bar-style>light-light</bar-style></barline>')
        if m == len(rh):
            out.append('      <barline location="right"><bar-style>light-heavy</bar-style>'
                       '<repeat direction="backward"/></barline>')
        out.append("    </measure>")

    # Final measure, after the repeat: both hands' C as half notes on the bass staff.
    final = ex.get("final", {})
    out.append(f'    <measure number="{len(rh) + 1}">')
    if final.get("margin_note"):
        out.append('      <direction placement="above" id="margin-note-1"><direction-type>'
                   f'<words font-size="8">{final["margin_note"]}</words>'
                   "</direction-type><staff>1</staff></direction>")

    def editorial(hand, place):
        fingers = final.get("editorial_fingers")
        if not fingers:
            return ""
        return ("<notations><technical>"
                f'<fingering placement="{place}">({fingers[hand]})</fingering>'
                "</technical></notations>")
    out.append(f"      <note>{pitch_xml(RH_START)}<duration>{2 * DIVISIONS}</duration>"
               "<voice>1</voice><type>half</type><stem>up</stem><staff>2</staff>"
               f"{editorial('R', 'above')}</note>")
    out.append(back)
    out.append(f"      <note>{pitch_xml(LH_START)}<duration>{2 * DIVISIONS}</duration>"
               "<voice>5</voice><type>half</type><stem>down</stem><staff>2</staff>"
               f"{editorial('L', 'below')}</note>")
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
