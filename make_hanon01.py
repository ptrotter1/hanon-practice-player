#!/usr/bin/env python3
"""Hanon, The Virtuoso-Pianist, Exercise No. 1, as MusicXML.

Writes scores/Hanon-01.musicxml, laid out like the book: one grand staff, the
right hand written on the bass staff where the book has it there, and the
printed finger numbers on the same side of the notes as printed. The browser
player (index.html) loads it; notation programs such as MuseScore open it too.

Transcribed from the Schirmer-style edition, pp. 2-3:
  2/4, sixteenth notes, M.M. quarter = 60 to 108, mf.
  Measures 1-14 ascend, 15-29 descend, :|| repeat, then a final half-note C.
  Hands play an octave apart (right hand starts C3, left hand C2).
  Only the finger numbers engraved in the score are included.

Standard library only. Usage: python3 make_hanon01.py [output-dir]  (default: this folder)
"""
import sys
from pathlib import Path

TITLE = "Hanon No. 1"
COMPOSER = "C. L. Hanon"
BASENAME = "Hanon-01"
BPM = 60                    # Hanon: begin at 60, work up to 108
BPM_TARGET = 108
# Printed above the final note, after the repeat (book p. 3).
FINAL_NOTE_TEXT = ["As soon as Ex. 1 is mastered,", "go on to Ex. 2 without",
                   "stopping on this note."]
DIVISIONS = 4               # MusicXML divisions per quarter: a sixteenth = 1
# Editorial fingering for the final note, which the book leaves unfingered.
# Written in parentheses so it can't be mistaken for Hanon's; the reasons are
# in scores/exercises.json. RH thumb and LH fifth finger: the move the book
# fingers at the repeat (measure 29 into 1), and how No. 2 begins.
EDITORIAL_FINAL_FINGERS = {"R": 1, "L": 5}

# ---- pitches --------------------------------------------------------------
STEP_NAMES = "CDEFGAB"


def step_of(octave, degree):
    """Diatonic step index of a C-major note (C4 -> 35)."""
    return (octave + 1) * 7 + degree


def pitch_xml(step):
    octave, degree = divmod(step, 7)
    return f"<pitch><step>{STEP_NAMES[degree]}</step><octave>{octave - 1}</octave></pitch>"


RH_START = step_of(3, 0)    # C3
LH_START = step_of(2, 0)    # C2

# ---- the notes, as printed ------------------------------------------------
ASC = [0, 2, 3, 4, 5, 4, 3, 2]
DESC = [0, -2, -3, -4, -5, -4, -3, -2]


def body(start):
    """Measures 1-29 for one hand (lists of diatonic steps)."""
    measures = [[start + k + o for o in ASC] for k in range(14)]      # C .. B up
    top = start + 13 + 5                                              # G
    measures += [[top - k + o for o in DESC] for k in range(15)]      # G .. G down
    return measures


def fingering(hand):
    """Printed finger numbers: {measure: [finger for note 1, note 2, ...]}.
    Measures 12-14 and the final measure carry none."""
    up5, down5 = [1, 2, 3, 4, 5], [5, 4, 3, 2, 1]
    first, turn, pair_up, pair_down = (
        (up5, down5, [1, 2], [5, 4]) if hand == "R" else (down5, up5, [5, 4], [1, 2]))
    f = {1: first, 2: first, 15: turn}
    f.update({m: pair_up for m in range(3, 12)})
    f.update({m: pair_down for m in range(16, 30)})
    return f


# ---- MusicXML, laid out like the book ------------------------------------
# One piano part on a grand staff: treble staff 1, bass staff 2. Right hand is
# voice 1 (stems up), left hand voice 5 (stems down, on the bass staff). The
# staff each right-hand note is written on, and the side of the notes each
# finger number is printed on, follow pages 2-3 of the book.
def rh_staff(m, i):
    if m <= 5 or m >= 24:
        return 2                       # right hand on the bass staff
    if m == 6:
        return 2 if i < 2 else 1       # A3 C4 below, then up to the treble staff
    if m == 23:
        return 1 if i < 3 else 2       # F4 D4 C4 above, then down to the bass staff
    return 1


def finger_place(hand, m):
    below = {"R": set(range(7, 12)) | set(range(18, 24)),
             "L": set(range(1, 7)) | set(range(24, 30))}[hand]
    return "below" if m in below else "above"


def book_note_xml(step, hand, m, i, finger, staff):
    voice, stem = ("1", "up") if hand == "R" else ("5", "down")
    beam = ("begin", "continue", "continue", "end")[i % 4]
    fx = ""
    if finger:
        fx = ("<notations><technical>"
              f'<fingering placement="{finger_place(hand, m)}">{finger}</fingering>'
              "</technical></notations>")
    return (f"      <note>{pitch_xml(step)}<duration>1</duration>"
            f"<voice>{voice}</voice><type>16th</type><stem>{stem}</stem>"
            f"<staff>{staff}</staff>"
            f'<beam number="1">{beam}</beam><beam number="2">{beam}</beam>'
            f"{fx}</note>")


def words_xml(text, placement, staff):
    return (f'      <direction placement="{placement}"><direction-type>'
            f'<words font-style="italic">{text}</words></direction-type>'
            f"<staff>{staff}</staff></direction>")


def book_part_xml():
    rh, lh = body(RH_START), body(LH_START)
    fr, fl = fingering("R"), fingering("L")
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
            # The book's double metronome mark, "(M.M. quarter = 60 to 108.)".
            # Playback starts at the lower tempo.
            # Written as text: a <metronome> mark can't hold a range, and the
            # score library drops everything after the first number.
            out.append('      <direction placement="above"><direction-type>'
                       f"<words>(M.M. \u2669 = {BPM} to {BPM_TARGET}.)</words>"
                       f'</direction-type><staff>1</staff><sound tempo="{BPM}"/></direction>')
            out.append('      <direction placement="above"><direction-type>'
                       "<dynamics><mf/></dynamics></direction-type>"
                       '<staff>2</staff><sound dynamics="88.89"/></direction>')
            out.append(words_xml("ascending", "below", 1))
        if m == 15:
            out.append(words_xml("descending", "above", 1))
        f = fr.get(m, [])
        for i, s in enumerate(rh[m - 1]):
            out.append(book_note_xml(s, "R", m, i, f[i] if i < len(f) else None, rh_staff(m, i)))
        out.append(back)
        f = fl.get(m, [])
        for i, s in enumerate(lh[m - 1]):
            out.append(book_note_xml(s, "L", m, i, f[i] if i < len(f) else None, 2))
        if m == 14:
            out.append('      <barline location="right"><bar-style>light-light</bar-style></barline>')
        if m == len(rh):
            out.append('      <barline location="right"><bar-style>light-heavy</bar-style>'
                       '<repeat direction="backward"/></barline>')
        out.append("    </measure>")

    # Final measure, after the repeat: both hands' C as half notes on the bass staff.
    # The book prints its note in the margin beside this bar. MusicXML has no
    # margin text, so it's an ordinary direction here (other programs show it
    # above the bar), with an id the player looks for: it takes the text out
    # and sets it in the margin itself. See placeMarginNotes() in player/app.js.
    out.append(f'    <measure number="{len(rh) + 1}">')
    out.append('      <direction placement="above" id="margin-note-1"><direction-type>'
               f'<words font-size="8">{" ".join(FINAL_NOTE_TEXT)}</words>'
               "</direction-type><staff>1</staff></direction>")
    def editorial(hand, place):
        return ("<notations><technical>"
                f'<fingering placement="{place}">({EDITORIAL_FINAL_FINGERS[hand]})</fingering>'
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


def book_musicxml():
    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN"'
        ' "http://www.musicxml.org/dtds/partwise.dtd">',
        '<score-partwise version="4.0">',
        f"  <work><work-title>{TITLE}</work-title></work>",
        f'  <identification><creator type="composer">{COMPOSER}</creator></identification>',
        "  <part-list>",
        '    <score-part id="P1"><part-name print-object="no">Piano</part-name>'
        '<score-instrument id="P1-I1"><instrument-name>Piano</instrument-name></score-instrument>'
        "</score-part>",
        "  </part-list>",
        book_part_xml(),
        "</score-partwise>", "",
    ])


def main(outdir):
    scores = Path(outdir) / "scores"
    scores.mkdir(exist_ok=True)
    book = book_musicxml().encode("utf-8")
    (scores / f"{BASENAME}.musicxml").write_bytes(book)
    print(f"wrote scores/{BASENAME}.musicxml ({len(book)} bytes)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
