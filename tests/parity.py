#!/usr/bin/env python3
"""The Faust programs against the JSFX, sample by sample: a reed and its pickup, then the whole instrument.

  python3 tests/parity.py RENDER_JSFX REEDS.jsfx WURLYBIRD.jsfx     (`make parity` prepares and passes the three)

REEDS.jsfx is the copy of scripts/tap_jsfx.py, that gives the voices before the amplifier. Each line gives the
worst sample of the difference against the peak of the sound, and the worst accepted.
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FAUSTPROBE = os.environ.get('FAUSTPROBE', 'faustprobe')
RENDER, REEDS, WHOLE = sys.argv[1:]

# key, velocity, rate, corrections, seconds before the key goes up, pedal (0 to 127)
VOICES = [(21, 90, 48000, 0, .5, 0), (33, 127, 48000, 0, .5, 0), (45, 100, 48000, 0, .5, 0), (52, 64, 48000, 0, .3, 0),
          (53, 64, 48000, 0, .3, 0), (60, 1, 48000, 0, .5, 0), (60, 100, 44100, 0, .5, 0), (60, 100, 96000, 0, .5, 0),
          (69, 110, 192000, 0, .5, 0), (60, 100, 48000, 1, .5, 0), (76, 120, 48000, 1, .5, 0), (57, 100, 48000, 0, .3, 50),
          (96, 127, 48000, 0, .3, 0), (108, 80, 48000, 0, .3, 0)]
# volume, vibrato, speaker, rate, velocity, keys
CHAINS = [(.8, 0, 0, 48000, 100, (60,)), (.8, .5, 0, 48000, 100, (60,)), (1, 1, 0, 48000, 127, (36, 60, 67)),
          (.8, .5, 1, 48000, 120, (40, 64, 71)), (.3, .7, .4, 44100, 90, (50, 60, 67)), (.8, .5, 0, 96000, 100, (60,)),
          (1, .8, .6, 88200, 127, (33, 45, 57)), (.05, 0, 0, 48000, 30, (80, 84, 96))]
PROGRAM = '''wu = library("wurli.lib");
voice(i) = wu.reed.voice(nentry("key%i", 60, 21, 108, 1), nentry("gain%i", 0, 0, 1, 0.001), button("gate%i"), 0, i + 1) : _, !;
process = sum(i, 3, voice(i)) : wu.amplifier(nentry("volume", 0.8, 0, 1, 0.001), nentry("depth", 0.5, 0, 1, 0.001), nentry("character", 0, 0, 1, 0.001));
'''


def db(x):
    return 20 * np.log10(x + 1e-30)


def run(command):
    r = subprocess.run([str(c) for c in command], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'{command[0]}: {(r.stdout + r.stderr)[-1500:]}')


def both(tmp, name, rate, frames, jsfx, theirs, program, ours):
    a, b = os.path.join(tmp, name + '.f64'), os.path.join(tmp, name + '.npy')
    run([RENDER, jsfx, a, rate, frames, *theirs])
    run([FAUSTPROBE, '--double', '-I', os.path.join(ROOT, 'dsp'), '--sr', rate, '-n', frames, '--in', 'zero', '--quiet', '--out', b, *ours, program])
    return np.fromfile(a), np.load(b)[:, 0]


def voice(tmp, case):
    key, velocity, rate, corrected, held, pedal = case
    off = int(held * rate) // 64 * 64
    x, y = both(tmp, 'voice_' + '_'.join(map(str, case)), rate, rate, REEDS,
                [f'slider=4:{corrected}', 'slider=5:1', *([f'0:176:64:{pedal}'] if pedal else []), f'0:144:{key}:{velocity}', f'{off}:128:{key}:0'],
                os.path.join(ROOT, 'dsp/reed.dsp'),
                ['--set', f'pedal={pedal / 127!r}', '--set', f'key={key}', '--set', f'gain={velocity / 127!r}', '--set', 'gate=1', '--set', 'strike=1',
                 '--set', f'MLP_corrections={corrected}', '--at', off, 'gate=0'])
    end = np.flatnonzero(x)[-1]                           # the original stops the voice at -80 dB; here the host does
    worst = db(np.abs(x[:end] - y[:end]).max() / np.abs(x).max())
    return worst, -140, f'key {key}, velocity {velocity}, {rate} Hz, corrections {corrected}, pedal {pedal}'


def chain(tmp, case):
    volume, depth, character, rate, velocity, keys = case
    on, frames = int(rate * .2) // 64 * 64, int(rate * 1.2)
    ours = ['--set', f'volume={volume}', '--set', f'depth={depth}', '--set', f'character={character}']
    for i, key in enumerate(keys):
        ours += ['--set', f'key{i}={key}', '--set', f'gain{i}={velocity / 127!r}', '--at', on, f'gate{i}=1']
    x, y = both(tmp, 'chain_' + '_'.join(map(str, case[:5])), rate, frames, WHOLE,
                [f'slider=1:{volume}', f'slider=2:{depth}', f'slider=3:{character}', 'slider=5:1', *[f'{on}:144:{k}:{velocity}' for k in keys]],
                os.path.join(tmp, 'chain.dsp'), ours)
    # At 44.1 and 88.2 kHz the original has another table for the vibrato, 9e-4 mA from the one of 48 and 96 kHz.
    accepted = -60 if rate % 44100 == 0 else -120
    return db(np.abs(x - y).max() / np.abs(x).max()), accepted, f'volume {volume}, vibrato {depth}, speaker {character}, {rate} Hz, velocity {velocity}, keys {keys}'


failed = 0
with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(6) as pool:
    with open(os.path.join(tmp, 'chain.dsp'), 'w', encoding='utf-8') as f:
        f.write(PROGRAM)
    for title, test, cases in (('A reed and its pickup', voice, VOICES), ('The whole instrument', chain, CHAINS)):
        print(title)
        for worst, accepted, name in pool.map(lambda c, t=test: t(tmp, c), cases):
            failed += not worst <= accepted
            print(f'  {"ok  " if worst <= accepted else "FAIL"} {worst:7.1f} dB (accepted {accepted})  {name}')
sys.exit(failed > 0)
