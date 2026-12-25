# Faust Wurli

A Wurlitzer 200A electric piano computed from a physical model, as a Faust library, a plugin and a web page. A steel reed
that a hammer strikes, the electric field of its pickup, and the amplifier of the instrument, transistor by transistor. No
recording is played.

This is the Faust port of [Wurly Bird](https://github.com/chmaha/DSP-Ports-JSFX), the JSFX version by chmaha of
[OpenWurli](https://github.com/hal0zer0/openwurli) 0.9.0 by hal0zer0 (Rust, GPL-3.0-or-later). All the signal processing is
Faust, the parameters of the reeds and the solvers of the circuits included.

**[Try it in the browser](https://sletz.github.io/faust-wurli/)** ·
**[Documentation of the library, with its diagrams](docs/wurli.md)**

![The web page: five reeds ring while the demo plays](docs/images/web.jpg)

*The web page: each tongue is the reed of a key, and moves as much as its strongest partial.*

![The plugin: the reeds, the knobs and the keyboard](docs/images/plugin.jpg)

*The plugin (iPlug2).*

## What is in it

| | |
| --- | --- |
| [`dsp/wurli.lib`](dsp/wurli.lib) | the library, prefix `wu`: the reed, the vibrato, the preamplifier, the power amplifier, the speaker |
| `dsp/wurlitables.lib` | what cannot be computed: the curves of the pickup, the current of the vibrato oscillator, the weights of the corrections |
| [`dsp/wurli.dsp`](dsp/wurli.dsp) | the whole instrument, for the polyphonic architectures of Faust |
| `dsp/reed.dsp`, `dsp/amplifier.dsp` | its two halves, one note and the amplifier, that the page and the plugin run |
| [`plugin/`](plugin) | the iPlug2 plugin: standalone, VST3, CLAP, Audio Unit |
| [`web/`](web) | the page and its AudioWorklet |

**The reed** is a clamped bar with a drop of solder at its tip. When a key is struck, its length and its mass give seven
partials, their levels and their losses. The hammer softens the high ones and adds its noise.

**The pickup** is a charged comb: each reed swings between two of its teeth. The capacitance between them follows a curve solved
from the electric field. A loud note goes further along this curve, and this is the bark of the instrument.

**The amplifier** has a preamplifier with two transistors. A lamp that beats in front of a photocell, in the feedback of the
preamplifier, makes the vibrato: the level moves, and a little of the tone. Then come the volume, a push-pull power amplifier
and the speaker.

![The stages of the instrument, with the fields of the reed](docs/images/wurli-model.svg)

The [documentation of the library](docs/wurli.md) also shows the reed with the curves of its pickup, the circuit of the
preamplifier, and the functions.

## Controls

| | |
| --- | --- |
| Volume | the knob of the piano. The power amplifier saturates at the top |
| Vibrato | the other knob: its depth, at 5.6 Hz |
| Speaker | from 0, no speaker, to 1, the one of the instrument |
| Corrections | corrects the tuning and the decay of the second and third partials, by a small neural network that OpenWurli trained on recordings |
| 88 keys | plays beyond the 64 keys of the real one, A1 to C7 |

The velocity is the strength of the hammer. The sustain pedal (CC 64) can stay half way down.

## The library

```faust
wu = library("wurli.lib");

// three notes and their amplifier
note(key) = wu.reed.voice(key, 0.7, button("chord"), 0, 0) : _, !;
process = note(48), note(55), note(64) :> wu.amplifier(0.8, 0.5, 0.3);
```

`reed`, `preamplifier` and `powerAmplifier` are environments: a part of the instrument is changed by replacing its field.

```faust
mine = wu.reed[tipMass(key) = 0.05; decayRate(key) = 12;];      // other reeds
process = *(0.05) : wu.preamplifier[C1 = 4.7e-9;].stage(48000, 50000);  // another capacitor in the preamplifier
```

The library needs [faust-rs](https://github.com/grame-cncm/faust-rs) 0.10: what a strike sets is computed once, in `ondemand`, and
the solvers of the circuits are loops that stop when the solution is found. Compile with `-double --timeout 0`; the whole
instrument takes about a second. Every function is documented in [docs/wurli.md](docs/wurli.md); `make check-lib`
compiles and runs what the documentation shows.

## The plugin

To build it, with `faust-rs`, the headers of `faust`, CMake and a C++20 compiler:

```sh
make iplug2     # iPlug2 and the VST3 and CLAP SDKs, at pinned versions, in build/iPlug2
make plugin     # build/plugin/out/FaustWurli.{app,vst3,clap,component}; installs nothing
```

[The workflow](.github/workflows/plugins.yml) builds the same on GitHub, for macOS (Apple silicon and Intel) and Windows, and
runs Steinberg's validator and `auval` on the macOS plugins. The archives are kept with each run; a tag `vX.Y.Z` publishes them as
a [release](https://github.com/sletz/faust-wurli/releases).

The binaries are **not notarized** by Apple: on macOS, run this on the unpacked folder first.

```sh
xattr -dr com.apple.quarantine "Faust Wurli"
```

Then copy the plugins you use into the folders of `~/Library/Audio/Plug-Ins` (`Components`, `VST3`, `CLAP`), or open the
application.

## The web page

`make web-serve` serves it on <http://127.0.0.1:8097/web/>; the compiled programs are in the repository. It plays from the mouse,
the computer keyboard, a touch screen or a MIDI keyboard. The lower a key is pressed, the harder it strikes.

## Checked

### Against the original

`make parity` runs the JSFX itself, without a change, in [ysfx](https://github.com/JoepVanlier/ysfx), gives both the same notes, and
subtracts the results. Each figure is the worst sample of the difference, against the peak of the sound.

| | Compared | Worst difference |
| --- | --- | ---: |
| One reed and its pickup | 14 notes, keys 21 to 108, velocities 1 to 127, 44.1 to 192 kHz, until they die away | -147 dB |
| The whole instrument at 48 and 96 kHz | 6 settings of the knobs, one note or three | -127 dB |
| The whole instrument at 44.1 and 88.2 kHz | 2 settings, see [below](#known-differences-with-the-original) | -66 dB |
| The web page (WebAssembly) and the plugin (C++) | 6 seconds of music at 48 kHz: half pedal, notes struck again, more notes than the 64 voices | -116 dB |

For the reed alone, the JSFX is a copy in which two lines are changed, so that its output is the sum of the voices.

`make check-robust` runs [faustcheck](https://github.com/grame-cncm/faustcheck) on the reed and on the amplifier: controls at their
bounds and jumping between them, second `init`, two minutes at 192 kHz, other sample rates, single against double precision, pitch,
clicks. Two deviations are accepted, with their reason in `tests/*-baseline.json`: the amplifier with a sound of full scale at its
input, 40 dB above what the reeds give.

### Cost

On one core of an Apple M5 at 48 kHz, compiled by Cranelift in `faustprobe`:

| | |
| --- | ---: |
| One note | 0.3 % |
| The amplifier | 3.2 % |

The music of `make parity`, with up to 64 notes, takes 6 to 8 % in the plugin and 18 % for the WebAssembly in Node.

## Known differences with the original

- **The vibrato at 44.1 and 88.2 kHz.** The original has two tables of its oscillator, one for each family of sampling rates,
  that differ by 0.0009 mA. The port has one, that of 48 and 96 kHz. This is the whole of the -66 dB above.
- **The parameters of the 88 reeds are computed**, from the geometry of the reeds as OpenWurli does. The JSFX reads
  25 000 numbers from a file.
- **The knobs have no threshold.** The original keeps the resistance of the photocell when it moves by less than 0.01 ohm,
  and the character of the speaker when it moves by less than 0.002.
- **The partials** are not set back to the amplitude 1 every 1024 samples: in double precision, there is nothing to correct.
- **The circuits** are written with impedances instead of conductances. The solution is the same, and it also holds in single precision.
- **The end of a note** is decided by the host, page or plugin, from the level that the reed gives.
- The interface is new.

## Not affiliated

"Wurlitzer" is the name of the instrument that is modelled. This project has no link with the owners of this trademark.

## License

GPL-3.0-or-later, as the originals: see [LICENSE](LICENSE), and [NOTICE](NOTICE) for who wrote what. The model of the
instrument is the work of hal0zer0 (OpenWurli, and Melange for its circuits); the JSFX version, that the port follows, is the work
of chmaha.
