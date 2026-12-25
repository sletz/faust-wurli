# Agent instructions for faust-wurli

The Faust port of Wurly Bird, a JSFX of [DSP-Ports-JSFX](https://github.com/chmaha/DSP-Ports-JSFX) at the commit of
`reference/UPSTREAM_COMMIT`, itself a port of [OpenWurli](https://github.com/hal0zer0/openwurli) 0.9.0. `README.md` describes
the port, its validation and its known differences.

- `dsp/wurli.lib` is the DSP, a documented library; `dsp/wurlitables.lib` its tables, generated (`make tables`).
  `dsp/reed.dsp` and `dsp/amplifier.dsp` are the programs of the two hosts, `dsp/wurli.dsp` the same instrument for the
  polyphonic architectures of Faust.
- `plugin/PianoHost.h` and `web/piano-engine.js` are the same host in two languages (voices, stealing, pedal): change them
  together, then run `make parity`. They find the controls by their **labels**.
- `make help` lists the commands. `web/wasm/` is generated and committed (`make web`): GitHub Pages serves it from `main`.
  `docs/wurli.md` and `tests/wurli_tests.dsp` come from the library (`make lib-doc`), the diagrams from
  `scripts/gen_diagrams.py` (`make diagrams`): a field that changes its name changes there too. `generated/`, `build/` and
  `plugin/resources/` are never committed.

## Rules

1. **The JSFX is the reference**; the sources of OpenWurli explain its formulas. A change of `dsp/` runs `make check`,
   `make check-robust`, `make web`, `make web-test` and `make -j3 parity`. Bounds are not loosened to pass; a deliberate
   departure goes into the *Known differences* of the README.
2. **Double precision**, compiled with `--timeout 0`. The programs must also hold in single precision: the preamplifier is
   written with impedances for this reason.
3. **No counted `ondemand` inside another one**: faust-rs 0.10.0 loses a variable of the loop ("load of unknown variable
   fSlowOD0") when the inner one has an input computed in the outer one. What a strike computes is chained, not nested.
4. **What goes into an `ondemand` block is an input of it.** A smoothing evaluated inside runs at the rate of the block.
5. **`tests/*-baseline.json`** accept a deviation of faustcheck only with its reason, written by hand.
6. **The Faust libraries first.** A block that exists in them is called, not written again.
7. The version is that of `scripts/version.py`; `CHANGELOG.md` has a section for it. A tag `vX.Y.Z` makes GitHub build and
   publish the release (`.github/workflows/plugins.yml`).
