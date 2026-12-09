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
# step at a time from C, 15-29 come down a step at a time from G, a repeat,
# then a final half-note C. Each measure is one 8-note figure, given as
# diatonic steps from the measure's first note ("up" for 1-14, "down" for
# 15-29).
#   fingers:  {hand: {measure: [finger for note 1, note 2, ...]}}
#   below:    {hand: measures whose finger numbers are printed below the notes}
#   rh_staff: {measure: staff per note} where the right hand isn't simply on
#             the treble staff (2 = bass staff)
#   first:    directions at the start of measure 1, in order
#   words:    {measure: [direction, ...]} elsewhere
#   final:    the final measure's margin note and editorial fingering, if any
RH_BASS = {m: [2] * 8 for m in list(span(1, 5)) + list(span(24, 29))}


def rh_staff_switch(m6_bass_notes, m23_treble_notes):
    """Right hand on the bass staff in 1-5 and 24-29, and in measures 6 and
    23 the notes before (or after) it moves between the staves."""
    staves = dict(RH_BASS)
    staves[6] = [2] * m6_bass_notes + [1] * (8 - m6_bass_notes)
    staves[23] = [1] * m23_treble_notes + [2] * (8 - m23_treble_notes)
    return staves


def words(text, placement, staff, italic=True):
    style = ' font-style="italic"' if italic else ""
    return (f'      <direction placement="{placement}"><direction-type>'
            f"<words{style}>{text}</words></direction-type>"
            f"<staff>{staff}</staff></direction>")


TEMPO_MARK = ('      <direction placement="above"><direction-type>'
              # The book's double metronome mark, "(M.M. quarter = 60 to 108.)".
              # Written as text: a <metronome> mark can't hold a range, and the
              # score library drops everything after the first number.
              # Playback starts at the lower tempo.
              f"<words>(M.M. ♩ = {BPM} to 108.)</words>"
              f'</direction-type><staff>1</staff><sound tempo="{BPM}"/></direction>')
MF = ('      <direction placement="above"><direction-type>'
      "<dynamics><mf/></dynamics></direction-type>"
      '<staff>2</staff><sound dynamics="88.89"/></direction>')
FOOTNOTE_1 = words("(1)", "above", 1, italic=False)   # marker for the page's footnote (1)

UP5, DOWN5 = [1, 2, 3, 4, 5], [5, 4, 3, 2, 1]

EXERCISES = [
    {   # Book pp. 2-3.
        "number": 1,
        "up": [0, 2, 3, 4, 5, 4, 3, 2],          # C E F G A G F E
        "down": [0, -2, -3, -4, -5, -4, -3, -2],  # G E D C B C D E
        "fingers": {
            "R": {1: UP5, 2: UP5, **each(span(3, 11), [1, 2]),
                  15: DOWN5, **each(span(16, 29), [5, 4])},
            "L": {1: DOWN5, 2: DOWN5, **each(span(3, 11), [5, 4]),
                  15: UP5, **each(span(16, 29), [1, 2])},
        },
        "below": {"R": set(span(7, 11)) | set(span(18, 23)),
                  "L": set(span(1, 6)) | set(span(24, 29))},
        "rh_staff": rh_staff_switch(m6_bass_notes=2, m23_treble_notes=3),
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
                  **each(span(24, 29), [5, 2])},
            "L": {1: [5, 3, 1, 2, 3, 2, 3, 4], **each(span(2, 4), [5, 3, 1]),
                  **each(span(5, 14), [5, 3]),
                  15: [1, 3, 5, 4, 3, 4, 3, 2], **each(span(16, 23), [1, 3, 5]),
                  **each(span(24, 29), [1, 3])},
        },
        "below": {"R": set(span(7, 11)) | set(span(18, 22)),
                  "L": set(span(1, 6)) | set(span(23, 29))},
        "rh_staff": rh_staff_switch(m6_bass_notes=2, m23_treble_notes=2),
        # The book prints the metronome mark only at No. 1; repeated here as
        # the Part I text says each exercise has it. See exercises.json.
        "first": [TEMPO_MARK, FOOTNOTE_1],
        "words": {15: [FOOTNOTE_1]},
        "final": {},
    },
]


# ---- MusicXML -------------------------------------------------------------
# One piano part on a grand staff: treble staff 1, bass staff 2. Right hand is
# voice 1 (stems up), left hand voice 5 (stems down, on the bass staff).
def body(ex, start):
    """Measures 1-29 for one hand (lists of diatonic steps)."""
    measures = [[start + k + o for o in ex["up"]] for k in range(14)]       # C .. B up
    top = start + 13 + 5                                                   # G
    measures += [[top - k + o for o in ex["down"]] for k in range(15)]     # G .. G down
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
        out.extend(ex["words"].get(m, []))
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
    final = ex["final"]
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
