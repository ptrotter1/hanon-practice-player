# Hanon practice player

Practise C. L. Hanon's *The Virtuoso-Pianist* in the browser: the score laid out like the printed book with its finger numbers, falling notes with the same finger numbers, and your MIDI keyboard.

**Try it:** https://ptrotter1.github.io/hanon-practice-player/

## What it does

- Shows the score as the book prints it, with a cursor that follows the music.
- **The book's text:** each exercise's heading and instructions above the music and its footnotes below, as printed.
- Falling notes with finger numbers above an on-screen keyboard. Untick **Falling notes** (under ⚙ Options) to hide them and the keyboard and give the whole window to the score.
- **Mark my notes** (on unless you turn it off): the notes you play are coloured on the score as you go, green when played right, orange when you found it after a wrong key, red when missed, and they stay until you start again. A repeated measure starts clean each time through. A wrong key also shows for a moment as a red × on the staff at the pitch you played, beside the note you were meant to play.
- **Note names** (optional): when you play a note on a beat correctly, its name (C, D, E…) shows beside the staff for a moment, above it for the right hand and below it for the left, to help you learn to read the notes. Only your own notes are named, not the hand the computer plays. The score files themselves keep only what the book prints.
- Listen, or play the right hand, the left hand or both; the computer plays the other hand.
- **Wait for me:** the music stops until you play the right notes. Playing both hands, it waits for both: until each hand has played its note, a key for a later note counts as a wrong one.
- **Follow me:** play ahead of the tempo and the music keeps up with you.
- Tempo slider marked with the book's tempo range for each exercise (♩ = 60 to 108 for most; 40 to 72 for Nos. 32, 33 and 35), metronome, start from any measure.
- **⚙ Options** holds what you set once and leave: Paper pages, Falling notes, Mark my notes, Note names, Sound for my keyboard, and backup.
- **Paper pages** (optional): the score printed on sheets of paper laid out as the book's pages, with the book's page turns, the exercise's words at the top of its first sheet and its footnotes at the foot of its last. Two sheets side by side when the window is wide enough, one above the other when it isn't; a one-page exercise is one sheet, centred. Music too long for its sheet is shrunk to fit, as a printer would.
- The keyboard button's light turns green when a MIDI keyboard is connected. Once you've allowed MIDI, the page connects by itself on later visits.
- Counts correct, wrong and missed notes.
- **Results after each run:** accuracy, right, wrong and missed notes, clean measures and time, against your personal best at that tempo. Press the sustain pedal to go on without leaving the keyboard: after a pass it starts the next tempo on the ladder, otherwise it plays again.
- **Evenness score:** how evenly your notes come, in time and in loudness, out of 100, with each finger's timing (ms ahead or behind its neighbours) and loudness (from your keyboard's velocity) and your weakest finger: what Hanon's exercises are for. Each note is compared with a line through the notes around it, so speeding up or slowing down gradually doesn't count against you, and it works with Wait for me too. Fingers the book doesn't print are worked out from the ones it does.
- **Tempo ladder:** the dots beside the tempo slider. The book's plan of starting at the low end of its metronome mark (♩ = 60) and working up to the high end (108), in steps of 4. A run passes its tempo when it's played from measure 1 to the end with Wait for me off, without changing the tempo, at 95% accuracy or better (wrong notes count against it). Kept separately for each hand and for both.
- **Exercise map:** the exercise menu (the No. 21 ▾ button) opens a map of the book: every exercise as a cell that fills with amber as your top tempo hands together climbs its ladder, solid with a ✓ at the book's top tempo for that exercise. Exercises you've played without passing a tempo yet have an amber outline. Click one, or move with the arrow keys and press Enter, to open it.
- Remembers your settings and progress in this browser (local storage), including each exercise's tempo and starting measure. Nothing is sent anywhere.
- **Backup and restore:** since progress lives only in this browser, Backup and restore (under ⚙ Options) saves it to a file and restores it from one, here or in another browser. Restoring merges: it adds the backup's runs to the ones already there and keeps the better of each best and top tempo, so nothing is lost. The ⚙ button gets a dot after 20 runs that haven't been backed up.

A MIDI keyboard needs a browser with Web MIDI, such as Chrome or Edge. Without one you can still listen, or click the on-screen keys.

## Exercises

Part I is Nos. 1–20; Part II, so far, Nos. 21–38.

| Exercise | Score |
|---|---|
| No. 1 | [`scores/Hanon-01.musicxml`](scores/Hanon-01.musicxml) |
| No. 2 | [`scores/Hanon-02.musicxml`](scores/Hanon-02.musicxml) |
| No. 3 | [`scores/Hanon-03.musicxml`](scores/Hanon-03.musicxml) |
| No. 4 | [`scores/Hanon-04.musicxml`](scores/Hanon-04.musicxml) |
| No. 5 | [`scores/Hanon-05.musicxml`](scores/Hanon-05.musicxml) |
| No. 6 | [`scores/Hanon-06.musicxml`](scores/Hanon-06.musicxml) |
| No. 7 | [`scores/Hanon-07.musicxml`](scores/Hanon-07.musicxml) |
| No. 8 | [`scores/Hanon-08.musicxml`](scores/Hanon-08.musicxml) |
| No. 9 | [`scores/Hanon-09.musicxml`](scores/Hanon-09.musicxml) |
| No. 10 | [`scores/Hanon-10.musicxml`](scores/Hanon-10.musicxml) |
| No. 11 | [`scores/Hanon-11.musicxml`](scores/Hanon-11.musicxml) |
| No. 12 | [`scores/Hanon-12.musicxml`](scores/Hanon-12.musicxml) |
| No. 13 | [`scores/Hanon-13.musicxml`](scores/Hanon-13.musicxml) |
| No. 14 | [`scores/Hanon-14.musicxml`](scores/Hanon-14.musicxml) |
| No. 15 | [`scores/Hanon-15.musicxml`](scores/Hanon-15.musicxml) |
| No. 16 | [`scores/Hanon-16.musicxml`](scores/Hanon-16.musicxml) |
| No. 17 | [`scores/Hanon-17.musicxml`](scores/Hanon-17.musicxml) |
| No. 18 | [`scores/Hanon-18.musicxml`](scores/Hanon-18.musicxml) |
| No. 19 | [`scores/Hanon-19.musicxml`](scores/Hanon-19.musicxml) |
| No. 20 | [`scores/Hanon-20.musicxml`](scores/Hanon-20.musicxml) |
| No. 21 | [`scores/Hanon-21.musicxml`](scores/Hanon-21.musicxml) |
| No. 22 | [`scores/Hanon-22.musicxml`](scores/Hanon-22.musicxml) |
| No. 23 | [`scores/Hanon-23.musicxml`](scores/Hanon-23.musicxml) |
| No. 24 | [`scores/Hanon-24.musicxml`](scores/Hanon-24.musicxml) |
| No. 25 | [`scores/Hanon-25.musicxml`](scores/Hanon-25.musicxml) |
| No. 26 | [`scores/Hanon-26.musicxml`](scores/Hanon-26.musicxml) |
| No. 27 | [`scores/Hanon-27.musicxml`](scores/Hanon-27.musicxml) |
| No. 28 | [`scores/Hanon-28.musicxml`](scores/Hanon-28.musicxml) |
| No. 29 | [`scores/Hanon-29.musicxml`](scores/Hanon-29.musicxml) |
| No. 30 | [`scores/Hanon-30.musicxml`](scores/Hanon-30.musicxml) |
| No. 31 | [`scores/Hanon-31.musicxml`](scores/Hanon-31.musicxml) |
| No. 32 | [`scores/Hanon-32.musicxml`](scores/Hanon-32.musicxml) |
| No. 33 | [`scores/Hanon-33.musicxml`](scores/Hanon-33.musicxml) |
| No. 34 | [`scores/Hanon-34.musicxml`](scores/Hanon-34.musicxml) |
| No. 35 | [`scores/Hanon-35.musicxml`](scores/Hanon-35.musicxml) |
| No. 36 | [`scores/Hanon-36.musicxml`](scores/Hanon-36.musicxml) |
| No. 37 | [`scores/Hanon-37.musicxml`](scores/Hanon-37.musicxml) |
| No. 38 | [`scores/Hanon-38.musicxml`](scores/Hanon-38.musicxml) |

Each score is MusicXML, generated by a small Python script (`make_scores.py`, standard library only, with each exercise described as data) and transcribed from a printed edition of *The Virtuoso-Pianist*. Only the finger numbers and markings printed in the book are included, apart from a few editorial suggestions: those are always in parentheses, like *(1)*, and explained under "Editor's notes" below the music. The scores also open in notation programs such as MuseScore.

### The book's text

Text that belongs at a place in the music, such as *ascending* or the note at the final bar, is in the MusicXML. The book's prose is in [`scores/exercises.json`](scores/exercises.json), which is also the player's list of exercises:

```jsonc
{
  "parts": [{
    "title": "Part I",
    "subtitle": "Preparatory Exercises for …",
    "text": ["Advice for every exercise in the part"],
    "notes": ["Footnotes, shown in small print"],
    "end": { "heading": "End of Part I.", "text": ["Shown below the part's last exercise"] },
    "exercises": [{
      "id": "01", "number": 1, "file": "scores/Hanon-01.musicxml",
      "tempo": [60, 108],          // the book's double metronome mark
      "pageBreaks": [24],          // optional: measures that start a new page in the book
      "fingers": "3-4",            // optional: the fingers the book says it trains
      "heading": "Turning the thumb under.",  // optional: a heading the book prints over it
      "text": ["The exercise's own instructions"],
      "notes": ["Its own footnotes"],
      "editorial": ["Our suggestions, shown apart from the book's text"]
    }]
  }]
}
```

Text is transcribed word for word; `**…**` marks words the book prints in bold.

## Running it locally

Browsers won't load the score from a file opened directly, so serve the folder:

```sh
python3 -m http.server 8000
```

then open http://localhost:8000.

## License

- **Code** (`index.html`, `player/`, `make_scores.py`): [MIT](LICENSE).
- **Scores** (`scores/`): [CC0 1.0](scores/LICENSE). The MusicXML files are dedicated to the public domain, like the music they encode, so you can use them for anything without conditions.

## Credits

- Exercises by Charles-Louis Hanon (1873), in the public domain.
- Sheet music drawn with [OpenSheetMusicDisplay](https://opensheetmusicdisplay.org/) (BSD-3-Clause), loaded from jsDelivr.
