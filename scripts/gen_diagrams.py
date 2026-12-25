#!/usr/bin/env python3
"""The diagrams of the documentation of wurli.lib, docs/images/wurli-{model,reed,preamplifier,library}.svg, in the style of
those of faust-vibereverb. `make diagrams` writes them. The curves of the pickup are read in dsp/wurlitables.lib."""
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs/images'
LIGHT = dict(page='#ffffff', edge='#d0d7de', ink='#24292f', quiet='#57606a', key='#b0440a', box='#ffffff', line='#6e7781',
             b1='#fdf0e2', b2='#e6eff9', b3='#e9f4e6', b4='#f0ebf7', steel='#8c96a0', brass='#d9a94a', felt='#c9b8a2', glow='#f6d9c6')
DARK = dict(page='#0d1117', edge='#30363d', ink='#e6edf3', quiet='#9da7b1', key='#ff9b5e', box='#161b22', line='#6e7681',
            b1='#33241a', b2='#172536', b3='#192b1c', b4='#271f36', steel='#8c96a0', brass='#c9973a', felt='#8a7965', glow='#5a3420')


def style():
    def colors(c):
        return f'''
    .page {{ fill: {c['page']}; stroke: {c['edge']} }}
    text {{ fill: {c['ink']} }}
    .quiet, .rate, .l, .f {{ fill: {c['quiet']} }}
    .k {{ fill: {c['key']} }}
    .b1 {{ fill: {c['b1']} }} .b2 {{ fill: {c['b2']} }} .b3 {{ fill: {c['b3']} }} .b4 {{ fill: {c['b4']} }}
    .box {{ fill: {c['box']}; stroke: {c['line']} }}
    .key {{ stroke: {c['ink']} }}
    .s, .w, .o {{ stroke: {c['ink']} }}
    .c, .cell {{ stroke: {c['key']} }}
    .thin {{ stroke: {c['quiet']} }}
    .is {{ fill: {c['ink']} }} .ic {{ fill: {c['key']} }}
    .steel {{ fill: {c['steel']}; stroke: {c['ink']} }} .brass {{ fill: {c['brass']}; stroke: {c['ink']} }}
    .felt {{ fill: {c['felt']}; stroke: {c['ink']} }} .ghost {{ stroke: {c['key']} }} .glow {{ fill: {c['glow']} }}
    .on {{ fill: #24292f; font-weight: bold }}'''
    return f'''  <style>
    text {{ font-size: 13px }}
    .bt {{ font-size: 16px; font-weight: bold }}
    .t {{ font-size: 14.5px; font-weight: bold }}
    .rate {{ font-style: italic }}
    .l {{ font-size: 12px }}
    .k, .f {{ font-family: Menlo, Consolas, monospace; font-size: 11.5px }}
    .k {{ font-weight: bold }}
    .box {{ stroke-width: 1.2 }}
    .key {{ stroke-width: 2.2 }}
    .s {{ fill: none; stroke-width: 1.8 }}
    .w, .cell, .o {{ fill: none; stroke-width: 1.7; stroke-linejoin: round; stroke-linecap: round }}
    .o {{ stroke-width: 2.8 }}
    .c {{ fill: none; stroke-width: 1.6; stroke-dasharray: 5 4 }}
    .thin {{ fill: none; stroke-width: 1 }}
    .steel, .brass, .felt {{ stroke-width: 1.2 }}
    .ghost {{ fill: none; stroke-width: 1.4; stroke-dasharray: 5 4 }}{colors(LIGHT)}
    @media (prefers-color-scheme: dark) {{{colors(DARK)}
    }}
  </style>
  <defs>
    <marker id="s" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="is"/></marker>
    <marker id="c" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="ic"/></marker>
  </defs>'''


class Drawing:
    def __init__(self, height, title, desc):
        self.out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {height}" font-family="Helvetica, Arial, sans-serif" '
                    'role="img" aria-labelledby="title desc">', f'  <title id="title">{title}</title>', f'  <desc id="desc">{desc}</desc>', style(),
                    f'  <rect x="0.5" y="0.5" width="999" height="{height - 1}" rx="12" class="page"/>']
        self.head, self.bands = len(self.out), []   # the bands are drawn first, under the arrows

    def add(self, s):
        self.out.append('  ' + s)

    def text(self, x, y, s, cls='', anchor='middle'):
        self.add(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(s)}</text>')

    def band(self, y, h, n, title, rate=''):
        self.bands.append(f'  <rect x="10" y="{y}" width="980" height="{h}" rx="10" class="b{n}"/>')
        self.text(34, y + 24, title, 'bt', 'start')
        if rate:
            self.text(974, y + 24, rate, 'rate', 'end')

    def box(self, x, y, w, h, title, *lines, key=False):
        """A line is plain text, k:fields or f:names of the library."""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" class="box{" key" if key else ""}"/>')
        at = y + h / 2 - (len(lines) * 17) / 2 + 5
        self.text(x + w / 2, at, title, 't')
        for i, line in enumerate(lines):
            m = re.match(r'([kf]):(.*)', line)
            self.text(x + w / 2, at + 18 + 17 * i, m[2] if m else line, m[1] if m else 'd')

    def path(self, d, cls, marker=''):
        self.add(f'<path d="{d}" class="{cls}"{marker}/>')

    def arrow(self, *points, kind='s', head=True):
        self.path('M' + ' L'.join(f'{x} {y}' for x, y in points), kind, f' marker-end="url(#{kind})"' if head else '')

    def dot(self, x, y, cls='is'):
        self.add(f'<circle cx="{x}" cy="{y}" r="3.2" class="{cls}"/>')

    def legend(self, y, *items):
        x = 34
        for kind, name, meaning in items:
            if kind in 'sc':
                self.arrow((x, y - 4), (x + 36, y - 4), kind=kind)
                x += 44
            else:
                self.text(x, y, name, kind, 'start')
                x += round(len(name) * 7 + 9)
            self.text(x, y, meaning, 'd', 'start')
            x += round(len(meaning) * 6.4 + 26)

    def save(self, name):
        (DOCS / name).write_text('\n'.join(self.out[:self.head] + self.bands + self.out[self.head:]) + '\n</svg>\n', encoding='utf-8')


def model():
    d = Drawing(884, 'The structure of the instrument of wurli.lib',
                'What a strike sets is computed once: the partials of the reed, their losses, the hammer and the level. For each note, seven partials '
                'and the noise of the hammer move the reed in front of the pickup. The sum of the notes goes through the preamplifier, with the vibrato in its '
                'feedback, the volume, the power amplifier and the speaker.')
    d.band(10, 292, 1, 'Design', 'in ondemand, once for each strike')
    d.box(34, 46, 214, 104, 'Key', 'the bar and its solder', 'k:frequency, detune', 'k:reedLength, tipMass')
    d.box(292, 46, 214, 104, 'Partials', 'seven, those of a clamped bar', 'k:plateWidth, modeLevel', 'k:modeScatter', key=True)
    d.box(550, 46, 196, 104, 'Losses', 'of each partial', 'k:decayRate, airDrag')
    d.box(790, 46, 184, 104, 'Corrections', 'a small neural network,', 'learnt from recordings', 'k:corrected')
    d.box(34, 184, 214, 104, 'Velocity', 'read at the strike', 'k:loudness')
    d.box(292, 184, 214, 104, 'Hammer', 'softens the high partials', 'k:contactTime, knock', 'k:riseTime, riseShape')
    d.box(550, 184, 424, 104, 'Level', 'the harmonics that the pickup will give, against those of the key 60,', 'keep the keyboard even', 'k:level, trim')
    d.arrow((248, 98), (292, 98), kind='c')
    d.arrow((506, 98), (550, 98), kind='c')
    d.arrow((790, 98), (746, 98), kind='c')
    d.arrow((248, 236), (292, 236), kind='c')
    d.arrow((399, 184), (399, 150), kind='c')
    d.arrow((141, 150), (141, 167), (762, 167), (762, 184), kind='c')
    d.arrow((141, 184), (141, 167), head=False, kind='c')
    d.dot(141, 167, 'ic')

    d.band(334, 236, 2, 'The reed', 'reed.voice · at each sample, for each note')
    d.box(34, 370, 214, 84, 'Seven partials', 'a rotation and an envelope each', 'that a strike starts again', key=True)
    d.box(34, 488, 214, 66, 'Noise of the hammer', 'a band of noise, for 15 ms')
    d.box(322, 370, 214, 84, 'Pickup', 'the curve of its capacitance', 'k:swing, rest, side, section', key=True)
    d.box(580, 370, 214, 84, 'Charge', 'its resistor lets the bass go', 'k:capacitance, corner', 'k:polarization')
    d.box(322, 488, 472, 66, 'Damper', 'the gate and the pedal say how hard it presses on the reed', 'k:damped, damperRate, damperTime, pedalContact')
    d.arrow((141, 302), (141, 370), kind='c')
    d.arrow((687, 302), (687, 370), kind='c')
    d.text(151, 325, 'what a strike sets', 'l', 'start')
    d.arrow((248, 412), (322, 412))
    d.arrow((248, 521), (285, 521), (285, 412), head=False)
    d.dot(285, 412)
    d.arrow((536, 412), (580, 412))
    d.arrow((429, 488), (429, 471), (210, 471), (210, 454), kind='c')
    d.arrow((794, 412), (884, 412), (884, 586), (200, 586), (200, 638))
    d.text(896, 408, 'one note', 'l', 'start')
    d.text(512, 581, 'the sum of the notes', 'l')

    d.band(602, 236, 3, 'The amplifier', 'amplifier · for all the notes, at twice the rate under 88.2 kHz')
    d.box(34, 638, 214, 84, 'Preamplifier', 'two transistors, solved by Newton', 'f:preamplifier.stage', key=True)
    d.box(292, 638, 170, 84, 'Volume', 'an audio taper', 'f:volumeControl')
    d.box(506, 638, 214, 84, 'Power amplifier', 'push-pull, saturates at its rails', 'f:powerAmplifier.stage', key=True)
    d.box(790, 638, 184, 84, 'Speaker', 'at the rate of the sound', 'f:speaker')
    d.box(34, 756, 428, 66, 'Vibrato', 'oscillator, lamp, photocell: a resistance in the feedback', 'f:vibrato')
    d.arrow((248, 680), (292, 680))
    d.arrow((462, 680), (506, 680))
    d.arrow((720, 680), (790, 680))
    d.arrow((141, 756), (141, 722), kind='c')
    d.arrow((882, 722), (882, 764))
    d.text(882, 782, 'output', 't')
    d.legend(864, ('k', 'tipMass', 'field of reed'), ('f', 'vibrato', 'function of the library'), ('s', '', 'sound'), ('c', '', 'what sets the sound'))
    d.save('wurli-model.svg')


def table(name):
    """A list of dsp/wurlitables.lib."""
    text = (ROOT / 'dsp/wurlitables.lib').read_text(encoding='utf-8')
    m = re.search(rf'^{name}\s*=\s*(.*?);', text, re.M | re.S)
    return [float(x) for x in re.findall(r'-?\d+\.?\d*(?:e[-+]?\d+)?', re.sub(r'waveform|//.*', '', m[1]))]


def reed():
    d = Drawing(560, 'The reed, its hammer, its damper and its pickup',
                'From the side: a steel reed is clamped at the left and carries solder at its tip, which swings between the teeth of a charged comb. A hammer strikes it from '
                'below, a damper falls on it from above. From the front: the reed at rest just above two teeth, and its swing through them. At the bottom: the '
                'capacitance that the pickup gives for each place of the reed, for the four ranges of reeds.')
    # From the side; the swing and the thicknesses are drawn larger than they are
    d.text(34, 34, 'From the side', 'bt', 'start')
    d.path('M160 145 C 300 145, 430 132, 556 100', 'ghost')
    d.path('M160 155 C 300 155, 430 168, 556 200', 'ghost')
    d.add('<rect x="64" y="108" width="96" height="37" rx="3" class="brass"/><rect x="64" y="155" width="96" height="37" rx="3" class="brass"/>')
    d.add('<rect x="98" y="94" width="28" height="14" rx="3" class="steel"/><path d="M104 101 h16" class="thin"/>')
    d.add('<rect x="82" y="145" width="478" height="10" rx="1.5" class="steel"/>')
    d.add('<path d="M524 145 C 526 126, 557 126, 560 145 z" class="steel"/>')
    d.add('<rect x="508" y="157" width="52" height="10" rx="1.5" class="brass"/>')
    d.add('<path d="M322 214 C 322 190, 358 190, 358 214 L 354 232 L 326 232 z" class="felt"/><rect x="334" y="232" width="12" height="34" class="brass"/>')
    d.arrow((340, 186), (340, 162))
    d.add('<rect x="216" y="84" width="54" height="18" rx="3" class="felt"/><path d="M243 84 V58 H184" class="w"/>')
    d.arrow((243, 108), (243, 138))
    d.text(112, 212, 'clamp', 'l')
    d.text(290, 62, 'damper', 't', 'start')
    d.text(290, 79, 'damped, damperRate, damperTime', 'k', 'start')
    d.text(310, 236, 'hammer', 't', 'end')
    d.text(310, 253, 'loudness, knock', 'k', 'end')
    d.text(310, 269, 'contactTime', 'k', 'end')
    d.text(405, 101, 'solder', 't')
    d.text(405, 117, 'tipMass', 'k')
    d.path('M434 99 L525 131', 'thin')
    d.text(572, 158, 'pickup', 't', 'start')
    d.text(572, 175, 'polarization', 'k', 'start')
    d.path('M508 218 H560', 'thin', ' marker-start="url(#s)" marker-end="url(#s)"')
    d.path('M508 170 V224 M560 170 V290', 'thin')
    d.text(554, 238, 'plateWidth', 'k', 'end')
    d.path('M160 284 H560', 'thin', ' marker-start="url(#s)" marker-end="url(#s)"')
    d.path('M160 196 V290', 'thin')
    d.text(360, 301, 'reedLength', 'k')
    # From the front: 44 to 1 mm in height, a reed of the middle of the keyboard
    d.text(706, 34, 'From the front', 'bt', 'start')
    d.add('<path d="M790 68 h90 v29 h-90 z M790 166 h90 v29 h-90 z" class="ghost"/>')
    d.add('<rect x="706" y="150" width="76" height="26" class="brass"/><rect x="888" y="150" width="76" height="26" class="brass"/>')
    d.add('<rect x="790" y="117" width="90" height="29" rx="1.5" class="steel"/>')
    d.text(744, 168, '147 V', 'on')
    d.text(926, 168, '147 V', 'on')
    d.path('M698 131.5 V180.5', 'thin', ' marker-start="url(#s)" marker-end="url(#s)"')
    d.path('M692 131.5 H786 M692 180.5 H786', 'thin')
    d.text(690, 146, 'swing', 'k', 'end')
    d.path('M884 146 H974 M968 128 V144', 'thin', ' marker-end="url(#s)"')
    d.text(974, 122, 'rest', 'k', 'end')
    d.text(835, 222, 'At rest, the reed is just out of the comb.', 'd')
    d.text(835, 239, 'A strike sends it between the teeth, and through.', 'd')
    d.text(835, 262, 'The comb is below the treble reeds,', 'd')
    d.text(835, 279, 'and above the bass ones.', 'd')
    d.text(835, 298, 'side', 'k')
    # The law of the pickup
    law, start, size, step = table('law'), table('lawStart'), [int(x) for x in table('lawSize')], table('lawStep')[0]
    x0, x1, y0, y1, low, high = 90, 700, 526, 352, -2.5, 2.5
    X = lambda u: x0 + (u - low) / (high - low) * (x1 - x0)
    curves, base = [], 0
    for s in range(4):
        curves.append([(start[s] + i * step, law[base + i]) for i in range(size[s]) if low <= start[s] + i * step <= high])
        base += size[s]
    least, most = min(v for c in curves for _, v in c), max(v for c in curves for _, v in c)
    Y = lambda v: y0 - 8 - (v - least) / (most - least) * (y0 - y1 - 16)
    d.bands.append(f'  <rect x="10" y="326" width="980" height="224" rx="10" class="b2"/>')
    d.add(f'<rect x="{x0}" y="{y1}" width="{x1 - x0}" height="{y0 - y1}" class="box"/>')
    d.add(f'<rect x="{X(0):.1f}" y="{y1 + 1}" width="{X(0.6) - X(0):.1f}" height="{y0 - y1 - 2}" class="glow" opacity="0.6"/>')
    d.text(round(X(0.3), 1), y1 + 17, 'comb', 'l')
    d.path(f'M{X(0):.1f} {y1} V{y0} ' + ' '.join(f'M{X(u):.1f} {y0} v-5' for u in (-2, -1, 1, 2)), 'thin')
    for s, c in enumerate(curves):
        d.path('M' + ' L'.join(f'{X(u):.1f} {Y(v):.1f}' for u, v in c[::3]), 'cell' if s == 2 else 's', f' opacity="{(0.35, 0.55, 1, 0.8)[s]}"')
    for u in (-2, -1, 0, 1, 2):
        d.text(round(X(u), 1), y0 + 15, f'{u} mm' if u else '0', 'l')
    d.add(f'<text transform="translate(74 {(y0 + y1) / 2}) rotate(-90)" class="l" text-anchor="middle">capacitance</text>')
    # The middle C, soft and hard
    at = lambda u: min(curves[2], key=lambda p: abs(p[0] - u))[1]
    for swing, cls in ((1.11, 'ghost'),):
        a, b = -0.085 - swing, -0.085 + swing
        d.path(f'M{X(a):.1f} {Y(at(a)):.1f} V{y0} M{X(b):.1f} {Y(at(b)):.1f} V{y0}', cls)
        d.add(f'<circle cx="{X(-0.085):.1f}" cy="{Y(at(-0.085)):.1f}" r="4" class="ic"/>')
    d.text(724, 366, 'The law of the pickup', 't', 'start')
    for i, line in enumerate(('What the capacitance becomes as', 'the tip goes through the comb,', 'for the four ranges of reeds.')):
        d.text(724, 386 + 17 * i, line, 'd', 'start')
    d.text(724, 437, 'section', 'k', 'start')
    d.path('M724 458 h28', 'cell')
    d.text(760, 462, 'keys 53 to 74. The dot: the reed', 'd', 'start')
    d.text(724, 479, 'at rest; the dashes: the swing of', 'd', 'start')
    d.text(724, 496, 'the middle C at the hardest strike.', 'd', 'start')
    d.text(724, 519, 'A straight line would not bark.', 'rate', 'start')
    d.save('wurli-reed.svg')


class Circuit(Drawing):
    def wire(self, *points, cls='w'):
        self.path('M' + ' L'.join(f'{x} {y}' for x, y in points), cls)

    def label(self, x, y, name, value, anchor='start'):
        self.text(x, y, name, 'k', anchor)
        self.text(x, y + 14, value, 'l', anchor)

    def across(self, x0, x1, y, name, value, cls='w', above=True):
        """A resistor on a horizontal wire."""
        m = (x0 + x1) / 2
        self.wire((x0, y), (m - 24, y), cls=cls)
        self.wire((m + 24, y), (x1, y), cls=cls)
        self.path(f'M{m - 24} {y} l4 -8 l8 16 l8 -16 l8 16 l8 -16 l8 16 l4 -8', cls)
        self.label(m, y - 30 if above else y + 24, name, value, 'middle')

    def down(self, x, y0, y1, name, value, cls='w', side=1):
        """A resistor on a vertical wire."""
        m = (y0 + y1) / 2
        self.wire((x, y0), (x, m - 24), cls=cls)
        self.wire((x, m + 24), (x, y1), cls=cls)
        self.path(f'M{x} {m - 24} l8 4 l-16 8 l16 8 l-16 8 l16 8 l-16 8 l8 4', cls)
        self.label(x + 14 * side, m - 2, name, value, 'start' if side > 0 else 'end')

    def cap_across(self, x0, x1, y, name, value, above=True):
        m = (x0 + x1) / 2
        self.wire((x0, y), (m - 4, y))
        self.wire((m + 4, y), (x1, y))
        self.path(f'M{m - 4} {y - 12} v24 M{m + 4} {y - 12} v24', 'o')
        self.label(m, y - 32 if above else y + 27, name, value, 'middle')

    def cap_down(self, x, y0, y1, name, value, side=1):
        m = (y0 + y1) / 2
        self.wire((x, y0), (x, m - 4))
        self.wire((x, m + 4), (x, y1))
        self.path(f'M{x - 12} {m - 4} h24 M{x - 12} {m + 4} h24', 'o')
        self.label(x + 18 * side, m - 2, name, value, 'start' if side > 0 else 'end')

    def ground(self, x, y):
        self.path(f'M{x - 11} {y} h22 M{x - 7} {y + 5} h14 M{x - 3} {y + 10} h6', 'w')

    def npn(self, x, y, name):
        """Its base is at (x - 30, y), its collector at (x + 15, y - 30), its emitter at (x + 15, y + 30)."""
        self.add(f'<circle cx="{x + 3}" cy="{y}" r="23" class="box"/>')
        self.path(f'M{x - 8} {y - 14} v28', 'o')
        self.wire((x - 30, y), (x - 8, y))
        self.wire((x - 8, y - 6), (x + 15, y - 20), (x + 15, y - 30))
        self.path(f'M{x - 8} {y + 6} L{x + 13} {y + 19}', 'w', ' marker-end="url(#s)"')
        self.wire((x + 15, y + 20), (x + 15, y + 30))
        self.text(x + 32, y + 5, name, 't', 'start')


def preamplifier():
    d = Circuit(600, 'The preamplifier of wurli.lib',
                'The input goes through R1 and C1 to the base of a first transistor, whose collector drives the base of a second one. The output is taken at the '
                'collector of the second, through C6 and R9. R10 brings it back, through CE1, to the emitter of the first: the photocell of the vibrato takes a '
                'part of this feedback to the ground.')
    d.bands.append('  <rect x="362" y="366" width="128" height="104" rx="10" class="b1"/>')
    d.wire((345, 50), (590, 50))
    d.text(604, 46, 'supply', 'k', 'start')
    d.text(604, 60, '14.5 V', 'l', 'start')
    # Input
    d.add('<circle cx="30" cy="300" r="4.5" class="box key"/>')
    d.text(14, 326, 'reeds', 't', 'start')
    d.across(35, 125, 300, 'R1', '22 kΩ')
    d.down(125, 300, 404, 'R2', '1 MΩ', side=-1)
    d.ground(125, 404)
    d.cap_across(125, 205, 300, 'C1', '22 nF')
    d.cap_down(205, 300, 404, 'C2', '220 pF', side=-1)
    d.ground(205, 404)
    d.wire((205, 300), (300, 300))
    # First transistor
    d.npn(330, 300, 'Q1')
    d.down(345, 50, 210, 'RC1', '150 kΩ', side=-1)
    d.wire((345, 210), (345, 270))
    d.wire((345, 330), (345, 350))
    d.down(345, 350, 444, 'RE1', '33 kΩ', side=-1)
    d.ground(345, 444)
    d.wire((255, 300), (255, 210))
    d.cap_across(255, 345, 210, 'C3', '100 pF')
    # Second transistor
    d.wire((345, 210), (530, 210))
    d.npn(560, 210, 'Q2')
    d.down(575, 50, 150, 'RC2', '1.8 kΩ')
    d.wire((575, 150), (575, 180))
    d.wire((470, 210), (470, 150))
    d.cap_across(470, 575, 150, 'C4', '100 pF')
    d.wire((575, 240), (575, 275))
    d.down(575, 275, 352, 'RE2A', '270 Ω')
    d.down(575, 352, 444, 'RE2B', '820 Ω')
    d.ground(575, 444)
    d.wire((575, 275), (668, 275))
    d.cap_down(668, 275, 444, 'CE2', '22 µF')
    d.ground(668, 444)
    # Output
    d.cap_across(575, 740, 150, 'C6', '4.7 µF')
    d.across(740, 860, 150, 'R9', '6.8 kΩ')
    d.down(860, 150, 254, 'RL', '100 kΩ')
    d.ground(860, 254)
    d.wire((860, 150), (945, 150))
    d.add('<circle cx="950" cy="150" r="4.5" class="box key"/>')
    d.text(950, 130, 'volume', 't')
    # Bias of the first base, from the second emitter
    d.wire((575, 352), (544, 352), (544, 494), (506, 494))
    d.path('M506 494 a6 6 0 0 0 -12 0', 'w')            # over the feedback
    d.across(255, 379, 494, 'R3', '470 kΩ')
    d.wire((379, 494), (494, 494))
    d.wire((255, 494), (255, 300))
    # Feedback, and the cell of the vibrato
    d.cap_across(345, 436, 352, 'CE1', '4.7 µF')
    d.wire((436, 352), (500, 352), (500, 544))
    d.across(500, 740, 544, 'R10', '56 kΩ')
    d.wire((740, 544), (740, 150))
    d.down(436, 352, 444, '', '', cls='cell')
    d.ground(436, 444)
    d.path('M472 382 L453 392 M476 396 L457 406', 'cell', ' marker-end="url(#c)"')
    d.text(420, 416, 'cell', 'k', 'end')
    d.text(420, 431, 'vibrato', 'f', 'end')
    d.text(752, 440, 'feedback', 'rate', 'start')
    for x, y in ((125, 300), (205, 300), (255, 300), (345, 210), (470, 210), (575, 150), (575, 275), (575, 352), (345, 352), (740, 150), (860, 150), (575, 50), (500, 352), (436, 352)):
        if (x, y) != (500, 352):
            d.dot(x, y)
    for i, line in enumerate(('The brighter the lamp, the lower', 'the resistance of the cell, the', 'less feedback reaches Q1, and', 'the louder the sound.')):
        d.text(766, 330 + 17 * i, line, 'd', 'start')
    d.text(34, 582, 'C1', 'k', 'start')
    d.text(58, 582, 'field of preamplifier: each part can be replaced', 'd', 'start')
    d.save('wurli-preamplifier.svg')


def library():
    d = Drawing(584, 'The functions and the files of wurli.lib',
                'The page and the plugin run reed.dsp for each note and amplifier.dsp for their sum. wurli.dsp is the same instrument for the polyphonic architectures of Faust. '
                'They call reed.voice and amplifier, which calls the four circuits and the speaker. The curves of the pickup, the current of the oscillator and the weights of the '
                'corrections are in wurlitables.lib.')
    d.band(10, 182, 1, 'Programs')
    d.box(34, 46, 582, 54, 'Web page and plugin', 'f:web/piano-engine.js, plugin/PianoHost.h', key=True)
    d.box(704, 46, 270, 54, 'Polyphonic architectures', 'of Faust, 32 voices')
    d.box(34, 126, 270, 52, 'reed.dsp', '64 notes, and those that they cut')
    d.box(346, 126, 270, 52, 'amplifier.dsp', 'once, for their sum')
    d.box(704, 126, 270, 52, 'wurli.dsp', 'process: a note; effect: the amplifier')
    d.arrow((169, 100), (169, 126))
    d.arrow((481, 100), (481, 126))
    d.arrow((839, 100), (839, 126))
    d.band(222, 96, 2, 'Entry points')
    d.box(34, 254, 270, 52, 'reed.voice', 'an environment: one field per property', key=True)
    d.box(346, 254, 628, 52, 'amplifier', 'three knobs; twice the rate, between two half-band filters', key=True)
    d.arrow((169, 178), (169, 254))
    d.arrow((481, 178), (481, 254))
    d.arrow((800, 178), (800, 254))
    d.arrow((880, 178), (880, 207), (230, 207), (230, 254))
    d.band(346, 96, 3, 'Circuits')
    for x, w, name in ((34, 150, 'vibrato'), (228, 200, 'preamplifier.stage'), (472, 150, 'volumeControl'), (666, 170, 'powerAmplifier.stage'), (880, 94, 'speaker')):
        d.box(x, 378, w, 52, name, {'vibrato': 'lamp and photocell', 'preamplifier.stage': 'environment: its parts', 'volumeControl': 'audio taper',
                                    'powerAmplifier.stage': 'environment', 'speaker': 'and its heat'}[name], key='stage' in name)
    d.arrow((660, 306), (660, 330), (109, 330), (109, 378))
    d.arrow((660, 330), (927, 330), (927, 378))
    for x in (328, 547, 751):
        d.arrow((x, 330), (x, 378))
        d.dot(x, 330)
    d.dot(660, 330)
    d.arrow((184, 404), (228, 404), kind='c')
    d.band(470, 78, 4, 'Data')
    d.box(120, 486, 260, 48, 'Curves of the pickup, corrections', 'f:wurlitables.lib')
    d.box(420, 486, 260, 48, 'Current of the oscillator', 'f:wurlitables.lib')
    d.box(720, 486, 254, 48, 'Everything else is computed')
    d.legend(572, ('s', '', 'calls'), ('c', '', 'sets its resistance'))
    d.save('wurli-library.svg')


DOCS.mkdir(parents=True, exist_ok=True)
model()
reed()
preamplifier()
library()
