// The page: a keyboard, three knobs, a view of the reeds, around the PianoEngine of piano-processor.js.
import { demo } from "./demo.js";

const $ = (id) => document.getElementById(id);
let context, node, whole = false, playing = false, notes = [], peak = 0;
const send = (...messages) => node?.port.postMessage(messages);

// ---- The knobs, dragged up and down, turned by the arrows, put back by a double click
const KNOBS = [["Volume", "Volume", 0.8], ["Vibrato", "Vibrato", 0.5], ["Speaker_character", "Speaker", 0]];
const settings = {};
for (const [name, label, initial] of KNOBS) {
  const knob = document.createElement("div");
  knob.className = "knob";
  knob.tabIndex = 0;
  for (const [k, v] of Object.entries({ role: "slider", "aria-label": label, "aria-valuemin": 0, "aria-valuemax": 100 })) knob.setAttribute(k, v);
  knob.innerHTML = `<svg viewBox="-30 -30 60 60" aria-hidden="true"><path class="track" d="${arc(1)}"/><path class="value"/><circle class="cap" r="19"/><line class="mark" y1="-8" y2="-16"/></svg><b>${label}</b><output></output>`;
  const set = (x) => {
    settings[name] = Math.min(1, Math.max(0, x));
    knob.querySelector(".value").setAttribute("d", arc(settings[name]));
    knob.querySelector(".mark").setAttribute("transform", `rotate(${-135 + 270 * settings[name]})`);
    knob.querySelector("output").textContent = `${Math.round(100 * settings[name])} %`;
    knob.setAttribute("aria-valuenow", Math.round(100 * settings[name]));
    send(["set", name, settings[name]]);
  };
  let from = null;
  knob.addEventListener("pointerdown", (e) => { knob.setPointerCapture(e.pointerId); from = [e.clientY, settings[name]]; });
  knob.addEventListener("pointermove", (e) => { if (from) set(from[1] + (from[0] - e.clientY) / (e.shiftKey ? 800 : 160)); });
  for (const stop of ["pointerup", "pointercancel"]) knob.addEventListener(stop, () => { from = null; });
  knob.addEventListener("dblclick", () => set(initial));
  knob.addEventListener("wheel", (e) => { e.preventDefault(); set(settings[name] - Math.sign(e.deltaY) * 0.02); }, { passive: false });
  knob.addEventListener("keydown", (e) => {
    const step = { ArrowUp: 0.01, ArrowRight: 0.01, ArrowDown: -0.01, ArrowLeft: -0.01, PageUp: 0.1, PageDown: -0.1, Home: -1, End: 1 }[e.key];
    if (step) { e.preventDefault(); set(settings[name] + step); }
  });
  set(initial);
  $("knobs").append(knob);
}
function arc(x) {
  const p = (a) => { const r = ((a - 90) * Math.PI) / 180; return `${(25 * Math.cos(r)).toFixed(2)} ${(25 * Math.sin(r)).toFixed(2)}`; };
  return `M${p(-135)}A25 25 0 ${270 * x > 180 ? 1 : 0} 1 ${p(-135 + 270 * x)}`;
}

// ---- The keyboard
const isBlack = (n) => [1, 3, 6, 8, 10].includes(n % 12);
const whites = (n) => Math.floor(n / 12) * 7 + [0, 1, 1, 2, 2, 3, 4, 4, 5, 5, 6, 6][n % 12]; // white keys below
let keys = [], low, high;
function drawKeys() {
  [low, high] = whole ? [21, 108] : [33, 96];
  const first = whites(low), w = 100 / (whites(high) - first + 1);
  keys = [];
  for (let n = low; n <= high; n += 1) {
    const k = document.createElement("i"), x = (whites(n) - first) * w;
    k.dataset.note = n;
    k.style.left = `${isBlack(n) ? x - 0.3 * w : x}%`;
    k.style.width = `${isBlack(n) ? 0.6 * w : w}%`;
    if (isBlack(n)) k.className = "black";
    keys[n] = k;
  }
  $("keys").replaceChildren(...keys.filter(Boolean));
}
const pointers = new Map();
function move(e) {
  const hit = document.elementFromPoint(e.clientX, e.clientY), n = hit?.parentElement === $("keys") ? Number(hit.dataset.note) : null, was = pointers.get(e.pointerId);
  if (n === was) return;
  if (was) send(["noteOff", was]);
  if (n) { const box = hit.getBoundingClientRect(); send(["noteOn", n, Math.round(35 + 85 * Math.min(1, Math.max(0, (e.clientY - box.top) / box.height)))]); }
  pointers.set(e.pointerId, n);
}
function up(e) { const n = pointers.get(e.pointerId); if (n) send(["noteOff", n]); pointers.delete(e.pointerId); }
$("keys").addEventListener("pointerdown", async (e) => {
  e.preventDefault();
  if (!node) { await start(); return; }
  $("keys").setPointerCapture(e.pointerId);
  pointers.set(e.pointerId, null);
  move(e);
});
$("keys").addEventListener("pointermove", (e) => { if (pointers.has(e.pointerId)) move(e); });
$("keys").addEventListener("pointerup", up);
$("keys").addEventListener("pointercancel", up);

// ---- The reeds: steel tongues, longer in the bass, that swing as their strongest partial does
const canvas = $("reeds"), pen = canvas.getContext("2d");
function drawReeds() {
  const ratio = devicePixelRatio || 1, width = canvas.clientWidth, height = canvas.clientHeight;
  if (canvas.width !== Math.round(width * ratio)) { canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio); }
  pen.setTransform(ratio, 0, 0, ratio, 0, 0);
  pen.clearRect(0, 0, width, height);
  const level = new Map();
  for (const [n, , l] of notes) level.set(n, Math.max(l, level.get(n) ?? 0));
  const step = width / (high - low + 1), time = performance.now() / 1000;
  for (let n = low; n <= high; n += 1) {
    const x = (n - low + 0.5) * step, long = height * (0.86 - (0.5 * (n - 21)) / 87), l = level.get(n) ?? 0;
    const shown = l > 0 ? Math.min(1, Math.max(0, 1 + (20 * Math.log10(l)) / 60)) : 0, sway = shown * step * 0.9 * Math.sin(time * 40 + n);
    pen.beginPath();
    pen.moveTo(x, 6);
    pen.quadraticCurveTo(x, 6 + 0.6 * long, x + sway, 6 + long);
    pen.lineWidth = Math.max(1.5, step * 0.42);
    pen.strokeStyle = shown ? `color-mix(in srgb, #e2653a ${Math.round(30 + 70 * shown)}%, #6d7680)` : "#6d7680";
    pen.stroke();
  }
  pen.fillStyle = "#4a525a";
  pen.fillRect(0, 0, width, 7);                          // the bar they are screwed to
  const db = Math.max(0, 1 + (20 * Math.log10(peak + 1e-9)) / 60);
  pen.fillStyle = peak > 0.98 ? "#ff3b1f" : "#e2653a";
  pen.fillRect(0, height - 3, Math.min(1, db) * width, 3); // the level of the output, over 60 dB
}

// ---- Sound
// All the clicks made while it loads wait for the same engine.
let loading;
async function load() {
  context = new AudioContext({ latencyHint: "interactive" });
  context.onstatechange = status;
  $("status").textContent = "Loading…";
  const compile = async (name) => {
    const [bytes, json] = await Promise.all([fetch(`wasm/${name}.wasm`).then((r) => r.arrayBuffer()), fetch(`wasm/${name}.json`).then((r) => r.json())]);
    return { module: await WebAssembly.compile(bytes), json };
  };
  const [reed, amplifier] = await Promise.all([compile("reed"), compile("amplifier"), context.audioWorklet.addModule("piano-processor.js")]);
  node = new AudioWorkletNode(context, "wurli", { numberOfInputs: 0, outputChannelCount: [2], processorOptions: { compiled: { reed, amplifier } } });
  node.onprocessorerror = () => { $("status").textContent = "The audio engine stopped: reload the page"; };
  node.port.onmessage = ({ data }) => telemetry(data);
  send(...Object.entries(settings).map(([name, x]) => ["set", name, x]), ["setRange", whole], ["setCorrections", $("corrections").getAttribute("aria-pressed") === "true"]);
  node.connect(context.destination);
}
async function start() {
  await (loading ??= load());
  await context.resume();
  status();
}
function status() {
  const on = context?.state === "running" && node;
  $("audio").textContent = on ? "Audio on" : "Start audio";
  $("audio").classList.toggle("lit", !on);
  $("status").textContent = on ? `${notes.length} ${notes.length === 1 ? "note" : "notes"}, ${context.sampleRate / 1000} kHz` : "Audio is off";
}
function telemetry(t) {
  if (t.notes.length !== notes.length) { notes = t.notes; status(); }
  ({ notes, peak } = t);
  playing = t.demo;
  $("demo").setAttribute("aria-pressed", playing);
  $("pedal").setAttribute("aria-pressed", t.pedal > 0.15);
  const down = new Set(notes.filter(([, held]) => held).map(([n]) => n));
  keys.forEach((k, n) => k.classList.toggle("down", down.has(n)));
  requestAnimationFrame(drawReeds);
}

// ---- Buttons
$("audio").addEventListener("click", () => (context?.state === "running" ? context.suspend() : start()));
$("corrections").addEventListener("click", () => {
  const on = $("corrections").getAttribute("aria-pressed") !== "true";
  $("corrections").setAttribute("aria-pressed", on);
  send(["setCorrections", on]);
});
$("range").addEventListener("click", () => {
  whole = !whole;
  $("range").setAttribute("aria-pressed", whole);
  send(["allOff"], ["setRange", whole]);
  drawKeys();
  drawReeds();
});
$("demo").addEventListener("click", async () => { if (playing) send(["demo", null]); else { await start(); send(["demo", demo()]); } });
const panic = () => { held.clear(); send(["demo", null], ["allOff"]); };
$("panic").addEventListener("click", panic);
$("pedal").addEventListener("pointerdown", (e) => { $("pedal").setPointerCapture(e.pointerId); send(["pedal", 1]); });
for (const stop of ["pointerup", "pointercancel"]) $("pedal").addEventListener(stop, () => send(["pedal", 0]));

// By position, so that AZERTY and QWERTY play the same keys
const CODES = ["KeyA", "KeyW", "KeyS", "KeyE", "KeyD", "KeyF", "KeyT", "KeyG", "KeyY", "KeyH", "KeyU", "KeyJ", "KeyK", "KeyO", "KeyL", "KeyP", "Semicolon"];
const held = new Map();
let octave = 5;
addEventListener("keydown", (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.code === "Space" && !e.target.matches("button")) { e.preventDefault(); if (!e.repeat) send(["pedal", 1]); return; }
  if (e.repeat) return;
  if (e.code === "Escape") panic();
  if (e.code === "Digit1" || e.code === "Digit2") octave = Math.min(7, Math.max(2, octave + (e.code === "Digit2" ? 1 : -1)));
  const k = CODES.indexOf(e.code);
  if (k < 0 || held.has(e.code)) return;
  held.set(e.code, 12 * octave + k);
  send(["noteOn", 12 * octave + k, 92]);
});
addEventListener("keyup", (e) => {
  if (e.code === "Space" && !e.target.matches("button")) send(["pedal", 0]);
  const n = held.get(e.code);
  if (n) { held.delete(e.code); send(["noteOff", n]); }
});
addEventListener("blur", () => { held.forEach((n) => send(["noteOff", n])); held.clear(); send(["pedal", 0]); });

let access = null;
$("midi").addEventListener("click", async () => {
  if (!navigator.requestMIDIAccess) { $("status").textContent = "This browser has no MIDI input: use Chrome, Edge or Firefox"; return; }
  try {
    access ??= await navigator.requestMIDIAccess();
  } catch (e) { $("status").textContent = `MIDI refused by the browser: ${e.message}`; return; }
  await start();
  access.onstatechange = listen;
  listen();
});
function listen() {
  const inputs = [...access.inputs.values()].filter((input) => input.state === "connected");
  for (const input of inputs) input.onmidimessage = midi;
  $("midi").textContent = `MIDI: ${inputs.length || "no"} input${inputs.length > 1 ? "s" : ""}`;
  $("midi").title = inputs.map((input) => input.name).join(", ") || "Plug in a MIDI keyboard: it will be found";
  $("midi").setAttribute("aria-pressed", inputs.length > 0);
}
function midi({ data: [state, a, b] }) {
  const kind = state & 0xf0;
  if (kind === 0x90 && b) send(["noteOn", a, b]);
  else if (kind === 0x80 || kind === 0x90) send(["noteOff", a]);
  else if (kind === 0xb0 && a === 64) send(["pedal", b / 127]);
  else if (kind === 0xb0 && (a === 120 || a === 123)) send(["allOff"]);
}

drawKeys();
drawReeds();
addEventListener("resize", drawReeds);
