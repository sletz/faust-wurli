// The engine of the page against the JSFX, on a stretch of music with everything that a player does: chords, a pedal pressed
// half way, notes struck again under the pedal, more notes than there are voices.
//   node tests/web_parity.mjs events > build/events.txt      the arguments of tests/render_jsfx.cpp
//   node tests/web_parity.mjs compare build/jsfx.f64 [worst accepted, dB]
import fs from "node:fs";
import { PianoEngine } from "../web/piano-engine.js";

const RATE = 48000, BLOCK = 64, FRAMES = 6 * RATE;
const at = (seconds) => Math.round((seconds * RATE) / BLOCK) * BLOCK;
const events = [];
const play = (t, d, note, velocity) => events.push([at(t), 0x90, note, velocity], [at(t + d), 0x80, note, 0]);
[[0.1, 45], [0.12, 57], [0.14, 60], [0.16, 64]].forEach(([t, n], i) => play(t, 0.6, n, 70 + 15 * i));
events.push([at(0.6), 0xb0, 64, 127], [at(1.3), 0xb0, 64, 50], [at(1.5), 0xb0, 64, 0], [at(1.6), 0xb0, 64, 127]);
for (let i = 0; i < 100; i += 1) play(1.7 + 0.02 * i, 0.1, 21 + ((i * 37) % 88), 30 + ((i * 31) % 97));
events.push([at(4), 0xb0, 64, 0]);
play(4.5, 0.5, 72, 127); play(4.5, 0.5, 76, 40); play(4.5, 0.3, 33, 110);
events.sort((a, b) => a[0] - b[0]);

const [what, file, worst = "-100"] = process.argv.slice(2);
if (what === "events") {
  console.log(`${RATE} ${FRAMES} slider=5:1 ${events.map((e) => e.join(":")).join(" ")}`);
} else {
  const root = new URL("../web/wasm/", import.meta.url);
  const load = (name) => ({ module: new WebAssembly.Module(fs.readFileSync(new URL(`${name}.wasm`, root))),
    json: JSON.parse(fs.readFileSync(new URL(`${name}.json`, root))) });
  const piano = new PianoEngine({ reed: load("reed"), amplifier: load("amplifier") }, RATE, BLOCK);
  piano.setRange(true);
  const bytes = fs.readFileSync(file), theirs = new Float64Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length));
  const out = new Float64Array(BLOCK);
  let next = 0, difference = 0, energy = 0, peak = 0, gap = 0, most = 0;
  const t0 = performance.now();
  for (let f = 0; f < FRAMES; f += BLOCK) {
    for (; next < events.length && events[next][0] <= f; next += 1) {
      const [, state, a, b] = events[next];
      if (state === 0x90) piano.noteOn(a, b); else if (state === 0x80) piano.noteOff(a); else piano.pedal(b / 127);
    }
    piano.render(out, BLOCK);
    most = Math.max(most, piano.slots.filter((s) => s.state).length);
    for (let i = 0; i < BLOCK; i += 1) {
      const x = theirs[f + i], d = x - out[i];
      difference += d * d; energy += x * x; peak = Math.max(peak, Math.abs(x)); gap = Math.max(gap, Math.abs(d));
    }
  }
  const load100 = (performance.now() - t0) / (FRAMES / RATE) / 10, db = 20 * Math.log10(gap / peak);
  console.log(`the page against the JSFX: worst difference ${db.toFixed(1)} dB under the peak (rms ${(10 * Math.log10(difference / energy)).toFixed(1)} dB), up to ${most} voices, ${load100.toFixed(0)} % of real time`);
  process.exit(db <= Number(worst) ? 0 : 1);
}
