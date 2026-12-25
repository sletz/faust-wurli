declare name "Wurli amplifier";
declare author "Grame, after OpenWurli by hal0zer0 and its JSFX port by chmaha";
declare license "GPL-3.0-or-later";
declare version "0.5.0";

// What the reeds go through together: the preamplifier and its vibrato, the volume, the power amplifier and the speaker.
wu = library("wurli.lib");

volume = hslider("[0]Volume", 0.8, 0, 1, 0.001);
depth = hslider("[1]Vibrato", 0.5, 0, 1, 0.001);
character = hslider("[2]Speaker character", 0, 0, 1, 0.001);

process = wu.amplifier(volume, depth, character);
