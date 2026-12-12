// Hanon practice player: score (OpenSheetMusicDisplay) on top, falling notes
// with finger numbers, an on-screen keyboard, MIDI keyboard input, and a
// "wait for me" practice mode.
import { parseMusicXML } from "./musicxml.js?v=18";   // ?v=: see index.html
import { loadProgress, recordRun, topTempo, accuracy, failReason, nextTempo, rungs,
  backupFile, lastBackup, countRuns, readBackup, mergeProgress, runCount } from "./progress.js?v=18";
import { inferFingers, analyse } from "./evenness.js?v=18";

// The exercise list and the book's text for each part and exercise.
const CATALOGUE_FILE = "scores/exercises.json";
let EXERCISES = [];         // flattened from the catalogue, in book order

const HAND_COLOR = { R: "#43b047", L: "#3d8bd9" };
const HAND_NAME = { R: "right hand", L: "left hand" };
const HANDS_LABEL = { R: "Right hand", L: "Left hand", both: "Both hands" };
const WRONG_COLOR = "#e5484d";
const LEAD_IN = 2;          // beats before the first note
const VISIBLE_BEATS = 3;    // beats of falling notes on screen, when there's room
const MIN_PX_PER_BEAT = 72; // notes never get smaller than this: a sixteenth is
                            // 18px, room for a ~13px finger number. When the
                            // panel is too short for 3 beats at this size, it
                            // shows fewer beats instead of squashing the notes.
const EARLY = 0.35;         // beats: how early a key press still counts for a note
const LATE = 0.35;          // beats: how late, when not waiting
const WAIT_TEXT_DELAY = 1000;  // ms of waiting before "Waiting for your … hand"
const WAIT_TEXT_FADE = 250;    // ms it then takes to fade in

const $ = (id) => document.getElementById(id);
const ui = {
  exercise: $("exercise"), play: $("play"), restart: $("restart"), mode: $("mode"),
  wait: $("wait"), follow: $("follow"), tempo: $("tempo"), tempoValue: $("tempo-value"), metronome: $("metronome"),
  soundMine: $("sound-mine"), from: $("from-measure"), midi: $("midi"),
  stats: $("stats"), score: $("score"), scoreWrap: $("score-wrap"), canvas: $("roll"),
  message: $("message"), splitter: $("splitter"),
  mapPanel: $("map-panel"), mapParts: $("map-parts"),
  options: $("options"), optionsPanel: $("options-panel"), optionsClose: $("options-close"),
  optionsBackupStatus: $("options-backup-status"),
  tempoMarks: $("tempo-marks"),
  scoreText: $("score-text"), scoreEnd: $("score-end"), scoreNotes: $("score-notes"), scoreEditorial: $("score-editorial"),
  notice: $("notice"), noticeConnect: $("notice-connect"), noticePlay: $("notice-play"),
  noteNames: $("note-names"), rollOn: $("roll-on"), marksOn: $("marks-on"), paperOn: $("paper-on"),
  ladder: $("ladder"), ladderPips: $("ladder-pips"), ladderText: $("ladder-text"),
  results: $("results"), resultsTitle: $("results-title"), resultsSub: $("results-sub"),
  resultsStats: $("results-stats"), resultsBest: $("results-best"), resultsLadder: $("results-ladder"),
  resultsNext: $("results-next"), resultsAgain: $("results-again"), resultsClose: $("results-close"),
  resultsHint: $("results-hint"), resultsEvenness: $("results-evenness"),
  backup: $("backup"), backupPanel: $("backup-panel"), backupStatus: $("backup-status"),
  backupSave: $("backup-save"), backupOpen: $("backup-open"), backupClose: $("backup-close"),
  backupFile: $("backup-file"), backupRestore: $("backup-restore"),
  backupRestoreText: $("backup-restore-text"), backupRestoreGo: $("backup-restore-go"),
  backupRestoreCancel: $("backup-restore-cancel"), backupResult: $("backup-result"),
};

const state = {
  score: null, events: [], userEvents: [], autoEvents: [],
  hands: new Set(), wait: true, bpm: 60,
  playing: false, time: -LEAD_IN, anchor: null, waiting: false, finished: false,
  userIdx: 0, schedIdx: 0, nextClick: 0, stopIdx: -1,
  lastPlayed: -Infinity,       // beat of the latest note you played correctly
  pressed: new Map(),          // midi -> { ok, hand }
  stats: { hit: 0, wrong: 0, missed: 0 },
  run: null,                   // this run's settings and timing: see newRun()
};

// Each run's result, personal bests and the tempo ladder (progress.js).
const progress = loadProgress();

// ---------------------------------------------------------------- audio ----
let audio = null;
function ensureAudio() {
  if (audio) { if (audio.ctx.state === "suspended") audio.ctx.resume(); return audio; }
  const ctx = new AudioContext();
  const comp = ctx.createDynamicsCompressor();
  const master = ctx.createGain();
  master.gain.value = 0.8;
  master.connect(comp).connect(ctx.destination);
  audio = { ctx, master };
  return audio;
}

const freq = (midi) => 440 * Math.pow(2, (midi - 69) / 12);

// A simple piano-like tone: two partials, a fast attack and a decay.
function startVoice(midi, when, velocity = 0.7) {
  const { ctx, master } = ensureAudio();
  const gain = ctx.createGain();
  const filter = ctx.createBiquadFilter();
  filter.type = "lowpass";
  filter.frequency.value = Math.min(6000, freq(midi) * 6);
  const o1 = ctx.createOscillator(); o1.type = "triangle"; o1.frequency.value = freq(midi);
  const o2 = ctx.createOscillator(); o2.type = "sine"; o2.frequency.value = freq(midi) * 2;
  const g2 = ctx.createGain(); g2.gain.value = 0.25;
  o1.connect(gain); o2.connect(g2).connect(gain);
  gain.connect(filter).connect(master);
  const peak = 0.28 * velocity;
  gain.gain.setValueAtTime(0, when);
  gain.gain.linearRampToValueAtTime(peak, when + 0.006);
  gain.gain.setTargetAtTime(peak * 0.3, when + 0.006, 0.35);
  o1.start(when); o2.start(when);
  return {
    stop(at) {
      const t = Math.max(at ?? ctx.currentTime, when + 0.02);
      gain.gain.cancelScheduledValues(t);
      gain.gain.setTargetAtTime(0, t, 0.06);
      o1.stop(t + 0.4); o2.stop(t + 0.4);
    },
  };
}

function playNote(midi, when, seconds) {
  startVoice(midi, when, 0.6).stop(when + seconds);
}

function click(when, accent) {
  const { ctx, master } = ensureAudio();
  const o = ctx.createOscillator();
  const g = ctx.createGain();
  o.frequency.value = accent ? 1600 : 1100;
  g.gain.setValueAtTime(0.0001, when);
  g.gain.exponentialRampToValueAtTime(accent ? 0.5 : 0.3, when + 0.002);
  g.gain.exponentialRampToValueAtTime(0.0001, when + 0.06);
  o.connect(g).connect(master);
  o.start(when); o.stop(when + 0.08);
}

// ------------------------------------------------------------ transport ----
const beatsPerSecond = () => state.bpm / 60;

function currentTime() {
  if (!state.playing || state.waiting || !state.anchor) return state.time;
  return state.anchor.beat + (audio.ctx.currentTime - state.anchor.ctx) * beatsPerSecond();
}

function reanchor() {
  if (audio) state.anchor = { ctx: audio.ctx.currentTime, beat: state.time };
}

// "Follow me" only works together with "Wait for me", and only when you play.
const following = () => state.wait && ui.follow.checked && state.hands.size > 0;

function updateFollowControl() {
  ui.follow.disabled = !state.wait || state.hands.size === 0;
}

function nextUnhitUserEvent() {
  const u = state.userEvents;
  while (state.userIdx < u.length && (u[state.userIdx].hit || u[state.userIdx].missed)) state.userIdx++;
  return u[state.userIdx] || null;
}

// The first time Play is pressed in a browser session with no MIDI keyboard
// connected, say so instead of starting. Pressing Play
// again (or "Play anyway") starts as usual.
const WARNED_KEY = "hanon.warnedNoKeyboard";

function requestPlay() {
  if (keyboardCount === 0 && sessionStorage.getItem(WARNED_KEY) !== "1") {
    sessionStorage.setItem(WARNED_KEY, "1");
    ui.notice.hidden = false;
    return;
  }
  play();
}

function togglePlay() {
  state.playing ? pause() : requestPlay();
}

function play() {
  ui.notice.hidden = true;
  ensureAudio();
  if (state.finished) seek(startBeat());
  hideResults();
  state.playing = true;
  state.waiting = false;
  state.run.since = performance.now();
  reanchor();
  ui.play.textContent = "Pause";
  ui.message.textContent = "";
}

function pause() {
  state.time = currentTime();
  if (state.run?.since != null) {
    state.run.ms += performance.now() - state.run.since;
    state.run.since = null;
  }
  state.playing = false;
  state.waiting = false;
  ui.play.textContent = "Play";
}

function startBeat() {
  const n = String(ui.from.value || "1");
  const m = state.score.played.find((p) => p.number === n) || state.score.played[0];
  return m.start - LEAD_IN;
}

function seek(beat) {
  state.time = beat;
  state.finished = false;
  state.waiting = false;
  const noteStart = beat + LEAD_IN;   // notes before this are skipped
  for (const e of state.events) {
    e.missed = false;
    e.slipped = false;
    e.pressMs = null;
    e.hit = e.start < noteStart && state.hands.has(e.hand);
    e.skipped = e.hit;
  }
  state.userIdx = 0;
  state.schedIdx = state.autoEvents.findIndex((e) => e.start >= noteStart);
  if (state.schedIdx < 0) state.schedIdx = state.autoEvents.length;
  state.nextClick = Math.ceil(beat);
  state.stats = { hit: 0, wrong: 0, missed: 0 };
  state.run = newRun(beat);
  hideResults();
  state.stopIdx = -1;
  state.lastPlayed = -Infinity;
  state.pressed.clear();
  keysDown.clear();
  marksReset();
  if (state.playing) reanchor();
  updateStats();
}

function restart() {
  seek(startBeat());
  if (!state.playing) draw();
}

function setHands() {
  const v = ui.mode.value;
  state.hands = new Set(v === "watch" ? [] : v === "both" ? ["R", "L"] : [v]);
  state.userEvents = state.events.filter((e) => state.hands.has(e.hand));
  state.autoEvents = state.events.filter((e) => !state.hands.has(e.hand));
  ui.wait.disabled = state.hands.size === 0;
  updateFollowControl();
  seek(startBeat());
  updateLadder();
}

// Schedule the computer's notes and the metronome a little ahead of time.
function schedule(t) {
  const bps = beatsPerSecond();
  let horizon = t + 0.15 * bps;
  if (state.wait && state.hands.size) {
    const next = nextUnhitUserEvent();
    if (next) horizon = Math.min(horizon, next.start - 1e-6);
  }
  const now = audio.ctx.currentTime;
  const ae = state.autoEvents;
  while (state.schedIdx < ae.length && ae[state.schedIdx].start < horizon) {
    const e = ae[state.schedIdx++];
    if (e.start >= t - 0.05) {
      playNote(e.midi, now + Math.max(0, (e.start - t) / bps), e.dur / bps);
    }
  }
  if (ui.metronome.checked) {
    while (state.nextClick < horizon) {
      const b = state.nextClick++;
      if (b >= t - 0.05) click(now + Math.max(0, (b - t) / bps), isMeasureStart(b));
    }
  } else {
    state.nextClick = Math.max(state.nextClick, Math.ceil(horizon));
  }
}

function isMeasureStart(beat) {
  if (beat < 0) return beat === -LEAD_IN;
  return state.score.played.some((p) => Math.abs(p.start - beat) < 1e-6);
}

function tick() {
  if (state.playing) {
    let t = currentTime();
    if (state.wait && state.hands.size) {
      const next = nextUnhitUserEvent();
      if (next && t >= next.start) {
        t = next.start;
        if (!state.waiting) { state.waiting = true; state.waitingSince = performance.now(); state.time = t; }
      }
    } else if (state.hands.size) {
      // Playing along at tempo: notes not played in time are missed.
      for (const e of state.userEvents) {
        if (e.start > t - LATE) break;
        if (!e.hit && !e.missed) { e.missed = true; state.stats.missed++; markNote(e); updateStats(); }
      }
    }
    if (!state.waiting) state.time = t;
    if (state.hands.size) enterPlayed(playedIndexAt(state.time));
    schedule(state.time);
    if (state.time > state.score.totalBeats + 0.5) finish();
  }
  syncCursor();
  draw();
  requestAnimationFrame(tick);
}

function finish() {
  pause();
  state.finished = true;
  if (!state.hands.size) return;
  const run = state.run;
  // A measure is clean when you played all its notes and no wrong ones in it.
  const counted = state.userEvents.filter((e) => !e.skipped);
  const allHit = new Map();          // played-measure index -> every note hit
  for (const e of counted) allHit.set(e.played, (allHit.get(e.played) ?? true) && e.hit);
  let clean = 0;
  for (const [p, ok] of allHit) if (ok && !run.wrongIn.get(p)) clean++;
  const result = {
    bpm: run.bpm, full: run.full, wait: run.wait, tempoChanged: run.tempoChanged,
    notes: counted.length, hit: state.stats.hit, wrong: state.stats.wrong, missed: state.stats.missed,
    clean, measures: allHit.size, seconds: run.ms / 1000,
    evenness: analyse(counted.filter((e) => e.hit && e.pressMs != null).map((e) => (
      { hand: e.hand, finger: e.fingerGuess, beat: e.start, ms: e.pressMs, vel: e.vel }))),
  };
  result.accuracy = accuracy(result);
  const outcome = recordRun(progress, state.exerciseId, handsKey(), result);
  showResults(result, outcome);
  updateLadder();
  updateMap();
  updateBackupStatus();
}

// ------------------------------------------------------------- the run ----
// A run goes from where playing started (measure 1, or "From measure") to the
// end. It passes its tempo on the ladder only if it was whole, in time and at
// one tempo throughout, so changes made partway through are noted here.
function newRun(beat) {
  const played = state.score.played;
  return {
    startBeat: beat,
    startIdx: playedIndexAt(beat + LEAD_IN),
    full: beat <= played[0].start - LEAD_IN + 1e-6,
    bpm: state.bpm, tempoChanged: false,
    wait: state.wait,          // "Wait for me" was on at some point
    wrongIn: new Map(),        // played-measure index -> wrong notes there
    ms: 0, since: null,        // time spent playing
  };
}

// Once the music has moved or a key has been played, the run has begun.
function runStarted() {
  const s = state.stats;
  return state.playing || state.time > state.run.startBeat + 1e-6 || s.hit + s.wrong + s.missed > 0;
}

function playedIndexAt(beat) {
  const pl = state.score.played;
  let i = 0;
  while (i + 1 < pl.length && pl[i + 1].start <= beat + 1e-6) i++;
  return i;
}

// Progress is kept for each hand and for both; "nothing (listen)" shows both.
const handsKey = () => (ui.mode.value === "R" || ui.mode.value === "L" ? ui.mode.value : "both");
const currentExercise = () => EXERCISES.find((e) => e.id === state.exerciseId);

// ---------------------------------------------------------------- input ----
const voices = new Map();
const keysDown = new Set();

// at: when the key went down (performance.now() time); a MIDI message carries
// its own, a little earlier than the page gets to it.
function noteOn(midi, velocity = 0.7, fromScreen = false, at = performance.now()) {
  // A key can't be struck again before it's released, so a second note-on for
  // a held key is the same press delivered twice (e.g. over two MIDI ports).
  if (keysDown.has(midi)) return;
  keysDown.add(midi);
  ensureAudio();
  if (fromScreen || ui.soundMine.checked) {
    voices.get(midi)?.stop();
    voices.set(midi, startVoice(midi, audio.ctx.currentTime, velocity));
  }
  if (!state.playing || !state.hands.size) {
    state.pressed.set(midi, { ok: true, hand: null });
    return;
  }
  const t = currentTime();
  const follow = following();
  // Normally a note may be played a little ahead of the music. Following, it
  // may be any distance ahead as long as it's the next note to play: the
  // window starts from the first note not played yet, not from the music.
  // Waiting, only the notes due now count, in both hands, until they're all
  // played: a key for a later note is a wrong key till then, so one hand
  // can't get ahead of the other.
  const first = state.wait ? nextUnhitUserEvent() : null;
  let limit = (follow && first ? Math.max(first.start, t) : t) + EARLY;
  if (first) limit = Math.min(limit, first.start + 1e-6);
  const late = state.wait ? Infinity : LATE;
  let match = null;
  for (let i = state.userIdx; i < state.userEvents.length; i++) {
    const e = state.userEvents[i];
    if (e.start > limit) break;
    if (!e.hit && !e.missed && e.midi === midi && e.start >= t - late) { match = e; break; }
  }
  if (match) {
    match.hit = true;
    match.pressMs = at;
    match.vel = fromScreen ? null : velocity;   // the on-screen keys have no touch
    state.stats.hit++;
    markNote(match);
    showNoteName(match);
    state.lastPlayed = Math.max(state.lastPlayed, match.start);
    state.pressed.set(midi, { ok: true, hand: match.hand });
    const next = nextUnhitUserEvent();
    if (follow) {
      // Jump the music forward to the note just played, but never past a
      // note that's still waiting to be played.
      const to = Math.min(match.start, next ? next.start : Infinity);
      if (to > t) { state.time = to; reanchor(); }
    }
    if (state.waiting && (!next || next.start > state.time + 1e-6)) {
      state.waiting = false;
      reanchor();
    }
  } else {
    state.stats.wrong++;
    const target = wrongTarget(midi, t - late);
    if (target) { target.slipped = true; showGhost(midi, target); }
    const p = Math.max(playedIndexAt(t), state.run.startIdx);
    state.run.wrongIn.set(p, (state.run.wrongIn.get(p) || 0) + 1);
    state.pressed.set(midi, { ok: false, hand: null });
  }
  updateStats();
}

function noteOff(midi) {
  keysDown.delete(midi);
  voices.get(midi)?.stop();
  voices.delete(midi);
  state.pressed.delete(midi);
}

// Each requestMIDIAccess() gives a separate set of inputs that all receive every
// message, so the page asks only once; asking again would double every note.
let midiAccess = null;
let keyboardCount = 0;      // MIDI inputs connected right now

// The keyboard button shows the connection: "Connect keyboard" until there is
// one, then a green light (its name in the tooltip).
function showMidi(state, label, title) {
  ui.midi.dataset.state = state;
  ui.midi.textContent = label;
  ui.midi.title = title;
}

async function connectMidi() {
  if (!navigator.requestMIDIAccess) {
    showMidi("error", "No Web MIDI", "This browser has no Web MIDI, so it can't use a MIDI keyboard. Try Chrome or Edge.");
    return;
  }
  ui.midi.disabled = true;
  try {
    midiAccess ??= navigator.requestMIDIAccess();
    const access = await midiAccess;
    const attach = () => {
      const names = [];
      for (const input of access.inputs.values()) {
        input.onmidimessage = onMidiMessage;
        if (input.state === "connected") names.push(input.name);
      }
      keyboardCount = names.length;
      if (keyboardCount) ui.notice.hidden = true;
      if (names.length) showMidi("on", "Keyboard", "MIDI: " + names.join(", "));
      else showMidi("none", "No keyboard found", "No MIDI keyboard found. Plug one in and it connects by itself.");
    };
    access.onstatechange = attach;
    attach();
  } catch (e) {
    midiAccess = null;
    showMidi("error", "MIDI refused", "MIDI access was refused. Click to ask again.");
  }
  ui.midi.disabled = false;
}

function onMidiMessage({ data, timeStamp }) {
  const [status, note, vel] = data;
  const cmd = status & 0xf0;
  if (cmd === 0x90 && vel > 0) noteOn(note, vel / 127, false, timeStamp > 0 ? timeStamp : performance.now());
  else if (cmd === 0x80 || (cmd === 0x90 && vel === 0)) noteOff(note);
  else if (cmd === 0xb0 && note === 64) onPedal(vel >= 64);   // sustain pedal
}

// The sustain pedal answers the results card without taking your hands off
// the keyboard: after a pass it starts the next tempo on the ladder, otherwise
// it starts the same run again. (Hanon's exercises use no pedal.)
const PEDAL_GUARD_MS = 600;   // a press this soon after the card appears was
                              // already on its way: it doesn't count
let pedalDown = false;
let resultsShownAt = 0;

function onPedal(down) {
  if (down === pedalDown) return;   // only a change counts: a repeated message isn't a new press
  pedalDown = down;
  if (!down || ui.results.hidden || performance.now() - resultsShownAt < PEDAL_GUARD_MS) return;
  if (!ui.resultsNext.hidden) setTempo(Number(ui.resultsNext.dataset.tempo));
  restart();
  play();
}

// ------------------------------------------------------- keyboard layout ----
const BLACK = new Set([1, 3, 6, 8, 10]);
let layout = null;

function computeLayout(width, height) {
  let lo = Math.min(...state.events.map((e) => e.midi));
  let hi = Math.max(...state.events.map((e) => e.midi));
  lo -= lo % 12;                       // down to a C
  hi += 11 - (hi % 12);                // up to a B
  while (hi - lo < 47) { lo = Math.max(21, lo - 12); if (hi - lo < 47) hi += 12; }
  const whites = [];
  for (let m = lo; m <= hi; m++) if (!BLACK.has(m % 12)) whites.push(m);
  const ww = width / whites.length;
  const kbH = Math.max(70, Math.min(150, ww * 5));
  const keys = new Map();
  whites.forEach((m, i) => keys.set(m, { x: i * ww, w: ww, black: false }));
  for (let m = lo; m <= hi; m++) {
    if (!BLACK.has(m % 12)) continue;
    const left = keys.get(m - 1);
    const bw = ww * 0.6;
    keys.set(m, { x: left.x + ww - bw / 2, w: bw, black: true });
  }
  return { lo, hi, keys, ww, kbH, fallH: height - kbH, width, height };
}

function keyAt(x, y) {
  if (!layout || y < layout.fallH) return null;
  const blackH = layout.kbH * 0.62;
  for (const [m, k] of layout.keys) {
    if (k.black && y < layout.fallH + blackH && x >= k.x && x < k.x + k.w) return m;
  }
  for (const [m, k] of layout.keys) if (!k.black && x >= k.x && x < k.x + k.w) return m;
  return null;
}

// -------------------------------------------------------------- drawing ----
const ctx2d = ui.canvas.getContext("2d");

function resize() {
  const r = ui.canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  ui.canvas.width = Math.round(r.width * dpr);
  ui.canvas.height = Math.round(r.height * dpr);
  ctx2d.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (state.events.length) layout = computeLayout(r.width, r.height);
}

function roundRect(c, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  c.beginPath();
  c.moveTo(x + r, y);
  c.arcTo(x + w, y, x + w, y + h, r);
  c.arcTo(x + w, y + h, x, y + h, r);
  c.arcTo(x, y + h, x, y, r);
  c.arcTo(x, y, x + w, y, r);
  c.closePath();
}

function draw() {
  if (!layout || !ui.rollOn.checked) return;
  const c = ctx2d;
  const { width, fallH, kbH, keys } = layout;
  const t = state.time;
  const ppb = Math.max(MIN_PX_PER_BEAT, fallH / VISIBLE_BEATS);
  const ahead = fallH / ppb;  // beats on screen
  c.clearRect(0, 0, width, layout.height);

  // Background lanes for black keys.
  c.fillStyle = "#1b1d21";
  c.fillRect(0, 0, width, fallH);
  c.fillStyle = "#16181b";
  for (const [, k] of keys) if (k.black) c.fillRect(k.x, 0, k.w, fallH);
  // C lines
  c.strokeStyle = "#2a2d33";
  c.lineWidth = 1;
  for (const [m, k] of keys) {
    if (m % 12 === 0) { c.beginPath(); c.moveTo(k.x + 0.5, 0); c.lineTo(k.x + 0.5, fallH); c.stroke(); }
  }

  // Measure lines and numbers.
  c.font = "12px system-ui, sans-serif";
  c.textBaseline = "bottom";
  for (const p of state.score.played) {
    const y = fallH - (p.start - t) * ppb;
    if (y < -20 || y > fallH + 1) continue;
    c.strokeStyle = "#3a3e46";
    c.beginPath(); c.moveTo(0, y + 0.5); c.lineTo(width, y + 0.5); c.stroke();
    c.fillStyle = "#8a909c";
    c.fillText(p.number + (p.pass > 1 ? " (repeat)" : ""), 6, y - 3);
  }

  // Falling notes.
  c.textAlign = "center";
  c.textBaseline = "middle";
  const user = state.hands;
  for (const e of state.events) {
    if (e.start > t + ahead + 0.1) break;
    if (e.start + e.dur < t - 0.5) continue;
    const k = keys.get(e.midi);
    if (!k) continue;
    const yBottom = fallH - (e.start - t) * ppb;
    const yTop = fallH - (e.start + e.dur - t) * ppb;
    const h = Math.max(4, yBottom - yTop - 2);
    const x = k.x + (k.black ? 0 : 1.5);
    const w = k.w - (k.black ? 0 : 3);
    const mine = user.has(e.hand);
    c.globalAlpha = user.size && !mine ? 0.45 : 1;
    if (e.missed) c.globalAlpha = 0.3;
    c.fillStyle = HAND_COLOR[e.hand];
    roundRect(c, x, yTop + 1, w, h, 4);
    c.fill();
    if (mine && e.hit && !e.skipped) {
      c.strokeStyle = "#ffffff";
      c.lineWidth = 2;
      c.stroke();
    }
    if (e.finger) {
      const size = Math.max(10, Math.min(w * 0.8, h * 0.85, 22));
      c.font = `bold ${size}px system-ui, sans-serif`;
      c.fillStyle = "#ffffff";
      // Editorial fingering (not in the book) in parentheses, as in the score.
      c.fillText(e.fingerEditorial ? `(${e.finger})` : String(e.finger), x + w / 2, yTop + 1 + h - Math.min(h / 2, size * 0.7));
    }
    c.globalAlpha = 1;
  }

  // Keyboard.
  const y0 = fallH;
  const lit = new Map(); // midi -> color
  for (const e of state.autoEvents) {
    // While waiting, the computer's notes at the waiting point haven't sounded yet.
    if (e.start > t || (state.waiting && e.start >= t - 1e-6)) break;
    if (e.start + e.dur > t && state.playing) lit.set(e.midi, HAND_COLOR[e.hand]);
  }
  for (const [m, p] of state.pressed) {
    lit.set(m, p.ok ? (p.hand ? HAND_COLOR[p.hand] : "#9aa4b2") : WRONG_COLOR);
  }
  c.fillStyle = "#c33";
  c.fillRect(0, y0, width, 3);
  for (const [m, k] of keys) {
    if (k.black) continue;
    c.fillStyle = lit.get(m) || "#f4f1ea";
    c.fillRect(k.x + 0.5, y0 + 3, k.w - 1, kbH - 4);
    if (m % 12 === 0) {
      c.fillStyle = "#7d7a73";
      c.font = `${Math.max(9, Math.min(13, k.w * 0.45))}px system-ui, sans-serif`;
      c.textBaseline = "bottom";
      c.fillText("C" + (m / 12 - 1), k.x + k.w / 2, y0 + kbH - 4);
    }
  }
  for (const [m, k] of keys) {
    if (!k.black) continue;
    c.fillStyle = lit.get(m) || "#1e1e1e";
    c.fillRect(k.x, y0 + 3, k.w, kbH * 0.62);
  }

  // Only after a real pause: the music stops for a moment before almost every
  // note you play, and the text flashing each time is distracting.
  const waited = state.waiting ? performance.now() - state.waitingSince - WAIT_TEXT_DELAY : -1;
  if (waited > 0) {
    const next = nextUnhitUserEvent();
    c.save();
    c.globalAlpha = Math.min(1, waited / WAIT_TEXT_FADE);
    c.font = "14px system-ui, sans-serif";
    c.textAlign = "right";
    c.textBaseline = "top";
    c.fillStyle = "#c9ced8";
    c.fillText(next ? `Waiting for your ${HAND_NAME[next.hand]}…` : "", width - 10, 10);
    c.restore();
    c.textAlign = "center";
  }
}

// --------------------------------------------------------- score cursor ----
let osmd = null;
let cursorPos = null; // { m: measure index, s: step within measure }

// The cursor marks the music's position, or the note you just played if you
// are ahead of it: a note played a little early still counts, and the cursor
// should be on it as you play it, not when the music catches up.
function syncCursor() {
  if (!osmd || !state.score) return;
  const t = Math.max(state.time, state.lastPlayed);
  const stops = state.score.stops;
  let i = Math.max(0, state.stopIdx);
  if (state.stopIdx < 0 || stops[i].start > t) i = 0;
  while (i + 1 < stops.length && stops[i + 1].start <= t + 1e-6) i++;
  if (i === state.stopIdx) return;
  state.stopIdx = i;
  moveCursorTo(stops[i].wm, stops[i].step);
}

function moveCursorTo(m, s) {
  const cursor = osmd.cursor;
  const ahead = cursorPos && (m > cursorPos.m || (m === cursorPos.m && s >= cursorPos.s)) && m - cursorPos.m <= 1;
  if (!ahead) {
    cursor.reset();
    cursorPos = { m: cursor.iterator.currentMeasureIndex, s: 0 };
  }
  let guard = 0;
  while ((cursorPos.m !== m || cursorPos.s !== s) && !cursor.iterator.EndReached && guard++ < 10000) {
    cursor.iterator.moveToNext();
    const nm = cursor.iterator.currentMeasureIndex;
    cursorPos = nm === cursorPos.m ? { m: nm, s: cursorPos.s + 1 } : { m: nm, s: 0 };
  }
  cursor.update();
  offsetCursor();
  scrollScoreToCursor();
}

// ---------------------------------------------------------- margin notes ----
// The book prints some notes in the margin beside a bar: No. 1's "As soon as
// Ex. 1 is mastered, go on to Ex. 2 without stopping on this note." beside
// its final bar. MusicXML has no margin text, so in the score file these are
// ordinary directions with an id starting "margin-note" (other programs show
// them above the bar). The library would draw one at the start of the line,
// far from its bar, so the player takes them out and sets them itself, in a
// narrow column just right of the bar, as the book does. If the bar ends a
// full line, the line is broken a few bars earlier to make room.
const MARGIN_NOTE_WIDTH = 104;  // px at the default zoom: the book's short lines
const MARGIN_NOTE_GAP = 12;     // px between the barline and the text
let marginNotes = [];           // { index: measure index, text }
let forcedBreaks = [];          // source measures given a line break for room

function takeMarginNotes(text) {
  const doc = new DOMParser().parseFromString(text, "application/xml");
  const dirs = [...doc.querySelectorAll('direction[id^="margin-note"]')];
  if (!dirs.length || doc.querySelector("parsererror")) return { xml: text, notes: [] };
  const firstPart = doc.querySelector("part");
  const notes = [];
  for (const dir of dirs) {
    const measure = dir.closest("measure");
    const part = dir.closest("part");
    if (part === firstPart) {
      const index = [...part.children].filter((c) => c.tagName === "measure").indexOf(measure);
      const words = [...dir.querySelectorAll("words")].map((w) => w.textContent.trim()).join(" ");
      if (index >= 0 && words) notes.push({ index, text: words });
    }
    dir.remove();
  }
  return { xml: new XMLSerializer().serializeToString(doc), notes };
}

// Draw the score, make room for margin notes, place them, and put the cursor back.
function renderScore() {
  for (const m of forcedBreaks) m.printNewSystemXml = false;
  forcedBreaks = [];
  // On paper, music too long for its sheet is laid out again a little smaller
  // until it fits, as a printer shrinks a page to fit the paper.
  for (let units = PAGE_UNITS, tries = 0; ; units *= PAGE_SHRINK, tries++) {
    placeBookText(false);   // out of the old pages before they go
    setUpPages(units);
    osmd.render();
    for (const note of marginNotes) makeRoomFor(note);
    finishPages();
    if (!ui.paperOn.checked || tries >= PAGE_SHRINK_TRIES || !pagesOverflow()) break;
  }
  placeMarginNotes();
  buildNoteIndex();
  repaintMarks();   // the redraw made new noteheads
  osmd.cursor.show();   // the redraw resets the cursor; syncCursor() moves it back
  offsetCursor();
  cursorPos = null;
  state.stopIdx = -1;
}

// ---------------------------------------------------------- paper pages ----
// With "Paper pages" ticked, the score is printed on sheets of paper laid out
// as the book's pages: its page turns (pageBreaks in the catalogue), the
// exercise's words at the top of the first sheet and its footnotes at the
// foot of the last. Two sheets side by side when the window is wide enough,
// otherwise one above the other; a one-page exercise is one sheet, centred,
// the same size. Each sheet is a page the library draws: the page format is
// made very tall so it never turns a page itself, and each page is then
// trimmed to its music. A sheet is laid out the same at any size, only scaled.
const PAPER_RATIO = 11 / 8.5;   // the book's page: US letter
const PAGE_UNITS = 150;         // a sheet's width, in the library's units
const PAGE_SHRINK = 1.08;       // too long for its sheet: 8% more units across, so smaller
const PAGE_SHRINK_TRIES = 6;    // at most this many times (about 60% more)
const PAGE_MARGIN = 12;         // its side margins, in the same units
const PAGE_TOP = 8;             // the space above the music, in the same units
const SHEET_GAP = 24;           // px between the sheets and around them
const SHEET_MIN = 560;          // px: two sheets this wide must fit side by side
const SHEET_MAX = 980;          // px: the widest a sheet gets
let plainMargins = null;        // the library's own page margins, for the plain score

function sheetWidth() {
  const avail = ui.scoreWrap.clientWidth;
  const two = (avail - 3 * SHEET_GAP) / 2;
  return Math.floor(Math.min(SHEET_MAX, two >= SHEET_MIN ? two : avail - 2 * SHEET_GAP));
}

// Before drawing: the page size, margins, scale and the book's page turns.
function setUpPages(units = PAGE_UNITS) {
  const rules = osmd.EngravingRules;
  plainMargins ??= { left: rules.PageLeftMargin, right: rules.PageRightMargin, top: rules.PageTopMargin };
  const paper = ui.paperOn.checked;
  ui.score.classList.toggle("paper", paper);
  ui.scoreWrap.classList.toggle("paper", paper);
  for (const m of osmd.Sheet.SourceMeasures) m.printNewPageXml = false;
  rules.NewPageAtXMLNewPageAttribute = paper;
  if (!paper) {
    rules.PageLeftMargin = plainMargins.left;
    rules.PageRightMargin = plainMargins.right;
    rules.PageTopMargin = plainMargins.top;
    osmd.setPageFormat("Endless");
    osmd.zoom = 0.7;
    ui.score.style.width = "";
    return;
  }
  const w = sheetWidth();
  osmd.zoom = w / (units * 10);
  ui.score.style.width = `${w}px`;   // the library takes the page width from its container
  rules.PageLeftMargin = rules.PageRightMargin = PAGE_MARGIN;
  rules.PageTopMargin = PAGE_TOP;
  osmd.setCustomPageFormat(w, w * 20);
  for (const n of currentExercise()?.pageBreaks || []) {
    const i = state.score.written.findIndex((m) => m.number === String(n));
    if (osmd.Sheet.SourceMeasures[i]) osmd.Sheet.SourceMeasures[i].printNewPageXml = true;
  }
}

// After drawing: trim each page to its music, size the sheets, and put the
// book's words on them.
function finishPages() {
  const pages = osmd.GraphicSheet.MusicPages;
  if (!ui.paperOn.checked) return;
  ui.score.style.width = "";
  const u = unitPx();
  const w = sheetWidth();
  const css = ui.score.style;
  css.setProperty("--sheet-w", `${w}px`);
  css.setProperty("--sheet-h", `${Math.round(w * PAPER_RATIO)}px`);
  css.setProperty("--page-margin", `${PAGE_MARGIN * u}px`);
  css.setProperty("--paper-scale", String(osmd.zoom / 0.7));
  pages.forEach((page, i) => {
    const svg = $(`osmdCanvasPage${i + 1}`)?.querySelector("svg");
    if (!svg) return;
    const bottom = Math.max(...page.MusicSystems.map((sys) =>
      sys.PositionAndShape.AbsolutePosition.y + sys.PositionAndShape.BorderMarginBottom));
    const h = Math.ceil((bottom + PAGE_TOP / 2) * u);
    const [x, y, vw] = svg.getAttribute("viewBox").split(/\s+/).map(Number);
    svg.setAttribute("height", h);
    svg.setAttribute("viewBox", `${x} ${y} ${vw} ${h / osmd.zoom}`);
  });
  placeBookText(true);
}

// A sheet made taller than the paper by what's on it.
function pagesOverflow() {
  const paper = Math.round(sheetWidth() * PAPER_RATIO);
  return [...ui.score.querySelectorAll("[id^=osmdCanvasPage]")].some((el) => el.getBoundingClientRect().height > paper + 1);
}

// The book's words: above and below the score, or on paper at the top of the
// first sheet and the foot of the last.
function placeBookText(onPages) {
  const pages = onPages ? [...ui.score.querySelectorAll("[id^=osmdCanvasPage]")] : [];
  if (pages.length) {
    pages[0].prepend(ui.scoreText);
    pages.at(-1).append(ui.scoreEnd, ui.scoreNotes, ui.scoreEditorial);
  } else {
    ui.score.before(ui.scoreText);
    ui.score.after(ui.scoreEnd, ui.scoreNotes, ui.scoreEditorial);
  }
}

// The page a measure is drawn on, and where its drawing starts within it: on
// paper the first sheet has the book's words above the music.
function pageOf(gm) {
  const i = Math.max(0, osmd.GraphicSheet.MusicPages.indexOf(gm?.ParentMusicSystem?.Parent));
  const el = $(`osmdCanvasPage${i + 1}`);
  return el ? { el, ...drawingOffset(el) } : null;
}

// Where a page's drawing starts within its element (an <svg> has no offsetTop).
function drawingOffset(pageEl) {
  const svg = pageEl.querySelector("svg");
  if (!svg) return { dx: 0, dy: 0 };
  const a = pageEl.getBoundingClientRect(), b = svg.getBoundingClientRect();
  return { dx: b.left - a.left, dy: b.top - a.top };
}

// The library places the cursor as if the music started at the top of its
// page: below the book's words, move it down to match.
function offsetCursor() {
  const el = osmd.cursor.cursorElement;
  if (!el?.parentElement) return;
  const { dy } = drawingOffset(el.parentElement);
  if (dy) el.style.top = `${parseFloat(el.style.top) + dy}px`;
}

const unitPx = () => osmd.zoom * 10;   // the library's units are 10px at zoom 1
const marginNeed = () => (MARGIN_NOTE_GAP + MARGIN_NOTE_WIDTH) * osmd.zoom / 0.7;

// Room to the right of a note's bar, in px, or null if it isn't the last bar
// on its line (then there's no margin beside it).
function marginRoom(note) {
  const gm = osmd.GraphicSheet.MeasureList[note.index]?.[0];
  if (!gm) return null;
  const line = gm.ParentMusicSystem.GraphicalMeasures;
  if (line[line.length - 1][0] !== gm) return null;
  const pageW = osmd.GraphicSheet.MusicPages[0].PositionAndShape.Size.width;
  const right = gm.PositionAndShape.AbsolutePosition.x + gm.PositionAndShape.Size.width;
  return { gm, line, px: (pageW - right) * unitPx() };
}

// If the final bar ends too near the edge for its note, lay the lines out
// again so the last line ends short: the bars are spread evenly over the
// other lines (rather than leaving a few stretched across a line of their
// own). Starts from an estimate of how many bars fit on the last line, then
// redraws and checks, using fewer bars or one more line until it works.
function makeRoomFor(note) {
  let room = marginRoom(note);
  const sources = osmd.Sheet.SourceMeasures;
  const total = sources.length;
  if (!room || room.px >= marginNeed() || note.index !== total - 1) return;
  // Only the last page's lines are laid out again (on paper the book's page
  // turns stay where they are): its bars run from its first to the end.
  const first = Math.max(0, sources.findLastIndex((m) => m.printNewPageXml));
  const systems = () => osmd.GraphicSheet.MusicPages.at(-1).MusicSystems;
  const capacity = Math.max(...osmd.GraphicSheet.MusicPages.flatMap((p) => p.MusicSystems)
    .map((sys) => sys.GraphicalMeasures.length));

  // Estimate: the most bars that can end the last line with room to spare.
  const { line } = room;
  const pageW = osmd.GraphicSheet.MusicPages[0].PositionAndShape.Size.width;
  const at = (i) => line[i][0].PositionAndShape.AbsolutePosition.x;
  const end = line[line.length - 1][0].PositionAndShape;
  const right = end.AbsolutePosition.x + end.Size.width;
  const startExtra = line[0][0].beginInstructionsWidth || 6;   // clef and key on a new line
  let lastCount = 1;
  for (let i = 1; i < line.length; i++) {
    if (right - (at(i) - at(0)) + startExtra + marginNeed() / unitPx() <= pageW) { lastCount = line.length - i; break; }
  }

  let extraLines = 0;
  for (let tries = 0; tries < 10 && lastCount >= 1; tries++) {
    const rest = total - first - lastCount;
    if (rest < 0) break;
    const lines = Math.max(1, Math.ceil(rest / capacity)) + extraLines;
    const sizes = [];
    for (let left = rest, n = lines; n > 0; n--) { const size = Math.ceil(left / n); sizes.push(size); left -= size; }
    setLineBreaks(sizes, first);
    osmd.render();
    if (systems().length > lines + 1) { extraLines++; continue; }   // a line overflowed
    room = marginRoom(note);
    if (room && room.px >= marginNeed()) return;
    lastCount--;
  }
  setLineBreaks([]);   // no luck: the library's own layout, and the note goes above the bar
  osmd.render();
}

// Break the lines after the given numbers of bars, counting from bar first
// (the rest form the last line).
function setLineBreaks(sizes, first = 0) {
  for (const m of forcedBreaks) m.printNewSystemXml = false;
  forcedBreaks = [];
  const sources = osmd.Sheet.SourceMeasures;
  let i = first;
  for (const size of sizes) {
    i += size;
    const source = sources[i];
    if (source && !source.printNewSystemXml) {
      source.printNewSystemXml = true;
      forcedBreaks.push(source);
    }
  }
}

function placeMarginNotes() {
  ui.score.querySelectorAll(".margin-note").forEach((el) => el.remove());
  const u = unitPx();
  const scale = osmd.zoom / 0.7;
  for (const note of marginNotes) {
    const room = marginRoom(note);
    const el = document.createElement("div");
    el.className = "margin-note";
    el.lang = "en";   // lets the browser hyphenate, as the book does ("stop-ping")
    el.textContent = note.text;
    el.style.fontSize = `${11 * scale}px`;
    const page = pageOf(room?.gm || osmd.GraphicSheet.MeasureList[note.index]?.[0]);
    if (!page) continue;
    if (room && room.px >= marginNeed() * 0.8) {
      const pos = room.gm.PositionAndShape;
      el.style.left = `${(pos.AbsolutePosition.x + pos.Size.width) * u + MARGIN_NOTE_GAP * scale}px`;
      el.style.top = `${pos.AbsolutePosition.y * u - 2 * scale}px`;
      el.style.width = `${Math.min(MARGIN_NOTE_WIDTH * scale, room.px - MARGIN_NOTE_GAP * scale - 4)}px`;
    } else {
      // No margin to be had: above the bar, ending at its barline.
      const gm = osmd.GraphicSheet.MeasureList[note.index]?.[0];
      if (!gm) continue;
      const pos = gm.PositionAndShape;
      const right = (pos.AbsolutePosition.x + pos.Size.width) * u;
      el.classList.add("above");
      el.style.width = `${Math.min(right - 4, 420 * scale)}px`;
      el.style.left = `${right - parseFloat(el.style.width)}px`;
      el.style.top = `${pos.AbsolutePosition.y * u - 34 * scale}px`;
    }
    el.style.left = `${parseFloat(el.style.left) + page.dx}px`;
    el.style.top = `${parseFloat(el.style.top) + page.dy}px`;
    page.el.append(el);
  }
}

function scrollScoreToCursor() {
  const el = osmd.cursor.cursorElement;
  if (!el) return;
  const wrap = ui.scoreWrap;
  // Measured from the top of the scrolling pane, which has the exercise's
  // text above the score.
  const top = el.getBoundingClientRect().top - wrap.getBoundingClientRect().top + wrap.scrollTop;
  const bottom = top + el.offsetHeight;
  if (top < wrap.scrollTop + 10 || bottom > wrap.scrollTop + wrap.clientHeight - 10) {
    wrap.scrollTo({ top: Math.max(0, top - 30), behavior: "smooth" });
  }
}

// ------------------------------------------------------------ note names ----
// With "Note names" ticked, a note on a beat that you play correctly has its
// name shown beside its staff for a moment, to help put names to the notes you
// read: above the staff for the right hand, below it for the left, beyond the
// finger numbers. Only your own notes are named, not the computer's.
// The names are the player's, drawn over the score: the score files keep
// only what the book prints.
const NAME_SHOW_MS = 2000;   // shown in full this long,
const NAME_FADE_MS = 500;    // then fades out over this
const NAME_GAP = 0.4;        // space between a name and the music, in staff spaces

const onBeat = (e) => Math.abs(e.onset - Math.round(e.onset)) < 1e-6;

function showNoteName(e) {
  if (!ui.noteNames.checked || !osmd || !onBeat(e)) return;
  const pos = noteNamePosition(e);
  if (!pos) return;
  const el = document.createElement("div");
  el.className = `note-name ${e.hand === "R" ? "above" : "below"}`;
  el.textContent = e.name;
  el.style.left = `${pos.x}px`;
  el.style.top = `${pos.y}px`;
  el.style.fontSize = `${15 * osmd.zoom / 0.7}px`;
  el.style.animationDuration = `${NAME_SHOW_MS + NAME_FADE_MS}ms`;
  el.addEventListener("animationend", () => el.remove());
  pos.page.el.append(el);
}

// Where the name goes, in px within the score page: centred over the notehead,
// just beyond whatever the library drew above (or below) the staff there.
function noteNamePosition(e) {
  const gm = osmd.GraphicSheet?.MeasureList[e.wm]?.[e.staff - 1];
  const note = noteIndex.get(eventKey(e));
  const page = pageOf(gm);
  if (!gm || !note || !page) return null;
  const line = gm.ParentStaffLine;
  const lines = line.SkyBottomLineCalculator;
  const origin = line.PositionAndShape.AbsolutePosition;
  const x = note.PositionAndShape.AbsolutePosition.x + 0.6;   // the notehead's middle
  const from = x - origin.x - 1, to = x - origin.x + 1;
  const u = unitPx();
  if (e.hand === "R") {
    const top = Math.min(0, lines.getSkyLineMinInRange(from, to));
    return { page, x: x * u + page.dx, y: (origin.y + top - NAME_GAP) * u + page.dy };
  }
  const bottom = Math.max(line.StaffHeight ?? 4, lines.getBottomLineMaxInRange(from, to));
  return { page, x: x * u + page.dx, y: (origin.y + bottom + NAME_GAP) * u + page.dy };
}

// ------------------------------------------------------------ note marks ----
// With "Mark my notes" ticked, the notes you play are coloured on the score
// as you go: green when played right, orange when found after a wrong key
// (it was the note due when you pressed the wrong one), red when missed.
// They stay until the run starts again; a measure played again (a repeat)
// starts clean, so they always show its latest time through. A wrong key
// also shows for a moment as a red × on the staff at the pitch you played,
// beside the note you were meant to play. Like the note names, these are the
// player's, drawn over the score.
const MARK_COLOR = { hit: "#1e9446", slip: "#e07b00", missed: "#d93636" };
const GHOST_COLOR = "#d93636";
const GHOST_MS = 1500;       // a wrong key's × shows this long, fading at the end
const GHOST_MAX_LEDGER = 4;  // further from the staff than this: an arrow points on

let noteIndex = new Map();   // "measure:staff:onset:midi" -> the library's note
const marks = new Map();     // the same key -> "hit" | "slip" | "missed"
const markPass = new Map();  // written measure -> the latest played measure begun

const noteKey = (wm, staff, onset, midi) => `${wm}:${staff}:${Math.round(onset * 960)}:${midi}`;
const eventKey = (e) => noteKey(e.wm, e.staff, e.onset, e.midi);

// Every note drawn, so the one for a note played can be found at once.
function buildNoteIndex() {
  noteIndex = new Map();
  (osmd.GraphicSheet?.MeasureList || []).forEach((staves, wm) => staves?.forEach((gm, s) => {
    for (const se of gm?.staffEntries || []) {
      const onset = se.relInMeasureTimestamp.RealValue * 4;
      for (const ve of se.graphicalVoiceEntries) {
        for (const n of ve.notes) {
          if (n.sourceNote.Pitch) noteIndex.set(noteKey(wm, s + 1, onset, n.sourceNote.halfTone + 12), n);
        }
      }
    }
  }));
}

function paintMark(key) {
  const note = noteIndex.get(key);
  const heads = note?.getNoteheadSVGs?.() || [];
  // A chord's notes share their heads' drawing: pick this note's own.
  const head = heads.length > 1 ? heads[note.vfnoteIndex] : heads[0];
  if (!head) return;
  const mark = ui.marksOn.checked ? marks.get(key) : null;
  head.style.fill = head.style.stroke = mark ? MARK_COLOR[mark] : "";
}

function repaintMarks() {
  for (const key of marks.keys()) paintMark(key);
}

function markNote(e) {
  enterPlayed(e.played);
  if ((markPass.get(e.wm) ?? -1) > e.played) return;   // its measure is being played again
  const key = eventKey(e);
  marks.set(key, e.missed ? "missed" : e.slipped ? "slip" : "hit");
  paintMark(key);
}

// As a measure begins again (a repeat), the marks from last time go.
function enterPlayed(p) {
  const pl = state.score.played[p];
  if (!pl || (markPass.get(pl.wm) ?? -1) >= p) return;
  const again = markPass.has(pl.wm);
  markPass.set(pl.wm, p);
  if (!again) return;
  for (const key of [...marks.keys()]) {
    if (key.startsWith(pl.wm + ":")) { marks.delete(key); paintMark(key); }
  }
}

function marksReset() {
  const keys = [...marks.keys()];
  marks.clear();
  markPass.clear();
  for (const key of keys) paintMark(key);
  removeGhosts();
}

function updateMarksVisibility() {
  repaintMarks();
  if (!ui.marksOn.checked) removeGhosts();
}

const removeGhosts = () => ui.score.querySelectorAll(".ghost-note").forEach((el) => el.remove());

// The note a wrong key was meant to be: the first note due that isn't played
// yet (the one the music waits for, with Wait for me). With two due at once
// (a chord, or both hands), the nearer in pitch, so a slip shows on its own
// hand's staff.
function wrongTarget(midi, from) {
  const u = state.userEvents;
  let best = null;
  for (let i = state.userIdx; i < u.length; i++) {
    const e = u[i];
    if (e.hit || e.missed || e.start < from) continue;
    if (best && e.start > best.start + 1e-6) break;
    if (!best || Math.abs(e.midi - midi) < Math.abs(best.midi - midi)) best = e;
  }
  return best;
}

// Staff steps: the position of a pitch on the staff, counting lines and spaces.
const LETTERS = "CDEFGAB";
const ALTER_OF = { "♯": 1, "♭": -1, "𝄪": 2, "𝄫": -2 };
const WHITE_STEP = { 0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6 };

function writtenStep(e) {   // as the note is written, e.g. B♭ is on B's line
  const alter = ALTER_OF[e.name.slice(1)] || 0;
  return (Math.floor((e.midi - alter) / 12) - 1) * 7 + LETTERS.indexOf(e.name[0]);
}

function keyStep(midi) {    // a black key as the sharp of the white key below
  const sharp = !((midi % 12) in WHITE_STEP);
  const white = sharp ? midi - 1 : midi;
  return { step: (Math.floor(white / 12) - 1) * 7 + WHITE_STEP[white % 12], sharp };
}

function showGhost(midi, target) {
  if (!ui.marksOn.checked || !osmd) return;
  const note = noteIndex.get(eventKey(target));
  const page = note && pageOf(note.parentVoiceEntry.parentStaffEntry.parentMeasure);
  if (!page) return;
  const pageEl = page.el;
  const u = unitPx();
  const top = note.parentVoiceEntry.parentStaffEntry.parentMeasure.ParentStaffLine.PositionAndShape.AbsolutePosition.y;
  const pos = note.PositionAndShape.AbsolutePosition;   // the notehead's middle
  const { step, sharp } = keyStep(midi);
  // Half staff spaces down from the top line (the lines are at 0, 2 … 8),
  // counted from the written note, so it's right under an 8va too.
  let k = Math.round((pos.y - top) * 2) - (step - writtenStep(target));
  let arrow = "";
  if (k < -2 * GHOST_MAX_LEDGER - 1) { k = -2 * GHOST_MAX_LEDGER - 1; arrow = "↑"; }
  if (k > 8 + 2 * GHOST_MAX_LEDGER + 1) { k = 8 + 2 * GHOST_MAX_LEDGER + 1; arrow = "↓"; }

  // Drawn in a box from 7 spaces above the staff to 7 below, beside the
  // note: where a second in a chord would go.
  const NS = "http://www.w3.org/2000/svg";
  const W = 6, ABOVE = 7, H = 4 + 2 * ABOVE;
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "ghost-note");
  // One at a time beside a note: another wrong key for it replaces the last.
  const key = eventKey(target);
  for (const old of pageEl.querySelectorAll(".ghost-note")) if (old.dataset.key === key) old.remove();
  svg.dataset.key = key;
  svg.setAttribute("width", W * u);
  svg.setAttribute("height", H * u);
  const cx = W / 2 * u;
  const x = (pos.x + (sharp ? 2.3 : 1.4)) * u;
  svg.style.left = `${x - cx + page.dx}px`;
  svg.style.top = `${(top - ABOVE) * u + page.dy}px`;
  svg.style.animationDuration = `${GHOST_MS}ms`;
  const y = (kk) => (ABOVE + kk / 2) * u;
  const add = (tag, attrs, text) => {
    const el = document.createElementNS(NS, tag);
    for (const [a, v] of Object.entries(attrs)) el.setAttribute(a, v);
    if (text) el.textContent = text;
    svg.append(el);
  };
  const stroke = { stroke: GHOST_COLOR, "stroke-linecap": "round" };
  const ledger = (kk) => add("line", { ...stroke, x1: cx - 1.1 * u, x2: cx + 1.1 * u, y1: y(kk), y2: y(kk), "stroke-width": Math.max(1, 0.13 * u) });
  for (let kk = -2; kk >= k; kk -= 2) ledger(kk);
  for (let kk = 10; kk <= k; kk += 2) ledger(kk);
  const r = 0.42 * u, sw = Math.max(1.5, 0.24 * u);
  add("line", { ...stroke, x1: cx - r, y1: y(k) - r, x2: cx + r, y2: y(k) + r, "stroke-width": sw });
  add("line", { ...stroke, x1: cx - r, y1: y(k) + r, x2: cx + r, y2: y(k) - r, "stroke-width": sw });
  const label = { fill: GHOST_COLOR, "text-anchor": "middle", "dominant-baseline": "central", "font-size": 1.7 * u, "font-weight": 700 };
  if (sharp) add("text", { ...label, x: cx - 1.15 * u, y: y(k) }, "♯");
  if (arrow) add("text", { ...label, x: cx, y: y(k) + (arrow === "↑" ? -1.3 : 1.3) * u }, arrow);
  svg.addEventListener("animationend", () => svg.remove());
  pageEl.append(svg);
}

// ------------------------------------------------- results and ladder ----
// Rounded down, so 94.96% never shows as a passing 95.0%.
const percent = (a) => `${(Math.floor(a * 1000) / 10).toFixed(1)}%`;

function duration(seconds) {
  const s = Math.round(seconds);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

function setTempo(bpm) {
  ui.tempo.value = bpm;
  state.bpm = bpm;
  ui.tempoValue.textContent = bpm;
  saveSettings();
}

function hideResults() {
  ui.results.hidden = true;
}

// The card shown at the end of a run: how it went, against your best at this
// tempo, and where it leaves you on the ladder.
function showResults(r, outcome) {
  const ex = currentExercise();
  const range = ex?.tempo;
  const bpm = `♩ = ${r.bpm}`;

  ui.resultsTitle.textContent = outcome.pass ? `Passed ${bpm}${outcome.newTop ? "!" : ""}` : "Run complete";
  ui.results.dataset.pass = outcome.pass ? (outcome.newTop ? "new" : "yes") : "no";
  ui.resultsSub.textContent = [
    ex?.label, HANDS_LABEL[handsKey()].toLowerCase(),
    r.tempoChanged ? `${bpm} (changed during the run)` : bpm,
    r.wait ? "with Wait for me" : "in time",
    r.full ? null : `from measure ${ui.from.value}`,
  ].filter(Boolean).join(" · ");

  const rows = [
    ["Accuracy", percent(r.accuracy)],
    ["Right notes", `${r.hit} of ${r.notes}`],
    ["Wrong notes", r.wrong],
    ...(r.wait ? [] : [["Missed", r.missed]]),
    ["Clean measures", `${r.clean} of ${r.measures}`],
    ["Time", duration(r.seconds)],
    ["Evenness", r.evenness?.score != null ? `${r.evenness.score} / 100` : "–"],
  ];
  ui.resultsStats.replaceChildren(...rows.flatMap(([k, v]) => {
    const dt = document.createElement("dt"); dt.textContent = k;
    const dd = document.createElement("dd"); dd.textContent = v;
    return [dt, dd];
  }));

  // Personal best, for whole runs at one tempo.
  const kind = r.wait ? " with Wait for me" : "";
  let best = "";
  if (outcome.newBest && outcome.prevBest) {
    best = `New personal best at ${bpm}${kind}: up from ${percent(outcome.prevBest.accuracy)}.`;
  } else if (outcome.newBest) {
    best = `Your first whole run at ${bpm}${kind}: the score to beat next time.`;
  } else if (outcome.prevBest) {
    best = `Your best at ${bpm}${kind}: ${percent(outcome.prevBest.accuracy)}.`;
  }
  if (outcome.newEvenness && outcome.prevEvenness != null) {
    best += ` New best evenness: ${r.evenness.score}, up from ${outcome.prevEvenness}.`;
  } else if (outcome.prevEvenness != null) {
    best += ` Best evenness: ${outcome.prevEvenness}.`;
  }
  best = best.trim();
  ui.resultsBest.textContent = best;
  ui.resultsBest.hidden = !best;
  showEvenness(r.evenness);

  // The ladder.
  const next = outcome.pass && range ? nextTempo(outcome.top, range) : null;
  let ladder;
  if (outcome.pass && outcome.newTop) {
    ladder = outcome.prevTop == null ? `First step on the ladder: ${bpm}.`
      : `Up the ladder from ♩ = ${outcome.prevTop} to ${r.bpm}.`;
    if (range && r.bpm >= range[1]) ladder += " That's the book's top tempo: well done!";
  } else if (outcome.pass) {
    ladder = `Passed again. Your top tempo here is ♩ = ${outcome.top}.`;
  } else {
    ladder = `To pass ${bpm}: ${failReason(r)}.`;
  }
  if (next != null && next !== r.bpm) ladder += ` Next: ♩ = ${next}.`;
  ui.resultsLadder.textContent = ladder;

  ui.resultsNext.hidden = next == null || next === r.bpm;
  ui.resultsNext.dataset.tempo = next ?? "";
  ui.resultsNext.textContent = `Try ♩ = ${next}`;
  ui.resultsHint.textContent = ui.resultsNext.hidden ? "Sustain pedal or Space: play again"
    : `Sustain pedal: try ♩ = ${next} · Space: again at ${bpm}`;
  ui.results.hidden = false;
  resultsShownAt = performance.now();
}

// How even the run was, and each finger's timing and loudness against the
// rest of its hand (evenness.js).
const ORDINAL = ["", "1st", "2nd", "3rd", "4th", "5th"];
const signed = (x, unit = "") => `${x > 0 ? "+" : x < 0 ? "−" : ""}${Math.abs(x)}${unit}`;

function showEvenness(ev) {
  const el = ui.resultsEvenness;
  el.hidden = !ev;
  if (!ev) { el.replaceChildren(); return; }
  const make = (tag, text, cls) => {
    const x = document.createElement(tag);
    if (text != null) x.textContent = text;
    if (cls) x.className = cls;
    return x;
  };
  const parts = [`Timing: within ±${Math.round(ev.timingMs)} ms of even`];
  parts.push(ev.loudnessPct != null ? `loudness: ±${Math.round(ev.loudnessPct)}%`
    : "loudness needs a MIDI keyboard");
  const out = [make("p", parts.join(" · "))];
  for (const [hand, h] of Object.entries(ev.hands)) {
    const table = make("table", null, "fingers");
    const head = make("tr");
    head.append(make("th", HANDS_LABEL[hand]), ...[1, 2, 3, 4, 5].map((f) => make("th", String(f))));
    const timing = make("tr"), loud = make("tr");
    timing.append(make("th", "Timing (ms)"));
    loud.append(make("th", "Loudness"));
    for (let f = 1; f <= 5; f++) {
      const s = h.fingers[f];
      const weak = ev.weakest?.hand === hand && ev.weakest.finger === f ? "weak" : "";
      timing.append(make("td", s.late != null ? signed(Math.round(s.late)) : "–", weak));
      loud.append(make("td", s.loud != null ? signed(Math.round(100 * s.loud), "%") : "–", weak));
    }
    table.append(head, timing, loud);
    out.push(table);
  }
  const w = ev.weakest;
  if (w) {
    const how = [w.late > 0 ? `${Math.round(w.late)} ms behind` : null,
      w.loud < 0 ? `${Math.round(-100 * w.loud)}% softer` : null].filter(Boolean).join(" and ");
    out.push(make("p", `Weakest: ${HANDS_LABEL[w.hand].toLowerCase()}, ${ORDINAL[w.finger]} finger (${how} than the others).`, "weakest"));
  }
  el.replaceChildren(...out);
}

// Beside the tempo slider: a dot for each step from 60 to 108, filled up to the
// highest tempo passed, for the hands you're playing.
function updateLadder() {
  const ex = currentExercise();
  const range = ex?.tempo;
  ui.ladder.hidden = !range;
  if (!range) return;
  const key = handsKey();
  const top = topTempo(progress, ex.id, key);
  ui.ladderPips.replaceChildren(...rungs(range).map((t) => {
    const dot = document.createElement("span");
    if (top != null && top >= t) dot.className = "on";
    return dot;
  }));
  // The dots say it at a glance; the words are for the tooltip and screen readers.
  const passed = `${HANDS_LABEL[key]}: ${top == null ? "no tempo passed yet" : `passed ♩ = ${top}${top >= range[1] ? " ✓" : ""}`}`;
  ui.ladderText.textContent = passed;
  ui.ladder.title = `${passed}.\n\n`
    + `The tempo ladder, from the book's first metronome mark to its second, ${range[0]} to ${range[1]}. `
    + "To pass a tempo, play from measure 1 to the end with Wait for me off, without changing the tempo, "
    + "at 95% accuracy or better (wrong notes count against it). Kept separately for each hand and both.";
}

// ------------------------------------------------- the exercise map ----
// The exercise menu is a map of the book: each exercise's cell fills with
// amber as its top tempo passed hands together climbs the ladder, solid with
// a ✓ at the book's top tempo. Exercises played without passing a tempo yet
// get an amber outline.
let chosen = null;          // the exercise picked, which may still be loading

function chooseExercise(ex) {
  chosen = ex;
  ui.exercise.textContent = ex.label;
  history.replaceState(null, "", "?ex=" + ex.id);
  saveSettings();           // saves the old exercise's tempo before the switch
  loadExercise(ex);
}

function mapCell(ex) {
  const top = topTempo(progress, ex.id, "both");
  const tried = top == null && runCount(progress, ex.id, "both") > 0;
  const range = ex.tempo;
  const done = top != null && range && top >= range[1];
  const cell = document.createElement("button");
  cell.className = "map-cell" + (done ? " done" : tried ? " tried" : "");
  if (ex === chosen) { cell.classList.add("current"); cell.setAttribute("aria-current", "true"); }
  if (top != null && range) {
    const steps = rungs(range);
    const reached = Math.max(0.5, steps.filter((t) => t <= top).length);
    const fill = document.createElement("span");
    fill.className = "fill";
    fill.style.height = `${Math.min(1, reached / steps.length) * 100}%`;
    cell.append(fill);
  }
  const num = document.createElement("b");
  num.textContent = ex.number;
  const sub = document.createElement("i");
  sub.textContent = top == null ? (tried ? "tried" : "—") : done ? `${top} ✓` : `♩ ${top}`;
  cell.append(num, sub);
  cell.title = `No. ${ex.number}: ` + (top != null
    ? `passed ♩ = ${top} hands together${range ? ` (the book's range is ${range[0]} to ${range[1]})` : ""}`
    : tried ? "played hands together, no tempo passed yet" : "not played hands together yet");
  cell.onclick = () => {
    closeMap();
    if (ex !== chosen) chooseExercise(ex);
  };
  return cell;
}

function updateMap() {
  if (ui.mapPanel.hidden) return;
  const parts = [];
  for (const ex of EXERCISES) {
    if (parts.at(-1)?.part !== ex.part) parts.push({ part: ex.part, exercises: [] });
    parts.at(-1).exercises.push(ex);
  }
  ui.mapParts.replaceChildren(...parts.flatMap(({ part, exercises }) => {
    const h = document.createElement("h3");
    h.textContent = part.title;
    const grid = document.createElement("div");
    grid.className = "map-grid";
    grid.append(...exercises.map(mapCell));
    return [h, grid];
  }));
}

function openMap() {
  closeOptions(false);
  ui.backupPanel.hidden = true;
  ui.mapPanel.hidden = false;
  updateMap();
  placeUnderHeader(ui.mapPanel);
  const left = ui.exercise.getBoundingClientRect().left;
  ui.mapPanel.style.left = `${Math.max(12, Math.min(left, innerWidth - ui.mapPanel.offsetWidth - 12))}px`;
  ui.exercise.setAttribute("aria-expanded", "true");
  (ui.mapParts.querySelector(".current") || ui.mapParts.querySelector("button"))?.focus();
}

function closeMap(focus = true) {
  if (ui.mapPanel.hidden) return;
  ui.mapPanel.hidden = true;
  ui.exercise.setAttribute("aria-expanded", "false");
  if (focus) ui.exercise.focus();
}

// The arrow keys move between cells as they're laid out on screen.
function mapKey(e) {
  const cells = [...ui.mapParts.querySelectorAll(".map-cell")];
  const i = cells.indexOf(document.activeElement);
  if (i < 0) return;
  let next = null;
  if (e.key === "ArrowLeft") next = cells[i - 1];
  else if (e.key === "ArrowRight") next = cells[i + 1];
  else if (e.key === "Home") next = cells[0];
  else if (e.key === "End") next = cells.at(-1);
  else if (e.key === "ArrowUp" || e.key === "ArrowDown") {
    const at = cells[i].getBoundingClientRect();
    const down = e.key === "ArrowDown";
    let best = Infinity;
    for (const c of cells) {
      const r = c.getBoundingClientRect();
      const dy = down ? r.top - at.bottom : at.top - r.bottom;
      if (dy < -1) continue;
      const cost = dy * 1000 + Math.abs(r.left - at.left);
      if (cost < best) { best = cost; next = c; }
    }
  } else return;
  e.preventDefault();
  next?.focus();
}

function setUpMap() {
  ui.exercise.onclick = () => (ui.mapPanel.hidden ? openMap() : closeMap());
  ui.mapPanel.addEventListener("keydown", mapKey);
  document.addEventListener("pointerdown", (e) => {
    if (!ui.mapPanel.hidden && !ui.mapPanel.contains(e.target) && !ui.exercise.contains(e.target)) closeMap(false);
  });
  window.addEventListener("resize", () => closeMap(false));
}

// ---------------------------------------------------------------- setup ----
function updateStats() {
  if (!state.hands.size) { ui.stats.textContent = ""; return; }
  const total = state.userEvents.filter((e) => !e.skipped).length;
  ui.stats.textContent = `${state.stats.hit}/${total} · ${state.stats.wrong} wrong`
    + (state.wait ? "" : ` · ${state.stats.missed} missed`);
}

async function loadExercise(ex) {
  pause();
  ui.message.textContent = "Loading…";
  // "no-cache": always ask the server whether the score changed (a cheap
  // "not modified" if it didn't), instead of reusing a cached copy unchecked.
  const res = await fetch(ex.file, { cache: "no-cache" });
  if (!res.ok) throw new Error(`${ex.file}: ${res.status} ${res.statusText}`);
  const text = await res.text();
  const score = parseMusicXML(text);
  state.score = score;
  state.events = score.events;
  inferFingers(score.events, score.played);   // for the evenness of each finger
  document.title = `${score.title} · Hanon practice player`;
  // This exercise's saved tempo and starting measure, else the score's own.
  state.exerciseId = ex.id;
  const saved = settings.exercises[ex.id] || {};
  const tempo = Number(saved.tempo);
  state.bpm = tempo >= Number(ui.tempo.min) && tempo <= Number(ui.tempo.max)
    ? Math.round(tempo) : Math.round(score.tempo);
  ui.tempo.value = state.bpm;
  ui.tempoValue.textContent = state.bpm;
  ui.from.max = score.written.length;
  const from = Number(saved.from);
  ui.from.value = Number.isInteger(from) && from >= 1 && from <= score.written.length ? from : 1;
  showExerciseText(ex);

  if (window.opensheetmusicdisplay) {
    if (!osmd) {
      osmd = new opensheetmusicdisplay.OpenSheetMusicDisplay(ui.score, {
        // Redrawn on resize by renderScore(), which also places margin notes.
        autoResize: false, backend: "svg", drawTitle: false, drawComposer: false,
        drawPartNames: false, drawFingerings: true,
        newSystemFromXML: true,  // obey the score's own line breaks
        cursorsOptions: [{ type: 0, color: "#f5a623", alpha: 0.45, follow: false }],
      });
      osmd.zoom = 0.7;
      // Measure numbers only at the start of each line: in a score full of
      // finger numbers, small numbers over every other measure are confusing.
      osmd.EngravingRules.RenderMeasureNumbersOnlyAtSystemStart = true;
    }
    const { xml, notes } = takeMarginNotes(text);
    marginNotes = notes;
    forcedBreaks = [];
    marks.clear();    // the old exercise's
    placeBookText(false);
    await osmd.load(xml);
    renderScore();
  } else {
    ui.score.textContent = "The sheet-music library didn't load, so only the falling notes are shown.";
  }

  setHands();
  resize();
  ui.message.textContent = "";
}

// ------------------------------------------------------ score pane size ----
const SCORE_HEIGHT_KEY = "hanon.scoreHeight";

function setScoreHeight(px, save = true) {
  const header = document.querySelector("header").offsetHeight;
  // Leave the falling notes and keyboard their minimum height (from the CSS).
  const rollMin = parseFloat(getComputedStyle(ui.canvas).minHeight) || 0;
  const max = Math.max(60, window.innerHeight - header - ui.splitter.offsetHeight - rollMin);
  const h = Math.round(Math.min(max, Math.max(60, px)));
  ui.scoreWrap.style.flexBasis = h + "px";
  ui.splitter.setAttribute("aria-valuenow", String(h));
  if (save) localStorage.setItem(SCORE_HEIGHT_KEY, String(h));
}

function setupSplitter() {
  const saved = parseInt(localStorage.getItem(SCORE_HEIGHT_KEY), 10);
  if (saved) setScoreHeight(saved, false);
  let drag = null;
  ui.splitter.addEventListener("pointerdown", (e) => {
    drag = { y: e.clientY, h: ui.scoreWrap.offsetHeight };
    ui.splitter.setPointerCapture(e.pointerId);
    ui.splitter.classList.add("dragging");
    e.preventDefault();
  });
  ui.splitter.addEventListener("pointermove", (e) => {
    if (drag) setScoreHeight(drag.h + e.clientY - drag.y);
  });
  const end = () => { drag = null; ui.splitter.classList.remove("dragging"); };
  ui.splitter.addEventListener("pointerup", end);
  ui.splitter.addEventListener("pointercancel", end);
  ui.splitter.addEventListener("dblclick", () => {
    localStorage.removeItem(SCORE_HEIGHT_KEY);
    ui.scoreWrap.style.flexBasis = "";
  });
  ui.splitter.addEventListener("keydown", (e) => {
    const step = e.shiftKey ? 60 : 20;
    if (e.key === "ArrowUp") setScoreHeight(ui.scoreWrap.offsetHeight - step);
    else if (e.key === "ArrowDown") setScoreHeight(ui.scoreWrap.offsetHeight + step);
    else return;
    e.preventDefault();
  });
  // Keep a saved height sensible when the window gets smaller.
  window.addEventListener("resize", () => {
    if (ui.scoreWrap.style.flexBasis && ui.rollOn.checked) setScoreHeight(ui.scoreWrap.offsetHeight, false);
  });
}

async function loadCatalogue() {
  const res = await fetch(CATALOGUE_FILE, { cache: "no-cache" });
  if (!res.ok) throw new Error(`${CATALOGUE_FILE}: ${res.status} ${res.statusText}`);
  const catalogue = await res.json();
  for (const part of catalogue.parts) {
    for (const ex of part.exercises) EXERCISES.push({ ...ex, label: `No. ${ex.number}`, part });
  }
}

// Text with **bold** spans (the book prints some numbers in bold), built as
// DOM nodes so nothing in the text is ever treated as HTML.
function richText(tag, text, className) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  text.split(/\*\*(.+?)\*\*/).forEach((piece, i) => {
    if (!piece) return;
    if (i % 2) {
      const b = document.createElement("strong");
      b.textContent = piece;
      el.append(b);
    } else {
      el.append(piece);
    }
  });
  return el;
}

// The book's words for this exercise, in the book's order: the part heading,
// the exercise's own text, the advice for the whole part, after the part's
// last exercise its closing words, then footnotes.
// The book prints each exercise's heading and instructions above its music,
// its footnotes at the foot of the page, and the advice and footnotes for the
// whole part only with the part's first exercise. The score panel shows them
// the same way, with any editor's notes of ours set apart below.
function showExerciseText(ex) {
  const part = ex.part;
  const first = part.exercises[0]?.id === ex.id;
  const el = ui.scoreText;
  // A heading the book prints over a group of exercises ("Turning the thumb
  // under.", over No. 32) comes before the exercise's own label.
  el.replaceChildren(...(ex.heading ? [richText("p", ex.heading, "heading")] : []), richText("h3", ex.label));
  // The fingers the exercise trains, printed as the book does: "(3-4)" at the
  // start of its text.
  (ex.text || []).forEach((t, i) => {
    el.append(richText("p", i === 0 && ex.fingers ? `(${ex.fingers}) ${t}` : t));
  });
  if (ex.fingers && !ex.text?.length) el.append(richText("p", `(${ex.fingers})`));
  if (first) for (const t of part.text || []) el.append(richText("p", t));
  el.hidden = false;

  // The words the book prints below the music of a part's last exercise.
  const end = part.exercises.at(-1)?.id === ex.id ? part.end : null;
  ui.scoreEnd.replaceChildren(...(end ? [richText("h3", end.heading),
    ...(end.text || []).map((t) => richText("p", t))] : []));
  ui.scoreEnd.hidden = !end;

  const notes = [...(ex.notes || []), ...(first ? part.notes || [] : [])];
  ui.scoreNotes.replaceChildren(...notes.map((t) => richText("p", t)));
  ui.scoreNotes.hidden = notes.length === 0;

  // Suggestions of ours, not the book's: set apart and labelled as such.
  const ed = ex.editorial || [];
  ui.scoreEditorial.replaceChildren(
    ...(ed.length ? [richText("h4", "Editor's notes (not in the book)")] : []),
    ...ed.map((t) => richText("p", t)));
  ui.scoreEditorial.hidden = ed.length === 0;

  // The book's double metronome mark: start at the first, work up to the second.
  ui.tempoMarks.replaceChildren(...(ex.tempo || []).map((v) => new Option(String(v), String(v))));
  ui.tempo.title = ex.tempo ? `Tempo. The book's metronome mark: ♩ = ${ex.tempo[0]} to ${ex.tempo[1]}` : "Tempo";
}

// ------------------------------------------------------- falling notes ----
// With "Falling notes" unticked, the falling notes, the on-screen keyboard and
// the splitter above them are hidden, and the score takes the whole window.
function updateRollVisibility() {
  const on = ui.rollOn.checked;
  document.body.classList.toggle("no-roll", !on);
  $("notice-keys").hidden = !on;   // no on-screen keys to click
  if (on) { resize(); draw(); }
}

// -------------------------------------------------------------- settings ----
// Practice settings survive a reload. Tempo and starting measure are kept for
// each exercise, since each one is worked up from 60 to 108 on its own.
const SETTINGS_KEY = "hanon.settings";
const TOGGLES = ["wait", "follow", "metronome", "soundMine", "noteNames", "rollOn", "marksOn", "paperOn"];

function readSettings() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(SETTINGS_KEY)); } catch { /* unreadable: start fresh */ }
  if (!saved || typeof saved !== "object") saved = {};
  if (!saved.exercises || typeof saved.exercises !== "object") saved.exercises = {};
  delete saved.speedOn;   // the speed meter's, which is gone
  return saved;
}
const settings = readSettings();

function saveSettings() {
  settings.mode = ui.mode.value;
  for (const k of TOGGLES) settings[k] = ui[k].checked;
  if (chosen) settings.exercise = chosen.id;
  // state.exerciseId is the exercise on screen: when switching, this saves
  // the old one's tempo before the new one loads.
  if (state.exerciseId) {
    settings.exercises[state.exerciseId] = { tempo: state.bpm, from: parseInt(ui.from.value, 10) || 1 };
  }
  try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings)); } catch { /* storage full or blocked */ }
}

function restoreSettings() {
  if ([...ui.mode.options].some((o) => o.value === settings.mode)) ui.mode.value = settings.mode;
  for (const k of TOGGLES) if (typeof settings[k] === "boolean") ui[k].checked = settings[k];
  state.wait = ui.wait.checked;
  updateRollVisibility();
}

async function init() {
  setupSplitter();
  localStorage.removeItem("hanon.aboutOpen");   // the old About panel's open state
  try {
    await loadCatalogue();
  } catch (err) {
    ui.message.textContent = "Couldn't load the exercise list: " + err.message;
    return;
  }
  restoreSettings();
  const wanted = new URLSearchParams(location.search).get("ex") || settings.exercise;
  const ex = EXERCISES.find((e) => e.id === wanted) || EXERCISES[0];
  chosen = ex;
  ui.exercise.textContent = ex.label;
  setUpMap();

  ui.play.onclick = togglePlay;
  ui.noticeConnect.onclick = connectMidi;
  ui.noticePlay.onclick = play;
  ui.restart.onclick = restart;
  ui.mode.onchange = setHands;
  ui.wait.onchange = () => {
    state.wait = ui.wait.checked;
    state.run.wait = runStarted() ? state.run.wait || state.wait : state.wait;
    state.waiting = false;
    reanchor();
    updateFollowControl();
    updateStats();
  };
  ui.tempo.oninput = () => {
    state.time = currentTime();
    state.bpm = parseInt(ui.tempo.value, 10);
    ui.tempoValue.textContent = state.bpm;
    if (runStarted()) state.run.tempoChanged = true; else state.run.bpm = state.bpm;
    reanchor();
  };
  ui.resultsAgain.onclick = restart;
  ui.resultsClose.onclick = hideResults;
  ui.resultsNext.onclick = () => {
    setTempo(Number(ui.resultsNext.dataset.tempo));
    restart();
  };
  ui.from.onchange = restart;
  setUpBackup();
  setUpOptions();
  ui.midi.onclick = connectMidi;
  // Allowed MIDI on an earlier visit: connect now instead of waiting for a click.
  navigator.permissions?.query({ name: "midi" })
    .then((perm) => { if (perm.state === "granted") connectMidi(); })
    .catch(() => { /* this browser can't say: wait for the click */ });
  // Save after each control's own handler has run.
  ui.rollOn.addEventListener("change", updateRollVisibility);
  ui.marksOn.addEventListener("change", updateMarksVisibility);
  ui.paperOn.addEventListener("change", () => { if (osmd && state.score) { renderScore(); ui.scoreWrap.scrollTop = 0; } });
  for (const el of [ui.mode, ui.wait, ui.follow, ui.metronome, ui.soundMine, ui.noteNames, ui.rollOn, ui.marksOn, ui.paperOn, ui.tempo, ui.from]) {
    el.addEventListener("change", saveSettings);
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !ui.mapPanel.hidden) { closeMap(); return; }
    if (e.key === "Escape" && !ui.optionsPanel.hidden) { closeOptions(); return; }
    if (e.key === "Escape" && !ui.backupPanel.hidden) { closeBackup(); return; }
    if (e.key === "Escape" && !ui.results.hidden) { hideResults(); return; }
    if (e.code === "Space" && !["INPUT", "SELECT", "BUTTON"].includes(e.target.tagName)) {
      e.preventDefault();
      togglePlay();
    }
  });

  const pointers = new Map();
  ui.canvas.addEventListener("pointerdown", (e) => {
    const r = ui.canvas.getBoundingClientRect();
    const m = keyAt(e.clientX - r.left, e.clientY - r.top);
    if (m == null) return;
    ui.canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, m);
    noteOn(m, 0.7, true);
  });
  const release = (e) => {
    const m = pointers.get(e.pointerId);
    if (m == null) return;
    pointers.delete(e.pointerId);
    noteOff(m);
  };
  ui.canvas.addEventListener("pointerup", release);
  ui.canvas.addEventListener("pointercancel", release);

  new ResizeObserver(resize).observe(ui.canvas);
  // Redraw the score when its width changes (the library's own resizing is off
  // so that margin notes can be placed after each redraw).
  let scoreWidth = 0, redraw = 0;
  new ResizeObserver(() => {
    const w = ui.scoreWrap.clientWidth;
    if (!osmd || !state.score || Math.abs(w - scoreWidth) < 1) return;
    scoreWidth = w;
    clearTimeout(redraw);
    redraw = setTimeout(renderScore, 150);
  }).observe(ui.scoreWrap);
  loadExercise(ex).catch((err) => { ui.message.textContent = "Couldn't load the score: " + err.message; });
  requestAnimationFrame(tick);
}

// ---- Backup and restore (progress.js) ----

const BACKUP_NUDGE_RUNS = 20;   // runs not backed up before the button gets a dot
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
const longDate = (t) => new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

function ago(t) {
  const day = (d) => Math.floor((d.getTime() - d.getTimezoneOffset() * 60000) / 86400000);
  const days = day(new Date()) - day(new Date(t));
  return days <= 0 ? "today" : days === 1 ? "yesterday" : `${days} days ago (${longDate(t)})`;
}

function updateBackupStatus() {
  const last = lastBackup();
  const { runs, newer, exercises } = countRuns(progress, last);
  let text;
  if (!runs) text = "Nothing to back up yet: no runs played.";
  else if (!last) text = `Not backed up yet: ${plural(runs, "run")} in ${plural(exercises, "exercise")}.`;
  else text = `Last backup saved ${ago(last)}. ${newer ? `${plural(newer, "run")} since then.` : "Nothing new since."}`;
  ui.backupStatus.textContent = text;
  ui.optionsBackupStatus.textContent = text;
  const due = newer >= BACKUP_NUDGE_RUNS;
  ui.backup.classList.toggle("due", due);
  ui.options.classList.toggle("due", due);
  ui.options.title = due ? `Options. ${plural(newer, "run")} not backed up` : "Options";
  ui.backup.title = due ? `${plural(newer, "run")} not backed up. Save your progress to a file, or restore it from one`
    : "Save your progress to a file, or restore it from one";
}

function openBackup() {
  closeOptions(false);
  closeMap(false);
  hideResults();
  placeUnderHeader(ui.backupPanel);
  ui.backupRestore.hidden = true;
  ui.backupResult.textContent = "";
  updateBackupStatus();
  ui.backupPanel.hidden = false;
  ui.backupSave.focus();
}

function closeBackup() {
  ui.backupPanel.hidden = true;
  ui.options.focus();
}

// ---- Options: what's shown, sound, and backup, in a panel under the gear ----

// Panels drop from just under the header, which is taller when its row wraps.
function placeUnderHeader(panel) {
  panel.style.top = `${document.querySelector("header").getBoundingClientRect().bottom + 6}px`;
}

function openOptions() {
  closeMap(false);
  ui.backupPanel.hidden = true;
  updateBackupStatus();
  placeUnderHeader(ui.optionsPanel);
  ui.optionsPanel.hidden = false;
  ui.options.setAttribute("aria-expanded", "true");
  ui.optionsPanel.querySelector("input").focus();
}

function closeOptions(focus = true) {
  if (ui.optionsPanel.hidden) return;
  ui.optionsPanel.hidden = true;
  ui.options.setAttribute("aria-expanded", "false");
  if (focus) ui.options.focus();
}

function setUpOptions() {
  ui.options.onclick = () => (ui.optionsPanel.hidden ? openOptions() : closeOptions());
  ui.optionsClose.onclick = () => closeOptions();
  // A click anywhere else closes it, as a menu would.
  document.addEventListener("pointerdown", (e) => {
    if (!ui.optionsPanel.hidden && !ui.optionsPanel.contains(e.target) && !ui.options.contains(e.target)) closeOptions(false);
  });
}

function backupMessage(text, kind) {
  ui.backupResult.textContent = text;
  ui.backupResult.className = kind;
}

function setUpBackup() {
  let pending = null;   // the backup read from the chosen file, until restored
  ui.backup.onclick = () => (ui.backupPanel.hidden ? openBackup() : closeBackup());
  ui.backupClose.onclick = closeBackup;
  ui.backupSave.onclick = () => {
    const { name, text } = backupFile(progress);
    const url = URL.createObjectURL(new Blob([text], { type: "application/json" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: name });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
    updateBackupStatus();
    backupMessage(`Saved ${name} to your downloads. Keep it somewhere safe, such as cloud storage.`, "ok");
  };
  ui.backupOpen.onclick = () => { ui.backupFile.value = ""; ui.backupFile.click(); };
  ui.backupFile.onchange = async () => {
    const file = ui.backupFile.files[0];
    if (!file) return;
    ui.backupRestore.hidden = true;
    pending = null;
    try {
      pending = readBackup(await file.text());
    } catch (err) {
      backupMessage(err.message, "error");
      return;
    }
    const { runs, exercises } = countRuns(pending.progress);
    if (!runs && !exercises) { backupMessage("This backup has no progress in it.", "error"); return; }
    backupMessage("", "");
    ui.backupRestoreText.textContent = `${pending.saved ? `Backup saved ${longDate(pending.saved)}` : "Backup"}: `
      + `${plural(runs, "run")} in ${plural(exercises, "exercise")}. Restoring adds its runs to the ones here `
      + "and keeps the better of each best and top tempo. Nothing here is lost.";
    ui.backupRestore.hidden = false;
    ui.backupRestoreGo.focus();
  };
  ui.backupRestoreCancel.onclick = () => { pending = null; ui.backupRestore.hidden = true; };
  ui.backupRestoreGo.onclick = () => {
    if (!pending) return;
    const { added } = mergeProgress(progress, pending.progress);
    pending = null;
    ui.backupRestore.hidden = true;
    updateLadder();
    updateMap();
    updateBackupStatus();
    backupMessage(added ? `Restored: ${plural(added, "run")} added.`
      : "Restored. Its runs were all here already; any better bests in it are kept.", "ok");
  };
  updateBackupStatus();
}

// For automated tests: play notes without a MIDI keyboard.
window.hanonPlayer = {
  state, noteOn, noteOff, onMidiMessage, play, pause, seek, restart, progress,
  get osmd() { return osmd; },
};

init();
