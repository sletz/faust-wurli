// AudioWorklet of the page: PianoEngine in the audio thread.
import { PianoEngine } from "./piano-engine.js";

registerProcessor("wurli", class extends AudioWorkletProcessor {
  constructor({ processorOptions: { compiled } }) {
    super();
    this.piano = new PianoEngine(compiled, sampleRate);
    this.wait = 0;
    this.score = null;
    this.port.onmessage = ({ data }) => {
      for (const [name, ...args] of data) {
        if (name === "demo") this.demo(args[0]);
        else this.piano[name](...args);
      }
    };
  }
  /** Plays [time, name of a method, its arguments...], sorted; null stops. */
  demo(events) {
    this.piano.allOff();
    this.score = events && { events, next: 0, time: 0 };
  }
  process(_, [out]) {
    const n = out[0].length, s = this.score;
    if (s) {
      while (s.next < s.events.length && s.events[s.next][0] <= s.time) {
        const [, name, ...args] = s.events[s.next];
        this.piano[name](...args);
        s.next += 1;
      }
      s.time += n / sampleRate;
      if (s.next === s.events.length) this.score = null;
    }
    this.piano.render(out[0], n);
    for (let c = 1; c < out.length; c += 1) out[c].set(out[0]);
    if ((this.wait -= n) <= 0) {
      this.wait += sampleRate / 30;
      const { slots, peak, pedalValue, reeds, control } = this.piano, notes = [];
      for (const s of slots) if (s.state) notes.push([s.note, s.state === 1, reeds.read(control.level, s.voice)]);
      this.port.postMessage({ notes, peak, pedal: pedalValue, demo: this.score !== null });
      this.piano.peak = 0;
    }
    return true;
  }
});
