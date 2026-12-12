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
//   Best = { accuracy, clean, measures, at, evenness }
//   Run  = { at, bpm, wait, full, notes, hit, wrong, missed, clean, measures,
//            seconds, accuracy, pass, evenness }
//   evenness = { score, timingMs, timingPct, loudnessPct,
//                fingers: { R: { 1: [late ms, loudness ratio - 1], ... }, L: ... } }
//              or null when there were too few notes to judge (evenness.js)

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

export function runCount(p, exId, hands) {
  return handsEntry(p, exId, hands, false)?.runs.length ?? 0;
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
    evenness: compactEvenness(run.evenness),
  };
  h.runs.push(entry);
  if (h.runs.length > MAX_RUNS) h.runs.splice(0, h.runs.length - MAX_RUNS);

  const result = { pass, prevTop: h.top, newTop: false, prevBest: null, newBest: false,
    prevEvenness: null, newEvenness: false };
  if (pass && (h.top == null || run.bpm > h.top)) {
    h.top = run.bpm;
    result.newTop = true;
  }
  // Personal bests compare like with like: whole runs at the same tempo, in
  // time or waiting. A run that changed tempo partway has no single tempo.
  if (run.full && !run.tempoChanged && run.notes > 0) {
    const k = `${run.bpm}:${run.wait ? "wait" : "time"}`;
    const prev = h.bests[k] ?? null;
    const best = { ...prev };
    result.prevBest = prev;
    if (!prev || run.accuracy > prev.accuracy
        || (run.accuracy === prev.accuracy && run.clean > prev.clean)) {
      Object.assign(best, { accuracy: run.accuracy, clean: run.clean, measures: run.measures, at });
      result.newBest = true;
    }
    // Evenness has its own best: a run can be the most even without being
    // the most accurate.
    const ev = run.evenness?.score;
    result.prevEvenness = prev?.evenness ?? null;
    if (ev != null && (result.prevEvenness == null || ev > result.prevEvenness)) {
      best.evenness = ev;
      result.newEvenness = true;
    }
    h.bests[k] = best;
  }
  result.top = h.top;
  save(p);
  return result;
}

const round = (x, d = 1) => (x == null ? null : Math.round(x * 10 ** d) / 10 ** d);

// What's kept of a run's evenness: the scores and each finger's figures.
function compactEvenness(ev) {
  if (!ev) return null;
  const fingers = {};
  for (const [hand, h] of Object.entries(ev.hands)) {
    fingers[hand] = {};
    for (const [f, s] of Object.entries(h.fingers)) fingers[hand][f] = [round(s.late), round(s.loud, 3)];
  }
  return { score: ev.score, timingMs: round(ev.timingMs), timingPct: round(ev.timingPct),
    loudnessPct: round(ev.loudnessPct), fingers };
}

// ---- Backup and restore ----
// A backup is a JSON file of everything above. Restoring one merges it into
// the progress here rather than replacing it, so nothing is ever lost: every
// run from both is kept (up to the cap), and the better of each best and top
// tempo.

const BACKUP_APP = "hanon-practice-player";
const LAST_BACKUP_KEY = "hanon.lastBackup";
const HANDS = ["both", "R", "L"];

export function backupFile(p) {
  const saved = new Date();
  const text = JSON.stringify({ app: BACKUP_APP, kind: "progress", version: 1, saved: saved.toISOString(),
    progress: p }, null, 1);
  try { localStorage.setItem(LAST_BACKUP_KEY, saved.toISOString()); } catch { /* storage blocked */ }
  return { name: `hanon-progress-${saved.toISOString().slice(0, 10)}.json`, text };
}

// When the last backup was saved here, or null.
export function lastBackup() {
  const t = localStorage.getItem(LAST_BACKUP_KEY);
  return t && !Number.isNaN(Date.parse(t)) ? t : null;
}

// How many runs and exercises there are, and how many runs since `since`.
export function countRuns(p, since = null) {
  let runs = 0, newer = 0;
  const exercises = new Set();
  for (const [exId, ex] of Object.entries(p.exercises)) {
    for (const h of Object.values(ex)) {
      runs += h.runs?.length ?? 0;
      newer += (h.runs ?? []).filter((r) => !since || r.at > since).length;
      if (h.runs?.length || h.top != null) exercises.add(exId);
    }
  }
  return { runs, newer, exercises: exercises.size };
}

const isNum = (x) => typeof x === "number" && Number.isFinite(x);
const isObj = (x) => x !== null && typeof x === "object" && !Array.isArray(x);
const isTime = (t) => typeof t === "string" && !Number.isNaN(Date.parse(t));

// Read a backup file's text. Returns { saved, progress }, keeping only
// entries of the right shape, or throws an Error that says what's wrong.
export function readBackup(text) {
  let d;
  try { d = JSON.parse(text); } catch { throw new Error("This file isn't a backup: it can't be read as one."); }
  if (!isObj(d) || d.app !== BACKUP_APP || !isObj(d.progress)) {
    throw new Error("This file isn't a backup from the Hanon practice player.");
  }
  if (d.version !== 1 || d.progress.version !== 1) {
    throw new Error("This backup is from a newer version of the player. Reload the page and try again.");
  }
  const exercises = {};
  for (const [exId, ex] of Object.entries(isObj(d.progress.exercises) ? d.progress.exercises : {})) {
    if (!/^\d{1,3}$/.test(exId) || !isObj(ex)) continue;
    for (const hands of HANDS) {
      const h = ex[hands];
      if (!isObj(h)) continue;
      const bests = {};
      for (const [k, b] of Object.entries(isObj(h.bests) ? h.bests : {})) {
        if (/^\d+:(time|wait)$/.test(k) && isObj(b) && isNum(b.accuracy)) {
          bests[k] = { ...b, evenness: isNum(b.evenness) ? b.evenness : undefined };
          if (bests[k].evenness === undefined) delete bests[k].evenness;
        }
      }
      const runs = (Array.isArray(h.runs) ? h.runs : [])
        .filter((r) => isObj(r) && isTime(r.at) && isNum(r.bpm) && isNum(r.accuracy));
      const top = isNum(h.top) ? h.top : null;
      if (top == null && !runs.length && !Object.keys(bests).length) continue;
      (exercises[exId] ??= {})[hands] = { top, bests, runs };
    }
  }
  return { saved: isTime(d.saved) ? d.saved : null, progress: { version: 1, exercises } };
}

// Merge restored progress into `p` and save it. Returns how many runs it added.
export function mergeProgress(p, incoming) {
  let added = 0;
  const runKey = (r) => `${r.at}|${r.bpm}`;
  for (const [exId, ex] of Object.entries(incoming.exercises)) {
    for (const [hands, src] of Object.entries(ex)) {
      const h = handsEntry(p, exId, hands, true);
      if (src.top != null && (h.top == null || src.top > h.top)) h.top = src.top;
      for (const [k, b] of Object.entries(src.bests)) {
        const cur = h.bests[k];
        if (!cur) { h.bests[k] = { ...b }; continue; }
        const best = { ...cur };
        if (b.accuracy > cur.accuracy || (b.accuracy === cur.accuracy && (b.clean ?? 0) > (cur.clean ?? 0))) {
          Object.assign(best, { accuracy: b.accuracy, clean: b.clean, measures: b.measures, at: b.at });
        }
        if (b.evenness != null && (cur.evenness == null || b.evenness > cur.evenness)) best.evenness = b.evenness;
        h.bests[k] = best;
      }
      const seen = new Set(h.runs.map(runKey));
      for (const r of src.runs) {
        if (seen.has(runKey(r))) continue;
        seen.add(runKey(r));
        h.runs.push(r);
        added++;
      }
      h.runs.sort((a, b) => (a.at < b.at ? -1 : a.at > b.at ? 1 : 0));
      if (h.runs.length > MAX_RUNS) h.runs.splice(0, h.runs.length - MAX_RUNS);
    }
  }
  save(p);
  return { added };
}
