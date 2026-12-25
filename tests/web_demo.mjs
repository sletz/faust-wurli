// The demo of the page, rendered: it must sound, stay under full scale and end in silence.
import fs from "node:fs";
import { PianoEngine } from "../web/piano-engine.js";
import { demo } from "../web/demo.js";

const root = new URL("../web/wasm/", import.meta.url), RATE = 44100, BLOCK = 128;
const load = (name) => ({ module: new WebAssembly.Module(fs.readFileSync(new URL(`${name}.wasm`, root))), json: JSON.parse(fs.readFileSync(new URL(`${name}.json`, root))) });
const piano = new PianoEngine({ reed: load("reed"), amplifier: load("amplifier") }, RATE, BLOCK), events = demo(), out = new Float32Array(BLOCK);
const seconds = events.at(-1)[0] + 4;
let next = 0, peak = 0, energy = 0, most = 0, last = 0, notes = 0;
for (let f = 0; f < seconds * RATE; f += BLOCK) {
  for (; next < events.length && events[next][0] <= f / RATE; next += 1) { const [, name, ...args] = events[next]; piano[name](...args); if (name === "noteOn") notes += 1; }
  piano.render(out, BLOCK);
  most = Math.max(most, piano.slots.filter((s) => s.state).length);
  last = 0;
  for (const x of out) { peak = Math.max(peak, Math.abs(x)); energy += x * x; last = Math.max(last, Math.abs(x)); }
}
const db = (x) => (20 * Math.log10(x + 1e-30)).toFixed(1);
console.log(`demo: ${seconds.toFixed(1)} s, ${notes} notes, up to ${most} voices, peak ${db(peak)} dB, rms ${db(Math.sqrt(energy / (seconds * RATE)))} dB, end ${db(last)} dB`);
process.exit(Number.isFinite(energy) && peak > 0.05 && peak < 1 && last < 1e-4 ? 0 : 1);
