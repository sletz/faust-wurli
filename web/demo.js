// The demo of the page: eight bars written for it, with the pedal. [time, method of PianoEngine, arguments...]
const BEAT = 60 / 78;
const CHORDS = [[38, [60, 65, 69, 76]], [43, [59, 65, 69, 76]], [36, [59, 64, 67, 74]], [45, [58, 61, 67, 77]],
  [38, [60, 65, 69, 76]], [43, [59, 63, 65, 74]], [40, [59, 62, 67, 74]], [36, [59, 64, 67, 74]]];
const MELODY = [[0, 1.5, 81], [1.5, 0.5, 79], [2, 1, 77], [3, 1, 76], [4, 2, 74], [6.5, 0.5, 71], [7, 0.5, 72], [7.5, 0.5, 74], [8, 2.5, 76],
  [11, 0.5, 74], [11.5, 0.5, 76], [12, 1.5, 79], [13.5, 0.5, 77], [14, 1, 76], [15, 1, 73], [16, 1.5, 81], [17.5, 0.5, 84], [18, 1, 83], [19, 1, 81],
  [20, 1.5, 80], [21.5, 0.5, 77], [22, 2, 74], [24, 1, 79], [25, 1, 78], [26, 1, 76], [27, 0.5, 74], [27.5, 0.5, 71], [28, 4, 72]];

export function demo() {
  const events = [], note = (t, d, key, velocity) => events.push([t * BEAT, "noteOn", key, velocity], [(t + d) * BEAT, "noteOff", key]);
  CHORDS.forEach(([bass, chord], bar) => {
    const t = 4 * bar, last = bar === CHORDS.length - 1;
    events.push([(t + 0.12) * BEAT, "pedal", 1], [(t + (last ? 6 : 3.95)) * BEAT, "pedal", 0]);
    note(t, last ? 5 : 1.4, bass, 84);
    if (!last) note(t + 2.5, 1.2, bass + 7, 58);
    chord.forEach((key, i) => {
      note(t + 0.5 + 0.02 * i, last ? 4 : 1, key, 52 + 5 * i);
      if (!last) note(t + 2 + 0.5 * i, 0.5, chord[(i + 1) % 4], 40 + 6 * i);
    });
  });
  MELODY.forEach(([t, d, key], i) => note(t, d * 0.95, key, 76 + ((i * 13) % 30)));
  return events.sort((a, b) => a[0] - b[0] || (a[1] === "noteOff" ? -1 : 0) - (b[1] === "noteOff" ? -1 : 0));
}
