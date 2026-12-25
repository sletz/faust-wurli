#!/usr/bin/env python3
"""Writes dsp/wurlitables.lib from wurlybird_tables.txt, the tables of the JSFX (Plugin Ports/Dependencies/WurlyBird).

  python3 scripts/gen_tables.py wurlybird_tables.txt > dsp/wurlitables.lib

The JSFX has 61 654 numbers. The parameters of its 88 reeds (25 432) are not here: dsp/wurli.lib computes them from the
geometry of the reeds, as OpenWurli does. What is left is what cannot be computed: the four laws of the pickup, solved
from its electric field, one period of the current of the vibrato oscillator, and the weights of the corrections.
"""
import sys

VIBRATO = 2048  # points of the period: within 2e-5 mA of the original's 17 266 (its two periods differ by 9e-4)

values = [float(x) for x in open(sys.argv[1], encoding='ascii').read().replace(',', ' ').split()]
position = 0


def take(n):
    global position
    position += n
    return values[position - n:position]


def text(x):
    s = f'{0.0 if abs(x) < 1e-12 else x:.12g}'            # the training left weights of 1e-40
    return s if any(c in s for c in '.e') else s + '.0'


def waveform(name, numbers):
    lines, line = [], ''
    for x in numbers:
        item = text(x) + ', '
        if len(line) + len(item) > 126:
            lines.append(line.rstrip())
            line = ''
        line += item
    lines.append(line.rstrip(', '))
    return f'{name} = waveform {{\n' + '\n'.join('  ' + l for l in lines) + '\n};'


laws = []
for _ in range(4):
    start, step, n = take(3)
    laws.append((start, step, int(n), take(int(n)), take(int(n))))
assert all(law[1] == 0.025 for law in laws)

w1, b1, w2, b2, w3, b3, mean, deviation = (take(n) for n in (32, 16, 256, 16, 176, 11, 11, 11))
take(128 + 88 * 289)                                     # velocities / 127, and the parameters of the reeds
take(4 + int(values[position + 2]))                      # the vibrato at 88.2 kHz
rate, period, count, first = take(4)                     # the vibrato at 96 kHz
current = take(int(count))
assert position == len(values)


def hermite(x):
    """The original's interpolation, on its periodic table."""
    i = int(x)
    f = x - i
    y0, y1, y2, y3 = (current[(i + k) if 0 <= i + k < len(current) else int((i + k) % period)] for k in (-1, 0, 1, 2))
    return y1 + 0.5 * f * (y2 - y0 + f * (2 * y0 - 5 * y1 + 4 * y2 - y3 + f * (3 * (y1 - y2) + y3 - y0)))


def numbers(name, xs):
    return f'{name} = ({", ".join(text(x) for x in xs)});'


print('''// The tables of wurli.lib, written by scripts/gen_tables.py: do not edit.
//
// `law`: what the capacitance of the pickup changes by, against the height of the reed in its plate, for the four
// sections of the harp one after the other, every 0.025 mm; `bend`: their second derivatives, for a cubic spline.
// `current`: one period of the current (mA) of the LED of the vibrato, from the time the instrument is switched on.
// The last ones are the weights of the network that corrects the second and the third partials from recordings.
declare name "Tables of the Wurlitzer library";
declare author "Grame, after OpenWurli by hal0zer0 and its JSFX port by chmaha";
declare license "GPL-3.0-or-later";
''')
print(numbers('lawStart', [law[0] for law in laws]))
print(f'lawSize = ({", ".join(str(law[2]) for law in laws)});')
print('lawStep = 0.025;')
print(waveform('law', [y for law in laws for y in law[3]]))
print(waveform('bend', [m for law in laws for m in law[4]]))
print(f'currentRate = {rate / period:.12g}; // Hz')
print(waveform('current', [hermite((first + n / VIBRATO * period) % period) for n in range(VIBRATO)]))
KEPT = (0, 1, 5, 6)  # the outputs that the instrument uses, of 11: cents and decay of the partials 2 and 3
print('hidden = 16;')
print(numbers('weights1', w1))
print(numbers('bias1', b1))
print(numbers('weights2', w2))
print(numbers('bias2', b2))
print(numbers('weights3', [w3[16 * i + j] * deviation[i] for i in KEPT for j in range(16)]))
print(numbers('bias3', [b3[i] * deviation[i] + mean[i] for i in KEPT]))
