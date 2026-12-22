#!/usr/bin/env python3
"""Record what Driftune plays: a WAV, a screenshot, or a readable score.

    python3 tools/record.py out.wav --style "LOFI TAPE" --seconds 60
    python3 tools/record.py out.png --style BOSSA --seconds 12
    python3 tools/record.py score --seed 7 --bars 8

    python3 tools/record.py out.wav --style AMBIENT --beat FUNK --drums LIVE

--press takes buttons to tap first, e.g. --press up,up,select+down or --press start+up for the radio
"""
import argparse
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from driftune import music_data  # noqa: E402
from driftune.emulator import Driftune  # noqa: E402


def write_wav(path, frames, rate):
    audio = np.concatenate(frames).astype(float)
    audio -= audio.mean(axis=0)
    audio *= 0.8 * 32767 / max(1, np.abs(audio).max())
    with wave.open(str(path), 'wb') as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(audio.astype('<i2').tobytes())


def print_score(bars):
    names = ['G', 'G#', 'A', 'A#', 'B', 'C', 'C#', 'D', 'D#', 'E', 'F', 'F#']

    def cell(step, voice):
        note = getattr(step, voice)
        if note is None:
            return '.'
        return f'{names[note % 12]}{(note + 7) // 12 + 1}' if getattr(step, voice + '_on') else '-'

    for bar in bars:
        first = bar[0]
        print(f'{music_data.SECTIONS[first.section]["name"]} {first.bar + 1}  '
              f'(density {first.density})')
        for voice in ('lead', 'harm', 'bass'):
            print(f'  {voice} ', ' '.join(f'{cell(s, voice):3}' for s in bar))
        print('  drum ', ' '.join(f'{s.drum or ".":3}' for s in bar))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('output', help='a .wav or .png path, or the word "score"')
    parser.add_argument('--style', choices=[s['name'] for s in music_data.STYLES])
    parser.add_argument('--beat', choices=[s['name'] for s in music_data.STYLES],
                        help="another style's drums and bass")
    parser.add_argument('--drums', choices=['MIXED', 'PATTERN', 'LIVE'])
    parser.add_argument('--seed', type=int, help='start a new tune from this seed')
    parser.add_argument('--press', default='', help='comma-separated buttons to tap first')
    parser.add_argument('--seconds', type=float, default=30)
    parser.add_argument('--bars', type=int, default=8, help='length of a score')
    args = parser.parse_args()

    game = Driftune(sound=args.output.endswith('.wav'))
    if args.style:
        game.set_style(args.style)
    if args.beat:
        game.set_beat(args.beat)
    if args.drums:
        game.set_drums(args.drums)
    if args.press:
        game.press(*args.press.split(','))
    if args.seed is not None:
        game.new_song(args.seed)

    if args.output == 'score':
        print_score(game.bars(args.bars))
    elif args.output.endswith('.wav'):
        game.audio.clear()
        game.run(round(args.seconds * 60))
        write_wav(args.output, game.audio, game.pyboy.sound.sample_rate)
    elif args.output.endswith('.png'):
        game.run(round(args.seconds * 60))
        game.run(1, render=True)
        game.pyboy.screen.image.convert('RGB').resize((640, 576), 0).save(args.output)
    else:
        parser.error('output must be a .wav or .png path, or "score"')
    game.stop()


if __name__ == '__main__':
    main()
