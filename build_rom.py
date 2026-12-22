#!/usr/bin/env python3
"""Build Driftune.gbc. Needs nothing but Python: the assembler is driftune/asm.py.

    python3 build_rom.py [output.gbc] [--symbols]
"""
import argparse
from pathlib import Path

from driftune import gfx, music_data
from driftune.asm import Assembler, write_header

ROOT = Path(__file__).resolve().parent
SOURCES = ['ram.asm', 'main.asm', 'player.asm', 'composer.asm', 'screen.asm']


def build():
    """Assemble the ROM. Returns (image, assembler); the latter knows every symbol's address."""
    asm = Assembler(charmap=gfx.CHARMAP)
    asm.define(
        TICKS_PER_STEP=music_data.TICKS_PER_STEP,
        SECTION_COUNT=len(music_data.SECTIONS),
        FIRST_REROLL_SECTION=music_data.FIRST_REROLL_SECTION,
        MUTATE_SECTION=music_data.MUTATE_SECTION,
        LOWEST_PULSE_NOTE=next(i for i in range(music_data.NOTE_COUNT)
                               if music_data.note_hz(i) > 64),
        ROLE_PAD=music_data.PAD, ROLE_ARP=music_data.ARP, ROLE_STAB=music_data.STAB,
        ROLE_ECHO=music_data.ECHO, ROLE_COUNTER=music_data.COUNTER,
        ROLL_ROWS=gfx.ROLL_ROWS, ROLL_FIRST_TILE=gfx.ROLL_FIRST_TILE,
        GLYPH_BYTES=len(gfx.glyph_tiles()),
        CHAR_1=gfx.CHARMAP['1'], CHAR_SLASH=gfx.CHARMAP['/'],
        **gfx.ICON_TILES,
    )
    for name in SOURCES:
        asm.source((ROOT / 'src' / name).read_text(), name)

    for tables in (music_data.tables(), gfx.tables()):
        for label, values in tables.items():
            asm.table(label, values)
    for label, (width, strings) in music_data.text_tables().items():
        asm.table(label, [gfx.CHARMAP[c] for s in strings for c in s.ljust(width)])

    image = asm.link()
    write_header(image, 'DRIFTUNE')
    return image, asm


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('output', nargs='?', default=ROOT / 'Driftune.gbc', type=Path)
    parser.add_argument('--symbols', action='store_true',
                        help='also write a .sym file for BGB, Emulicious or SameBoy')
    args = parser.parse_args()
    image, asm = build()
    args.output.write_bytes(image)
    print(f'{args.output}: {len(image)} bytes, {asm.used_bytes()} used')
    if args.symbols:
        path = args.output.with_suffix('.sym')
        path.write_text(''.join(f'00:{v:04X} {k}\n' for k, v in sorted(
            asm.symbols.items(), key=lambda kv: kv[1])
            if k[0].islower()))
        print(path)


if __name__ == '__main__':
    main()
