#!/usr/bin/env python3
"""Pick four-bar drum performances from the Groove MIDI Dataset and write driftune/drummers.py.

    pip install mido
    curl -LO https://storage.googleapis.com/magentadata/datasets/groove/groove-v1.0.0-midionly.zip
    unzip groove-v1.0.0-midionly.zip
    python3 tools/import_drummers.py groove

The dataset is by Google LLC, CC BY 4.0. The result is committed, so building the ROM needs neither
the dataset nor this script.

A performance is snapped to sixteenths and reduced to the one drum the Game Boy can sound at a time:
the loudest, with kick, snare and toms ahead of cymbals. Notes played softly become lower case. For
each style the script then keeps the four phrases that are most typical of that kind of drumming,
played closest to the grid, and not all from one drummer's file.
"""
import argparse
import csv
import math
import re
from collections import Counter
from pathlib import Path

import mido

ROOT = Path(__file__).resolve().parent.parent
# Our style: which of the dataset's styles to listen to (prefixes), how fast, and a pattern that every
# bar must match with its cymbals removed (. is a rest). Ambient and Celtic are missing because
# nothing in the dataset is played like them.
BACKBEAT = r'....[SR].......[SR]...'
LISTEN_TO = {
    'HOUSE': (('dance/disco',), 100, 140, r'K...[SK]...K...[SK]...'),
    'TECHNO': (('dance/disco', 'rock', 'pop'), 110, 150, r'K...[SK]...K...[SK]...'),
    'DUB': (('reggae', 'rock/halftime', 'hiphop'), 55, 150, r'....[.KR]...[KSRT].......'),
    'BOSSA': (('latin/brazilian-bossa', 'latin/brazilian-samba', 'latin/samba', 'latin/brazilian'),
              80, 135, r'(?!.*S.*S.*S.*S).*[KT].*'),
    'BREAKBEAT': (('dance/breakbeat', 'neworleans/funk', 'jazz/funk', 'funk', 'hiphop'), 85, 180,
                  r'K...S.*K.*'),
    'FUNK': (('funk', 'soul'), 80, 125, r'K...S.*'),
    'LOFI TAPE': (('hiphop', 'pop/soft'), 60, 100, BACKBEAT),
    'HOLIDAY': (('pop', 'country', 'soul/motown', 'jazz/march'), 80, 150, r'.*K.*S.*'),
    'SYNTHWAVE': (('rock', 'pop'), 90, 135, r'K...S.......S...'),
    'CHIP HERO': (('punk', 'rock'), 115, 190, r'K...S.......S...'),
}
# (letter, rank): a higher rank wins the step unless it was barely touched.
DRUMS = {36: ('K', 3), 38: ('S', 3), 40: ('S', 3), 37: ('R', 3),
         **dict.fromkeys((43, 45, 47, 48, 50, 58), ('T', 3)),
         **dict.fromkeys((49, 52, 55, 57), ('C', 2)),
         **dict.fromkeys((26, 46), ('O', 1)),
         **dict.fromkeys((22, 42, 44, 51, 53, 59), ('H', 0))}
SILENT = 18
SOFT = .6                   # of how hard that drum is usually hit in the same file


def midi_notes(midi):
    return [m for m in mido.merge_tracks(midi.tracks)
            if m.type == 'note_on' and m.velocity > SILENT and m.note in DRUMS]


def performance(path):
    """[(bar string, mean distance from the grid in sixteenths)] for a MIDI file."""
    midi = mido.MidiFile(path)
    now, grid, error, played = 0, {}, {}, {}
    for message in midi_notes(midi):
        played.setdefault(DRUMS[message.note][0], []).append(message.velocity)
    usual = {letter: sorted(v)[len(v) * 3 // 4] for letter, v in played.items()}
    for message in mido.merge_tracks(midi.tracks):
        now += message.time
        if message.type != 'note_on' or message.velocity <= SILENT or message.note not in DRUMS:
            continue
        exact = now / midi.ticks_per_beat * 4
        step = round(exact)
        letter, rank = DRUMS[message.note]
        soft = message.velocity < SOFT * usual[letter]
        grid[step] = max(grid.get(step, ()), (rank * (1 - .6 * soft), message.velocity,
                                              letter.lower() if soft else letter))
        error.setdefault(step // 16, []).append(abs(exact - step))
    return [(''.join(grid[s][2] if s in grid else '.' for s in range(b, b + 16)),
             sum(error.get(b // 16, [1])) / len(error.get(b // 16, [1])))
            for b in range(0, max(grid, default=-1) + 1, 16)]


def skeleton(bar):
    return ''.join(c.upper() if c in 'KSRTk' else '.' for c in bar)     # ghost notes do not count


def choose(rows, dataset, shape, taken, count=4):
    """The best phrases among the dataset rows, as (score, file, first bar, four strings)."""
    played = {r['midi_filename']: performance(dataset / r['midi_filename']) for r in rows}
    common = Counter(skeleton(bar) for bars in played.values() for bar, _ in bars)
    total = sum(common.values())
    found = []
    shape = re.compile(shape)
    for name, bars in played.items():
        for start in range(0, len(bars) - 3, 4):
            phrase = [bar for bar, _ in bars[start:start + 4]]
            loose = max(error for _, error in bars[start:start + 4])
            hits = [16 - bar.count('.') for bar in phrase]
            strong = [sum(c in 'KSRT' for c in bar) for bar in phrase]
            different = len(set(phrase))
            if not all(shape.fullmatch(skeleton(bar)) for bar in phrase):
                continue
            if not (6 <= min(hits) and max(hits) <= 15 and max(strong) <= 10 and different >= 2):
                continue
            typical = sum(math.log(common[skeleton(bar)] / total) for bar in phrase) / 4
            found.append((typical - 8 * loose + .5 * (different >= 3), name, start, phrase))
    found.sort(reverse=True)
    out, files, seen = [], Counter(), taken
    for limit in (1, 2, 4):                     # one phrase a file if possible, then more
        for item in found:
            key = ''.join(item[3]).upper()
            piece = item[1].split('_', 1)[1]    # several drummers play some of the same pieces
            if len(out) < count and files[piece] < limit and key not in seen:
                out.append(item)
                files[piece] += 1
                seen.add(key)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('dataset', type=Path, help='the unzipped "groove" directory')
    args = parser.parse_args()
    rows = [r for r in csv.DictReader((args.dataset / 'info.csv').open())
            if r['beat_type'] == 'beat' and r['time_signature'] == '4-4']
    lines = ['"""Four-bar performances by real drummers. Written by tools/import_drummers.py; do not edit.',
             '', 'Adapted from the Groove MIDI Dataset (Google LLC, CC BY 4.0): see docs/CREDITS.md.',
             'Letters are as in styles.py, except that lower case means played softly.', '"""',
             '', '# style: [(source file, first bar, four bars)]', 'DRUMMERS = {']
    taken = set()
    for style, (kinds, slowest, fastest, shape) in LISTEN_TO.items():
        wanted = [r for r in rows if slowest <= int(r['bpm']) <= fastest
                  and any(r['style'] == k or r['style'].startswith(k + '/') or
                          '/' in k and r['style'].startswith(k) for k in kinds)]
        phrases = choose(wanted, args.dataset, shape, taken)
        assert len(phrases) == 4, (style, len(phrases))
        lines.append(f'    {style!r}: [')
        for _, name, bar, phrase in phrases:
            lines.append(f'        ({name!r}, {bar},')
            lines.append(f'         {phrase[:2]!r}'[:-1] + ',')
            lines.append(f'          {phrase[2:]!r}'.replace('[', '', 1) + '),')
        lines.append('    ],')
        print(style, len(wanted), 'files')
        for score, name, bar, phrase in phrases:
            print(f'  {score:6.2f}', *phrase, name.split('/')[-1], bar)
    lines.append('}')
    (ROOT / 'driftune' / 'drummers.py').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
