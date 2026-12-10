// Evenness: how evenly your notes are spaced in time and in loudness. That is
// what Hanon's exercises are for: the book's footnote to No. 2 says they are
// meant to make the weak 4th and 5th fingers "as strong and agile as the
// second and third". Worked out at the end of a run from when each correct
// note was played and how hard (the MIDI keyboard's velocity), for each hand
// and each finger.
//
// Timing: each note is compared with where its neighbours say it should have
// fallen, a straight line through the times of the notes around it in the
// same hand (up to 4 each side). So speeding up or slowing down gradually
// isn't unevenness, but one late note is. A stop (waiting for the music, a
// hesitation) breaks the line, so it works with "Wait for me" too.
// Loudness: how much the velocities vary, as a percentage of their average.
// Score: 100, minus the timing variation as a percentage of the time between
// notes, minus the loudness variation in percent. 100 would be a machine.

const WINDOW = 4;          // neighbours each side used for a note's line
const MIN_SIDE = 2;        // neighbours needed on each side to judge a note
const BREAK = 2.5;         // an interval this many times the usual (or 1/this)
                           // is a stop or a slip, not part of the line
const MIN_NOTES = 20;      // judged notes needed for a score
const MIN_FINGER = 6;      // notes needed to report a finger
const CAP = 0.5;           // a single note counts as at most half a note's
                           // spacing off, so one slip doesn't swamp the score

const median = (xs) => {
  const s = [...xs].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};
const mean = (xs) => xs.reduce((a, b) => a + b, 0) / xs.length;

// The finger for every note. The book prints the fingering at the start and
// then only here and there, because the same fingering repeats in every
// measure of the climb (and again of the descent), and doesn't print what's
// obvious: in No. 1 the notes coming back down (G F E) are left to the fingers
// that just went up. So a note without a printed finger takes either
//   - the finger carried on from the measures before for the same place in the
//     measure (e.g. the hand's 6th note), or
//   - the finger printed on the nearest same note in the same measure, since
//     the hand keeps its position within a figure.
// The carried finger comes first while the beat's printed fingers (or, if it
// has none to compare, the measure's) mostly agree with what's carried; where
// they mostly don't, the fingering has changed (the turn from the climb to the
// descent, or a beat fingered differently) and the same note in the measure
// comes first. Still-unknown notes then take the nearest same note
// worked out in the measure. These guesses are only used for the statistics.
export function inferFingers(events, played) {
  const byMeasure = new Map();          // played index -> { R: [...], L: [...] }
  for (const e of events) {
    const m = byMeasure.get(e.played) ?? byMeasure.set(e.played, { R: [], L: [] }).get(e.played);
    m[e.hand]?.push(e);
  }
  const order = [...byMeasure.keys()].sort((a, b) => a - b);
  // First, the written measures in order (first time through), to carry the
  // printed fingers forward; then every pass takes its written measure's.
  const firstPass = order.filter((p) => played[p].pass === 1).sort((a, b) => played[a].wm - played[b].wm);
  const guess = new Map();              // "wm:hand:index" -> finger
  for (const hand of ["R", "L"]) {
    const last = [];
    for (const p of firstPass) {
      const notes = byMeasure.get(p)[hand].sort((a, b) => a.start - b.start || b.midi - a.midi);
      const printed = notes.map((e) => e.finger ?? null);
      // Whether the printed fingers among these notes mostly agree with the
      // carried ones: true, false, or null if there's nothing to compare.
      const agrees = (idx) => {
        const votes = idx.filter((i) => printed[i] && last[i]).map((i) => printed[i] === last[i]);
        return votes.length ? votes.filter(Boolean).length * 2 > votes.length : null;
      };
      const all = notes.map((e, i) => i);
      const inMeasure = agrees(all);
      const beatOf = (i) => Math.floor(notes[i].onset + 1e-6);
      const carryFirst = (i) => agrees(all.filter((j) => beatOf(j) === beatOf(i))) ?? inMeasure ?? true;
      // The finger on the nearest same note (the earlier one on a tie).
      const nearest = (i, fingers) => {
        let found = null, dist = Infinity;
        fingers.forEach((f, j) => {
          const d = Math.abs(j - i) + (j > i ? 0.5 : 0);
          if (f && j !== i && notes[j].midi === notes[i].midi && d < dist) { found = f; dist = d; }
        });
        return found;
      };
      const known = [...printed];
      notes.forEach((e, i) => {
        if (known[i]) return;
        const carried = last[i] ?? null, same = nearest(i, printed);
        known[i] = carryFirst(i) ? carried ?? same : same ?? carried;
      });
      const worked = [...known];
      notes.forEach((e, i) => {
        known[i] ??= nearest(i, worked);
        if (known[i]) {
          last[i] = known[i];
          guess.set(`${played[p].wm}:${hand}:${i}`, known[i]);
        }
      });
    }
  }
  for (const p of order) {
    for (const hand of ["R", "L"]) {
      byMeasure.get(p)[hand].sort((a, b) => a.start - b.start || b.midi - a.midi).forEach((e, i) => {
        e.fingerGuess = e.finger ?? guess.get(`${played[p].wm}:${hand}:${i}`) ?? null;
      });
    }
  }
}

// notes: [{ hand, finger, beat, ms, vel }] for the correct notes of a run
// (vel null from the on-screen keys). Returns null if there's too little to go on.
export function analyse(notes) {
  const hands = {};
  const allRel = [];                    // each judged note's offset / spacing
  const cvs = [];                       // [loudness variation, notes] per hand
  for (const hand of ["R", "L"]) {
    const seq = [];
    for (const n of [...notes].filter((x) => x.hand === hand).sort((a, b) => a.beat - b.beat)) {
      if (!seq.length || n.beat > seq[seq.length - 1].beat + 1e-6) seq.push(n);   // a chord: its first note
    }
    if (seq.length < 2 * MIN_SIDE + 1) continue;
    const rates = [];                   // ms per beat between neighbouring notes
    for (let i = 1; i < seq.length; i++) rates.push((seq[i].ms - seq[i - 1].ms) / (seq[i].beat - seq[i - 1].beat));
    const usual = median(rates);
    if (!(usual > 0)) continue;
    const spacing = usual * median(seq.slice(1).map((n, i) => n.beat - seq[i].beat));
    // Segments: the line is broken wherever an interval is far from the usual.
    const seg = [0];
    for (let i = 1; i < seq.length; i++) {
      const r = rates[i - 1];
      seg.push(seg[i - 1] + (r < usual * BREAK && r > usual / BREAK ? 0 : 1));
    }
    for (let i = 0; i < seq.length; i++) {
      const near = [];
      let before = 0, after = 0;
      for (let j = i - WINDOW; j <= i + WINDOW; j++) {
        if (j === i || j < 0 || j >= seq.length || seg[j] !== seg[i]) continue;
        near.push(seq[j]);
        if (j < i) before++; else after++;
      }
      if (before < MIN_SIDE || after < MIN_SIDE) continue;
      // Least-squares line, ms against beat, through the neighbours.
      const mb = mean(near.map((n) => n.beat)), mm = mean(near.map((n) => n.ms));
      let num = 0, den = 0;
      for (const n of near) { num += (n.beat - mb) * (n.ms - mm); den += (n.beat - mb) ** 2; }
      if (!(den > 0)) continue;
      const off = seq[i].ms - (mm + (num / den) * (seq[i].beat - mb));
      seq[i].off = Math.max(-CAP * spacing, Math.min(CAP * spacing, off));
      allRel.push(seq[i].off / spacing);
    }
    const judged = seq.filter((n) => n.off != null);
    const vels = seq.filter((n) => n.vel != null).map((n) => n.vel);
    const velMean = vels.length ? mean(vels) : null;
    const cv = vels.length >= MIN_NOTES && velMean > 0
      ? Math.sqrt(mean(vels.map((v) => (v - velMean) ** 2))) / velMean : null;
    if (cv != null) cvs.push([cv, vels.length]);
    const fingers = {};
    for (let f = 1; f <= 5; f++) {
      const fn = seq.filter((n) => n.finger === f);
      const offs = fn.filter((n) => n.off != null).map((n) => n.off);
      const fv = fn.filter((n) => n.vel != null).map((n) => n.vel);
      fingers[f] = {
        late: offs.length >= MIN_FINGER ? mean(offs) : null,                        // ms, + = late
        loud: fv.length >= MIN_FINGER && velMean ? mean(fv) / velMean - 1 : null,   // + = louder
      };
    }
    hands[hand] = {
      timingMs: judged.length ? Math.sqrt(mean(judged.map((n) => n.off ** 2))) : null,
      loudness: cv, spacing, fingers,
    };
  }
  if (allRel.length < MIN_NOTES) return null;
  const timingPct = 100 * Math.sqrt(mean(allRel.map((x) => x * x)));
  const loudnessPct = cvs.length
    ? 100 * cvs.reduce((a, [cv, n]) => a + cv * n, 0) / cvs.reduce((a, [, n]) => a + n, 0) : null;
  const score = loudnessPct == null ? null
    : Math.max(0, Math.min(100, Math.round(100 - timingPct - loudnessPct)));

  // The weakest finger: the latest and softest, against its hand.
  let weakest = null;
  for (const [hand, h] of Object.entries(hands)) {
    for (const [f, s] of Object.entries(h.fingers)) {
      const latePct = s.late != null ? Math.max(0, 100 * s.late / h.spacing) : 0;
      const softPct = s.loud != null ? Math.max(0, -100 * s.loud) : 0;
      const weight = latePct + softPct;
      if (weight >= 3 && (!weakest || weight > weakest.weight)) weakest = { hand, finger: Number(f), weight, late: s.late, loud: s.loud };
    }
  }
  const timingMs = Math.sqrt(mean(Object.values(hands).filter((h) => h.timingMs != null).map((h) => h.timingMs ** 2)));
  return { score, timingPct, timingMs, loudnessPct, hands, weakest };
}
