# Changelog

## Unreleased

- The window of the plugin has a link to GitHub, as the page.
- The page: a click made while the audio loads, on *Demo* just after *Start audio* for example, is no longer lost.

## 0.5.0

First version: the Faust port of Wurly Bird, the JSFX version of OpenWurli 0.9.0.

- `dsp/wurli.lib`: the reed with its hammer, its damper and its pickup; the vibrato, the preamplifier, the volume, the power
  amplifier and the speaker. The parameters of the 88 reeds are computed from their geometry, not read from a table.
- `dsp/wurli.dsp`, the whole instrument for Faust's polyphonic architectures, `dsp/reed.dsp` and `dsp/amplifier.dsp`, its two
  halves for the hosts of this project.
- `docs/wurli.md`, its documentation, with diagrams of the instrument, of the reed and its pickup, of the preamplifier and of
  the functions.
- A web page, and an iPlug2 plugin: standalone, VST3, CLAP and Audio Unit.
- Tests against the JSFX, run by ysfx without a change: the worst sample of a passage that needs more than 64 voices is
  116 dB under its peak at 48 kHz.
