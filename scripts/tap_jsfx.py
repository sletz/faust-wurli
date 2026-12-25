#!/usr/bin/env python3
"""Writes a copy of WurlyBird.jsfx whose output is a point inside the instrument, for the tests.

  python3 scripts/tap_jsfx.py reeds WurlyBird.jsfx COPY.jsfx      the sum of the voices, before the amplifier

The tables must be beside the copy, in Dependencies/WurlyBird, as they are beside the original.
"""
import sys

POINTS = {'reeds': [('dst[i] = spk_process(x);', 'dst[i] = SUMB[i];'), ('OUT_ALIGN = 5.0118722915649414;', 'OUT_ALIGN = 1;')]}

point, source, copy = sys.argv[1:]
text = open(source, encoding='utf-8').read()
for old, new in POINTS[point]:
    assert text.count(old) == 1, old
    text = text.replace(old, new)
open(copy, 'w', encoding='utf-8').write(text)
