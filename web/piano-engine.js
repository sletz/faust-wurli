// The piano around the two Faust programs, for the AudioWorklet and for Node: plugin/PianoHost.h in JavaScript. It gives
// each note a voice (wasm/reed) and sends their sum through wasm/amplifier. The rules are those of the JSFX: 64 notes, a
// voice taken from an older note that fades out in 5 ms, and a pedal that can be half way down.
import { FaustWasmDsp } from "./faust-wasm-dsp.js";

export const NOTES = 64;
const FREE = 0, HELD = 1, PEDALLED = 2, RELEASED = 3; // what a slot is doing
const SILENT = 1e-4;                                  // the level of a reed that nobody hears: -80 dB

/** A Faust program, or several voices of it, whose controls are found by the end of their address. */
export class Program extends FaustWasmDsp {
  constructor(compiled, sampleRate, block, voices = 1) {
    super(compiled, sampleRate, block, voices);
    this.names = new Map();
    for (const [key, index] of this.controls) this.names.set(key.split("/").at(-1), index);
  }
  index(name) {
    const index = this.names.get(name);
    if (index === undefined) throw new Error(`no control ${name}`);
    return index;
  }
  write(index, value, voice = 0) { this.exports.setParamValue(voice * this.stride, index, value); }
  read(index, voice = 0) { return this.exports.getParamValue(voice * this.stride, index); }
}

export class PianoEngine {
  /** @param {{reed, amplifier}} compiled {module, json} of each program */
  constructor(compiled, sampleRate, block = 128) {
    this.sampleRate = sampleRate;
    this.block = block;
    // Two voices for a slot: the note that plays and the one that it cut.
    this.reeds = new Program(compiled.reed, sampleRate, block, 2 * NOTES);
    this.amplifier = new Program(compiled.amplifier, sampleRate, block);
    const c = (name) => this.reeds.index(name);
    this.control = { key: c("key"), gain: c("gain"), gate: c("gate"), pedal: c("pedal"), strike: c("strike"), corrected: c("MLP_corrections"), level: c("level") };
    this.slots = Array.from({ length: NOTES }, (_, i) => ({ index: i, state: FREE, note: 0, age: 0, voice: -1, cut: -1, fade: 0, forced: false }));
    this.fadeLength = Math.floor(sampleRate * 0.005);
    this.age = 0;
    this.pedalValue = 0;
    this.idle = 0;         // frames of silence since the last note: the vibrato turns from the start
    this.lowest = 33;      // the 64 keys of the instrument; 21 to 108 for a whole keyboard
    this.highest = 96;
    this.peak = 0;
  }
  /** Volume, Vibrato or Speaker_character, 0 to 1. */
  set(name, value) { this.amplifier.write(this.amplifier.index(name), value); }
  setCorrections(on) { for (let v = 0; v < 2 * NOTES; v += 1) this.reeds.write(this.control.corrected, on ? 1 : 0, v); }
  setRange(whole) { [this.lowest, this.highest] = whole ? [21, 108] : [33, 96]; }

  noteOn(note, velocity) {
    if (velocity <= 0) { this.noteOff(note); return; }
    if (note < this.lowest || note > this.highest) return;
    // The hammer finds a reed that the pedal lets ring: it is stopped, whatever the pedal does next.
    for (const s of this.slots) if (s.state === PEDALLED && s.note === note) {
      s.state = RELEASED;
      s.forced = true;
      this.reeds.write(this.control.pedal, 0, s.voice);
    }
    const slot = this.slots.find((s) => s.state === FREE) ?? this.leastHeard();
    if (slot.state !== FREE) { slot.cut = slot.voice; slot.fade = this.fadeLength; }
    this.age += 1;
    const voice = slot.cut === 2 * slot.index ? 2 * slot.index + 1 : 2 * slot.index;
    Object.assign(slot, { state: HELD, note, age: this.age, voice, forced: false });
    const { control: c, reeds } = this;
    reeds.write(c.key, note, voice);
    reeds.write(c.gain, Math.min(1, velocity / 127), voice);
    reeds.write(c.pedal, this.pedalValue, voice);
    reeds.write(c.gate, 1, voice);
    reeds.write(c.strike, this.age, voice);
    this.idle = 0;
  }
  // Released notes go first, then the ones that the pedal holds, then the ones under a finger; the oldest of them.
  leastHeard() {
    const rank = (s) => s.age + { [RELEASED]: 0, [PEDALLED]: 1e8, [HELD]: 2e8 }[s.state];
    return this.slots.reduce((a, b) => (rank(b) < rank(a) ? b : a));
  }
  noteOff(note) {
    const held = this.slots.filter((s) => s.state === HELD && s.note === note);
    if (!held.length) return;
    const slot = held.reduce((a, b) => (b.age < a.age ? b : a));
    slot.state = this.released();
    this.reeds.write(this.control.gate, 0, slot.voice);
  }
  released() { return this.pedalValue > 0.15 ? PEDALLED : RELEASED; } // under it, the dampers are all the way down
  /** @param {number} value 0 to 1: the dampers lift between 0.15 and 0.7 */
  pedal(value) {
    if (value === this.pedalValue) return;
    this.pedalValue = value;
    for (const s of this.slots) if (s.state !== FREE && !s.forced) {
      this.reeds.write(this.control.pedal, value, s.voice);
      if (s.state !== HELD) s.state = this.released();
    }
  }
  allOff() {
    this.pedal(0);
    for (const s of this.slots) if (s.state === HELD) { s.state = RELEASED; this.reeds.write(this.control.gate, 0, s.voice); }
  }

  /** Writes n frames, at most `block`, to `out`. */
  render(out, n) {
    const { reeds, amplifier, control } = this, sum = amplifier.input(0), sound = reeds.output(0);
    if (this.idle > 2 * this.sampleRate) { out.fill(0, 0, n); this.peak = 0; return; }
    sum.fill(0, 0, n);
    let sounding = false;
    for (const s of this.slots) {
      if (s.state !== FREE) {
        sounding = true;
        reeds.compute(n, s.voice);
        for (let i = 0; i < n; i += 1) sum[i] += sound[i];
        if (reeds.read(control.level, s.voice) <= SILENT) { s.state = FREE; s.voice = -1; }
      }
      if (s.cut >= 0) {
        sounding = true;
        reeds.compute(n, s.cut);
        for (let i = 0; i < n; i += 1) sum[i] += sound[i] * (Math.max(0, s.fade - i) / this.fadeLength);
        s.fade = Math.max(0, s.fade - n);
        if (s.fade === 0) s.cut = -1;
      }
    }
    amplifier.compute(n);
    const made = amplifier.output(0);
    let peak = 0;
    for (let i = 0; i < n; i += 1) { out[i] = made[i]; peak = Math.max(peak, Math.abs(made[i])); }
    this.peak = Math.max(this.peak, peak);
    this.idle = sounding || peak >= 5e-6 ? 0 : this.idle + n;
  }
}
