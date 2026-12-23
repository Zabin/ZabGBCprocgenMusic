#!/usr/bin/env python3
"""Remake the pictures in the README from the ROM: docs/roll.gif, radio.gif, screen.png, styles.png.

    python3 tools/pictures.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from driftune.emulator import Driftune  # noqa: E402
from driftune.styles import STYLES  # noqa: E402

DOCS = ROOT / 'docs'
EVERY = 3                   # frames per picture: 20 pictures a second


def shot(game):
    game.run(1, render=True)
    return game.pyboy.screen.image.convert('RGB').copy()


def film(game, seconds):
    out = []
    for _ in range(round(seconds * 60 / EVERY)):
        game.run(EVERY - 1)
        out.append(shot(game))
    return out


def save_gif(path, frames):
    """One palette for the whole film, from every colour in it, so nothing flickers."""
    colours = sorted({c for f in frames for _, c in f.getcolors(1 << 16)})
    strip = Image.new('RGB', (len(colours), 1))
    strip.putdata(colours)
    palette = strip.quantize(min(256, len(colours)))
    frames = [f.quantize(palette=palette, dither=Image.Dither.NONE)
              .resize((320, 288), Image.Resampling.NEAREST) for f in frames]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=EVERY * 1000 // 60,
                   loop=0, optimize=False)


def roll():
    game = Driftune()
    game.new_song(7)
    game.run(60 * 12)
    save_gif(DOCS / 'roll.gif', film(game, 8))
    game.stop()


def radio():
    """A blend playing, a retune, and what comes after."""
    game = Driftune()
    game.set_style('FUNK')
    game.set_beat('BREAKBEAT')
    game.new_song(11)
    game['view'] = game['radio_on'] = 1
    game['program_clock'], game.memory[game.symbols['program_clock'] + 1] = 0, 40
    game.run(60 * 6)
    frames = film(game, 4)
    game.pyboy.button('select', 3)
    save_gif(DOCS / 'radio.gif', frames + film(game, 5))
    game.stop()


def style_shot(name):
    game = Driftune()
    game.set_style(name)
    game.new_song(7)
    game.run(60 * 14)
    image = shot(game)
    game.stop()
    return image


def styles(pool):
    shots = list(pool.map(style_shot, [s['name'] for s in STYLES]))
    gap, columns = 8, 4
    rows = -(-len(shots) // columns)
    sheet = Image.new('RGB', (columns * (160 + gap) - gap, rows * (144 + gap) - gap), '#0d1117')
    for i, image in enumerate(shots):
        sheet.paste(image, (i % columns * (160 + gap), i // columns * (144 + gap)))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.Resampling.NEAREST).save(
        DOCS / 'styles.png', optimize=True)


def screen():
    """A still with its parts named."""
    game = Driftune()
    game.set_style('CHIP HERO')
    game.new_song(7)
    game.run(20)
    game.press('start+a')
    game['hint_message'], game['hint_page'], game['hint_clock'] = 255, 0, 255
    game.run(200)
    still = shot(game).resize((480, 432), Image.Resampling.NEAREST)
    game.stop()
    left, margin = 24, 24
    picture = Image.new('RGB', (900, 432 + 2 * margin), '#0d1117')
    picture.paste(still, (left, margin))
    draw = ImageDraw.Draw(picture)
    font = ImageFont.load_default(17)
    labels = [                                          # (y in Game Boy pixels, text)
        (24, 'Piano roll: the notes as they sound'),
        (75, 'Drums: taller is louder'),
        (84, 'Section, bar, beat, kept-tune heart, key'),
        (92, 'Each setting beside its button'),
        (132, "The voices' colours, levels and mutes"),
        (140, 'The button combinations, in turn'),
    ]
    y_text = [margin + 72, margin + 212, margin + 246, margin + 284, margin + 378, margin + 412]
    for (y, text), at in zip(labels, y_text):
        edge = left + 480
        draw.line([(edge + 4, margin + y * 3), (edge + 26, margin + y * 3), (edge + 44, at),
                   (edge + 56, at)], fill='#6e7681', width=2)
        draw.text((edge + 64, at), text, font=font, fill='#e6edf3', anchor='lm')
    picture.save(DOCS / 'screen.png', optimize=True)


def main():
    with ProcessPoolExecutor(4) as pool:
        jobs = [pool.submit(job) for job in (roll, radio, screen)]
        styles(pool)
        for job in jobs:
            job.result()
    for name in ('roll.gif', 'radio.gif', 'screen.png', 'styles.png'):
        print(f'docs/{name}: {(DOCS / name).stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
