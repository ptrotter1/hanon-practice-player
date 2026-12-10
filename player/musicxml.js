// A small MusicXML reader for the practice player.
//
// It turns an uncompressed, partwise MusicXML score into a timeline of notes:
// pitch, start and length in quarter notes, hand, and printed finger number,
// with repeats played out. It handles chords, ties, <backup>/<forward>, rests,
// simple repeats (forward/backward barlines, times="n") and the first tempo
// mark. Not handled: voltas (1st/2nd endings), D.C./D.S./coda jumps, tempo
// changes, grace notes (skipped) and compressed .mxl files.

const STEP_SEMITONES = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const ALTER_SIGN = { "-2": "𝄫", "-1": "♭", 0: "", 1: "♯", 2: "𝄪" };
const TICKS = 960; // per quarter, for comparing onsets without float noise

const child = (el, name) => {
  for (const c of el.children) if (c.tagName === name) return c;
  return null;
};
const childText = (el, name) => child(el, name)?.textContent.trim() ?? null;

// Hand of a note in a one-staff part: from the part's name, else by order.
function handForPart(partName, partIndex, partCount) {
  const name = (partName || "").toLowerCase();
  if (name.includes("left")) return "L";
  if (name.includes("right")) return "R";
  if (partCount === 2) return partIndex === 0 ? "R" : "L";
  return "R";
}

export function parseMusicXML(text) {
  const doc = new DOMParser().parseFromString(text, "application/xml");
  const err = doc.querySelector("parsererror");
  if (err) throw new Error("The file is not valid XML: " + err.textContent.slice(0, 200));
  const root = doc.documentElement;
  if (root.tagName !== "score-partwise") {
    throw new Error("Only partwise MusicXML is supported (found <" + root.tagName + ">).");
  }

  const title = root.querySelector("work > work-title")?.textContent.trim()
    || root.querySelector("movement-title")?.textContent.trim() || "Untitled";
  const composer = root.querySelector('identification > creator[type="composer"]')?.textContent.trim() || "";
  const tempoEl = root.querySelector("sound[tempo]");
  const tempo = tempoEl ? parseFloat(tempoEl.getAttribute("tempo")) : 120;

  const partNames = {};
  for (const sp of root.querySelectorAll("part-list > score-part")) {
    partNames[sp.getAttribute("id")] = childText(sp, "part-name");
  }
  const parts = [...root.children].filter((c) => c.tagName === "part");
  if (!parts.length) throw new Error("The score has no parts.");

  // Written measures, shared by all parts (index = measure order in the file).
  const written = [];
  const notes = []; // { part, hand, midi, name, wm, onset, dur, finger, tieStart, tieStop }

  parts.forEach((part, partIndex) => {
    const partName = partNames[part.getAttribute("id")];
    const partNotes = [];
    let divisions = 1;
    let staves = 1;
    let beats = 4, beatType = 4;
    const measures = [...part.children].filter((c) => c.tagName === "measure");
    measures.forEach((measure, wm) => {
      const w = (written[wm] ??= {
        number: measure.getAttribute("number") || String(wm + 1),
        length: 0, onsets: new Set(), repeatForward: false, repeatBackward: 0,
      });
      let pos = 0, maxPos = 0, lastOnset = 0;
      for (const el of measure.children) {
        switch (el.tagName) {
          case "attributes": {
            const d = childText(el, "divisions");
            if (d) divisions = parseFloat(d);
            const s = childText(el, "staves");
            if (s) staves = parseInt(s, 10);
            const time = child(el, "time");
            if (time && childText(time, "beats")) {
              beats = parseFloat(childText(time, "beats"));
              beatType = parseFloat(childText(time, "beat-type"));
            }
            break;
          }
          case "backup":
            pos -= parseFloat(childText(el, "duration")) / divisions;
            break;
          case "forward":
            pos += parseFloat(childText(el, "duration")) / divisions;
            maxPos = Math.max(maxPos, pos);
            break;
          case "barline": {
            const rep = child(el, "repeat");
            if (rep?.getAttribute("direction") === "forward") w.repeatForward = true;
            if (rep?.getAttribute("direction") === "backward") {
              w.repeatBackward = parseInt(rep.getAttribute("times") || "2", 10);
            }
            break;
          }
          case "note": {
            if (child(el, "grace")) break;
            const dur = parseFloat(childText(el, "duration") || "0") / divisions;
            const isChord = !!child(el, "chord");
            const onset = isChord ? lastOnset : pos;
            if (!isChord) { lastOnset = pos; pos += dur; maxPos = Math.max(maxPos, pos); }
            // Cue notes, and keys held down without striking them (velocity 0:
            // No. 37's held chords), take up time but aren't played.
            if (child(el, "cue") || el.getAttribute("dynamics") === "0") break;
            w.onsets.add(Math.round(onset * TICKS));
            if (child(el, "rest")) break;
            const pitch = child(el, "pitch");
            if (!pitch) break; // unpitched percussion
            const step = childText(pitch, "step");
            const alter = Math.round(parseFloat(childText(pitch, "alter") || "0"));
            const midi = (parseInt(childText(pitch, "octave"), 10) + 1) * 12
              + STEP_SEMITONES[step] + alter;
            // The note's name as written, e.g. "F♯": a sharp and a flat on the
            // same key have different names.
            const name = step + (ALTER_SIGN[alter] ?? "");
            const ties = [...el.children].filter((c) => c.tagName === "tie").map((t) => t.getAttribute("type"));
            // A finger number in parentheses, "(1)", is an editorial suggestion
            // rather than the composer's: keep the number and note that.
            const fingerEl = el.querySelector("notations technical fingering");
            const fingerText = fingerEl ? fingerEl.textContent.trim() : "";
            const fingerMatch = /^(\()?\s*(\d)\s*(\))?$/.exec(fingerText);
            const finger = fingerMatch ? parseInt(fingerMatch[2], 10) : null;
            const fingerEditorial = Boolean(fingerMatch && fingerMatch[1] && fingerMatch[3]);
            const staff = parseInt(childText(el, "staff") || "1", 10);
            const voice = childText(el, "voice") || "1";
            partNotes.push({
              part: partIndex, voice, staff,
              midi, name, wm, onset, dur,
              finger: Number.isInteger(finger) && finger >= 1 && finger <= 5 ? finger : null,
              fingerEditorial,
              tieStart: ties.includes("start"), tieStop: ties.includes("stop"),
            });
            break;
          }
        }
      }
      const timeSigLength = beats * 4 / beatType;
      w.length = Math.max(w.length, maxPos || timeSigLength);
    });

    // Which hand plays each note. In a grand-staff part a hand's notes can
    // cross to the other staff (Hanon writes the right hand on the bass staff
    // at times), so go by voice: a voice belongs to the hand of the staff it
    // uses most. One-staff parts go by part name.
    if (staves >= 2) {
      const count = {};
      for (const n of partNotes) {
        const c = (count[n.voice] ??= {});
        c[n.staff] = (c[n.staff] || 0) + 1;
      }
      const home = {};
      for (const [v, c] of Object.entries(count)) {
        home[v] = Number(Object.entries(c).sort((a, b) => b[1] - a[1])[0][0]);
      }
      for (const n of partNotes) n.hand = home[n.voice] === 1 ? "R" : "L";
    } else {
      const hand = handForPart(partName, partIndex, parts.length);
      for (const n of partNotes) n.hand = hand;
    }
    notes.push(...partNotes);
  });

  // Play order of written measures, with simple repeats expanded.
  const order = [];
  const repeatsDone = {};
  let repeatStart = 0;
  for (let i = 0, guard = 0; i < written.length && guard < 100000; guard++) {
    if (written[i].repeatForward) repeatStart = i;
    order.push(i);
    if (written[i].repeatBackward) {
      repeatsDone[i] = (repeatsDone[i] || 0) + 1;
      if (repeatsDone[i] < written[i].repeatBackward) { i = repeatStart; continue; }
      repeatsDone[i] = 0;
    }
    i++;
  }

  const notesByMeasure = written.map(() => []);
  for (const n of notes) notesByMeasure[n.wm].push(n);

  const played = [];   // { wm, number, start, length, pass }
  const events = [];   // { hand, midi, name, start, dur, finger, wm, played, staff, onset }
  const stops = [];    // score-cursor positions: { start, wm, step }
  const passes = {};
  const openTies = new Map();
  let t = 0;
  for (const wm of order) {
    const w = written[wm];
    passes[wm] = (passes[wm] || 0) + 1;
    const p = played.length;
    played.push({ wm, number: w.number, start: t, length: w.length, pass: passes[wm] });
    const onsets = [...w.onsets].sort((a, b) => a - b);
    onsets.forEach((o, step) => stops.push({ start: t + o / TICKS, wm, step }));
    const sorted = [...notesByMeasure[wm]].sort((a, b) => a.onset - b.onset || a.part - b.part);
    for (const n of sorted) {
      const key = n.part + ":" + n.midi;
      const open = n.tieStop ? openTies.get(key) : null;
      let ev;
      if (open) {
        open.dur = t + n.onset + n.dur - open.start;
        ev = open;
      } else {
        ev = { hand: n.hand, midi: n.midi, name: n.name, start: t + n.onset, dur: n.dur, finger: n.finger,
               fingerEditorial: n.fingerEditorial, wm, played: p, staff: n.staff, onset: n.onset };
        events.push(ev);
      }
      if (n.tieStart) openTies.set(key, ev); else openTies.delete(key);
    }
    t += w.length;
  }
  events.sort((a, b) => a.start - b.start || a.midi - b.midi);
  events.forEach((e, i) => { e.id = i; });

  return { title, composer, tempo, written, played, events, stops, totalBeats: t };
}
