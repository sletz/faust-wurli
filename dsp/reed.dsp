declare name "Wurli reed";
declare author "Grame, after OpenWurli by hal0zer0 and its JSFX port by chmaha";
declare license "GPL-3.0-or-later";
declare version "0.5.0";

// One reed of the piano and its pickup, before the amplifier: the program that the page and the plugin run for each note.
ma = library("maths.lib");
wu = library("wurli.lib");

key = hslider("key", 60, 21, 108, 1);
velocity = hslider("gain", 0.8, 0, 1, 0.001);
gate = button("gate");
pedal = hslider("pedal[midi:ctrl 64]", 0, 0, 1, 0.01);
strike = nentry("strike", 0, 0, 1e9, 1);
corrected = checkbox("MLP corrections");
level = hbargraph("level", 0, 1.2);

process = wu.reed[corrected = corrected;].voice(key, velocity, gate, pedal, strike) : \(sound, strongest).(attach(sound, strongest : level));
