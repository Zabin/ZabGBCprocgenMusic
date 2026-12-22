#!/usr/bin/env python3
"""Show the bars real drummers play most, by style, as 16-step strings for driftune/styles.py.

    pip install mido
    curl -LO https://storage.googleapis.com/magentadata/datasets/groove/groove-v1.0.0-midionly.zip
    unzip groove-v1.0.0-midionly.zip
    python3 tools/groove_grid.py groove hiphop funk latin/brazilian-bossa

Reads the Groove MIDI Dataset (Google LLC, CC BY 4.0). Each line is a count, the kick, snare, rim and
tom pattern, and a file that contains it. Hats and ghost notes are left for you to fill in: the
Game Boy has one noise channel, so they have to share it.
"""
import argparse
import csv
from collections import Counter
from pathlib import Path

import mido

DRUMS = {36: 'K', 38: 'S', 40: 'S', 37: 'R', **dict.fromkeys((43, 45, 47, 48, 50, 58), 'T')}
QUIETEST = 35


def bars(path):
    """Yield each bar as a 16-character string, snapped to sixteenths, the loudest drum winning."""
    midi = mido.MidiFile(path)
    now, grid = 0, {}
    for message in mido.merge_tracks(midi.tracks):
        now += message.time
        if message.type == 'note_on' and message.velocity > QUIETEST and message.note in DRUMS:
            step = round(now / midi.ticks_per_beat * 4)
            grid[step] = max(grid.get(step, (0, '')), (message.velocity, DRUMS[message.note]))
    for start in range(0, max(grid, default=-1) + 1, 16):
        yield ''.join(grid.get(start + i, (0, '.'))[1] for i in range(16))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('dataset', type=Path, help='the unzipped "groove" directory')
    parser.add_argument('style', nargs='+', help='start of a style name in info.csv')
    parser.add_argument('--count', type=int, default=10)
    args = parser.parse_args()
    rows = [r for r in csv.DictReader((args.dataset / 'info.csv').open())
            if r['beat_type'] == 'beat' and r['time_signature'] == '4-4']
    for style in args.style:
        counts, where = Counter(), {}
        for row in rows:
            if row['style'].startswith(style):
                for bar in bars(args.dataset / row['midi_filename']):
                    counts[bar] += 1
                    where.setdefault(bar, row['midi_filename'])
        print(style)
        for bar, n in counts.most_common(args.count):
            print(f'{n:5}  {bar}  {where[bar]}')


if __name__ == '__main__':
    main()
