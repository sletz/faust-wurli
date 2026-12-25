declare name "Wurli";
declare author "Grame, after OpenWurli by hal0zer0 and its JSFX port by chmaha";
declare license "GPL-3.0-or-later";
declare version "0.5.0";
declare options "[midi:on][nvoices:32]";

// The whole instrument for Faust's polyphonic architectures: `process` is a voice, `effect` is what all of them go through.
ma = library("maths.lib");
wu = library("wurli.lib");

key = hslider("key", 60, 21, 108, 1);
velocity = hslider("gain", 0.8, 0, 1, 0.001);
gate = button("gate");
pedal = hslider("[4]Pedal[midi:ctrl 64]", 0, 0, 1, 0.01);
corrected = checkbox("[3]MLP corrections");

process = wu.reed[corrected = corrected;].voice(key, velocity, gate, pedal, 0) : (_, !);
effect = wu.amplifier(volume, depth, character) <: _, _ with {
  volume = hslider("[0]Volume", 0.8, 0, 1, 0.001);
  depth = hslider("[1]Vibrato", 0.5, 0, 1, 0.001);
  character = hslider("[2]Speaker character", 0, 0, 1, 0.001);
};
