// Practice progress, kept in this browser's localStorage: every run's result,
// personal bests, and the tempo ladder.
//
// The ladder is the book's own plan: begin each exercise at the first
// metronome mark (60) and work up to the second (108). A run "passes" its
// tempo when it is played from measure 1 to the end, in time ("Wait for me"
// off), at an unchanged tempo, with an accuracy of at least 95%. Progress is
// kept separately for the right hand, the left hand and both hands.
//
// Stored under one key:
//   { version: 1, exercises: { "03": { both: Hands, R: Hands, L: Hands } } }
//   Hands = { top: highest tempo passed or null,
//             bests: { "84:time" | "84:wait": Best },  // full runs only
//             runs: [Run, ...] }                       // newest last, capped
//   Best = { accuracy, clean, measures, at }
//   Run  = { at, bpm, wait, full, notes, hit, wrong, missed, clean, measures,
//            seconds, accuracy, pass }

const KEY = "hanon.progress";
export const PASS_ACCURACY = 0.95;
export const LADDER_STEP = 4;      // 60, 64, 68, ... 108
const MAX_RUNS = 100;              // kept per exercise and hands

export function loadProgress() {
  let p = null;
  try { p = JSON.parse(localStorage.getItem(KEY)); } catch { /* unreadable: start fresh */ }
  if (!p || typeof p !== "object" || p.version !== 1) p = { version: 1, exercises: {} };
  if (!p.exercises || typeof p.exercises !== "object") p.exercises = {};
  return p;
}

function save(p) {
  try { localStorage.setItem(KEY, JSON.stringify(p)); } catch { /* storage full or blocked */ }
}

function handsEntry(p, exId, hands, create) {
  const ex = p.exercises[exId] ?? (create ? (p.exercises[exId] = {}) : null);
  if (!ex) return null;
  const h = ex[hands] ?? (create ? (ex[hands] = {}) : null);
  if (!h) return null;
  h.top ??= null;
  h.bests ??= {};
  h.runs ??= [];
  return h;
}

// Right notes out of all the notes, with each wrong note counted against you
// as if it were one more note: 465 notes, 460 right, 3 wrong -> 460 / 468.
export function accuracy({ notes, hit, wrong }) {
  const d = notes + wrong;
  return d > 0 ? hit / d : 0;
}

// Why a run doesn't count for the ladder, or null if it passes.
export function failReason(run) {
  if (!run.full) return "start from measure 1";
  if (run.wait) return "turn off “Wait for me”";
  if (run.tempoChanged) return "keep the tempo the same through the run";
  if (run.notes === 0) return "play some notes";
  if (run.accuracy < PASS_ACCURACY) return `reach ${PASS_ACCURACY * 100}% accuracy`;
  return null;
}

export function topTempo(p, exId, hands) {
  return handsEntry(p, exId, hands, false)?.top ?? null;
}

export function bestAt(p, exId, hands, bpm, wait) {
  return handsEntry(p, exId, hands, false)?.bests[`${bpm}:${wait ? "wait" : "time"}`] ?? null;
}

// The ladder's rungs for the book's range, e.g. [60, 64, ..., 108].
export function rungs([lo, hi]) {
  const r = [];
  for (let t = lo; t < hi; t += LADDER_STEP) r.push(t);
  r.push(hi);
  return r;
}

// The tempo to try next, or null once the top of the range is passed.
export function nextTempo(top, [lo, hi]) {
  if (top == null || top < lo) return lo;
  if (top >= hi) return null;
  return Math.min(hi, top + LADDER_STEP);
}

// Store a finished run and say what it achieved.
export function recordRun(p, exId, hands, run) {
  const h = handsEntry(p, exId, hands, true);
  const at = new Date().toISOString();
  const pass = failReason(run) === null;
  const entry = {
    at, bpm: run.bpm, wait: run.wait, full: run.full, notes: run.notes, hit: run.hit,
    wrong: run.wrong, missed: run.missed, clean: run.clean, measures: run.measures,
    seconds: Math.round(run.seconds), accuracy: run.accuracy, pass,
  };
  h.runs.push(entry);
  if (h.runs.length > MAX_RUNS) h.runs.splice(0, h.runs.length - MAX_RUNS);

  const result = { pass, prevTop: h.top, newTop: false, prevBest: null, newBest: false };
  if (pass && (h.top == null || run.bpm > h.top)) {
    h.top = run.bpm;
    result.newTop = true;
  }
  // Personal bests compare like with like: whole runs at the same tempo, in
  // time or waiting. A run that changed tempo partway has no single tempo.
  if (run.full && !run.tempoChanged && run.notes > 0) {
    const k = `${run.bpm}:${run.wait ? "wait" : "time"}`;
    const prev = h.bests[k] ?? null;
    result.prevBest = prev;
    if (!prev || run.accuracy > prev.accuracy
        || (run.accuracy === prev.accuracy && run.clean > prev.clean)) {
      h.bests[k] = { accuracy: run.accuracy, clean: run.clean, measures: run.measures, at };
      result.newBest = true;
    }
  }
  result.top = h.top;
  save(p);
  return result;
}
