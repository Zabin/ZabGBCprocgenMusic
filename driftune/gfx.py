"""Tiles, icons, palettes and the static part of the screen.

The upper 80 lines are the piano roll: a scrolling bitmap the ROM plots into as notes sound. The
lower 64 lines are the settings panel, a 20x8 window made of the glyphs defined here. The other view,
the radio, is in radio.py.
"""
import re

from . import radio
from .styles import STYLES

ROLL_ROWS = 10              # tile rows of piano roll; the last one is the drum lane
ROLL_FIRST_TILE = 96        # glyphs use tiles 0-95, roll bitmap 96-255 in each VRAM bank

# ── Glyphs ────────────────────────────────────────────────────────────────────
# Classic 5x7 font, ASCII 32-90, one byte per column with the top pixel in bit 0.
FONT = """
0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649562050 0008070300
001C224100 0041221C00 2A1C7F1C2A 08083E0808 0080703000 0808080808 0000606000 2010080402
3E5149453E 00427F4000 7249494946 2141494D33 1814127F10 2745454539 3C4A494931 4121110907
3649494936 464949291E 0000140000 0040340000 0008142241 1414141414 0041221408 0201590906
3E415D594E 7C1211127C 7F49494936 3E41414122 7F4141413E 7F49494941 7F09090901 3E41415173
7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F021C027F 7F0408107F 3E4141413E
7F09090906 3E4151215E 7F09192946 2649494932 03017F0103 3F4040403F 1F2040201F 3F4038403F
6314081463 0304780403 6159494D43
""".split()

# '#' = colour 3, '+' = colour 2, '-' = colour 1, '.' = colour 0
ICONS = {
    'seg_empty': ['........', '.------.', '.-....-.', '.-....-.', '.-....-.', '.-....-.',
                  '.------.', '........'],
    'seg_full': ['........', '.######.', '.######.', '.######.', '.######.', '.######.',
                 '.######.', '........'],
    'beat_off': ['........', '........', '...--...', '..----..', '..----..', '...--...',
                 '........', '........'],
    'beat_on': ['........', '..####..', '.######.', '.######.', '.######.', '.######.',
                '..####..', '........'],
    'pad_v': ['...##...', '..####..', '.######.', '........', '........', '.######.',
              '..####..', '...##...'],
    'pad_h': ['........', '..#..#..', '.##..##.', '###..###', '###..###', '.##..##.',
              '..#..#..', '........'],
    'button_a': ['..####..', '.##..##.', '##.##.##', '##....##', '##.##.##', '##.##.##',
                 '.######.', '..####..'],
    'button_b': ['..####..', '.#...##.', '##.##.##', '##...###', '##.##.##', '##...###',
                 '.######.', '..####..'],
    'pad': ['..####..', '..#..#..', '###..###', '#......#', '#......#', '###..###',
            '..#..#..', '..####..'],
    'pad_up': ['...##...', '..####..', '.######.', '########', '...##...', '...##...', '...##...',
               '........'],
    'pad_down': ['...##...', '...##...', '...##...', '########', '.######.', '..####..', '...##...',
                 '........'],
    'heart': ['........', '.##.##..', '#######.', '#######.', '.#####..', '..###...', '...#....',
              '........'],
    'muted': ['........', '.--..--.', '..----..', '...--...', '...--...', '..----..',
              '.--..--.', '........'],
}


def pill(text):
    """Two tiles of button label: three 3x5 letters cut out of a lozenge."""
    letters = {'S': '###/#../###/..#/###', 'T': '###/.#./.#./.#./.#.', 'A': '###/#.#/###/#.#/#.#',
               'E': '###/#../###/#../###', 'L': '#../#../#../#../###'}
    rows = ['.' + '#' * 13 + '..', *['#' * 15 + '.' for _ in range(5)], '.' + '#' * 13 + '..',
            '.' * 16]
    for i, letter in enumerate(text):
        for y, line in enumerate(letters[letter].split('/')):
            for x, dot in enumerate(line):
                if dot == '#':
                    row = rows[y + 1]
                    at = 2 + 4 * i + x
                    rows[y + 1] = row[:at] + '.' + row[at + 1:]
    return [r[:8] for r in rows], [r[8:] for r in rows]


ICONS['start_l'], ICONS['start_r'] = pill('STA')
ICONS['select_l'], ICONS['select_r'] = pill('SEL')
for _n in range(8):         # level meters
    ICONS[f'meter_{_n}'] = ['.######.' if row >= 7 - _n else '........' for row in range(8)]
ICONS.update({              # sprites
    'orb_large': ['..####..', '.######.', '###++###', '##++++##', '##++++##', '###++###',
                  '.######.', '..####..'],
    'orb_small': ['........', '...##...', '..####..', '.##++##.', '.##++##.', '..####..',
                  '...##...', '........'],
    'star': ['........', '........', '........', '...#....', '........', '........', '........',
             '........'],
    'twinkle': ['........', '...-....', '...+....', '.-+#+-..', '...+....', '...-....',
                '........', '........'],
})


def font_tile(columns_hex):
    columns = bytes.fromhex(columns_hex)
    out = []
    for row in range(8):
        bits = sum(((c >> row) & 1) << (6 - i) for i, c in enumerate(columns))
        bits |= bits >> 1   # embolden: one-pixel strokes are too faint on a GBC screen
        out += [bits, bits]
    return out


def icon_tile(rows):
    out = []
    for row in rows:
        colours = ['.-+#'.index(c) for c in row]
        assert len(colours) == 8, row
        out += [sum((c & 1) << (7 - i) for i, c in enumerate(colours)),
                sum((c >> 1) << (7 - i) for i, c in enumerate(colours))]
    return out


CHARMAP = {chr(32 + i): i for i in range(len(FONT))}
FIRST_ICON = len(FONT)
ICON_TILES = {f'TILE_{name.upper()}': FIRST_ICON + i for i, name in enumerate(ICONS)}
assert FIRST_ICON + len(ICONS) <= ROLL_FIRST_TILE


def glyph_tiles():
    out = []
    for glyph in FONT:
        out += font_tile(glyph)
    for rows in ICONS.values():
        assert len(rows) == 8
        out += icon_tile(rows)
    return out


# ── Colours ───────────────────────────────────────────────────────────────────
def rgb(hex_colour):
    r, g, b = (int(hex_colour[i:i + 2], 16) >> 3 for i in (0, 2, 4))
    return r | g << 5 | b << 10


def mix(a, b, t):
    return ''.join(f'{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02x}'
                   for i in (0, 2, 4))


# One theme per style, in the same order as music_data.STYLES.
# sky = roll background, glow = what the beat pulses it towards; lead/harm/bass/drum colour both
# the traces in the roll and the matching names in the panel, so the panel is the roll's legend.
THEMES = [
    dict(sky='14082c', glow='4a1868', lead='ff58b8', harm='30d8f8', bass='7858f8', drum='f8c848'),
    dict(sky='082048', glow='1850a0', lead='f8f048', harm='58e870', bass='f06848', drum='e8e8f8'),
    dict(sky='281810', glow='583828', lead='f8c888', harm='c89078', bass='88a878', drum='e8d8b8'),
    dict(sky='081410', glow='0c4838', lead='58f888', harm='20b8a0', bass='b0f040', drum='f0f8f0'),
    dict(sky='081c38', glow='184868', lead='c8f0f8', harm='68b0f0', bass='5878d0', drum='a0c8d8'),
    dict(sky='200808', glow='601810', lead='f8a030', harm='f05848', bass='d03078', drum='f8e8c0'),
    dict(sky='082818', glow='186038', lead='f85858', harm='f8e8c8', bass='50c868', drum='f8d048'),
    dict(sky='182030', glow='385068', lead='f8b060', harm='f07888', bass='48b8a8', drum='f0e0a0'),
    dict(sky='280c28', glow='702058', lead='f8c028', harm='f87830', bass='a860f0', drum='f8f0d0'),
    dict(sky='0c2820', glow='286848', lead='f8f8a8', harm='78c8a0', bass='c89850', drum='d8c8a0'),
    dict(sky='181c08', glow='485010', lead='f8d838', harm='48b848', bass='e04838', drum='d8d8a8'),
    dict(sky='101040', glow='4028a0', lead='f890d8', harm='70e0f8', bass='f8a040', drum='f0f0f8'),
]
assert len(THEMES) == len(STYLES)


def theme_palettes(t):
    """Eight BG palettes then eight OBJ palettes, 128 bytes, in hardware order."""
    panel = mix(t['sky'], '000000', .55)
    dim = mix(panel, 'ffffff', .28)
    white = 'f8f8f8'

    def panel_palette(colour):
        return [panel, dim, mix(panel, colour, .6), colour]

    bg = [
        [t['sky'], t['bass'], t['harm'], t['lead']],            # 0 roll
        [mix(t['sky'], '000000', .3), t['drum'], mix(t['drum'], t['lead'], .5),
         mix(t['drum'], t['sky'], .5)],                         # 1 drum lane: kick snare hat
        panel_palette(white),                                   # 2 values
        panel_palette(mix(panel, white, .55)),                  # 3 labels
        panel_palette(t['lead']), panel_palette(t['harm']),     # 4 5
        panel_palette(t['bass']), panel_palette(t['drum']),     # 6 7
    ]
    obj = [[t['sky'], mix(t['sky'], t[v], .4), white, t[v]] for v in ('lead', 'harm', 'bass')]
    stars = mix(t['sky'], white, .45)
    obj += [[t['sky'], mix(t['sky'], white, .25), stars, stars]]
    obj += [['000000', '801008', 'c02010', 'f83820']] * 4   # the radio's needle
    out = []
    for palette in bg + obj:
        for colour in palette:
            out += rgb(colour).to_bytes(2, 'little')
    return out


def theme_pulse(t):
    """Four shades of roll background, from rest to full beat."""
    return [b for i in range(4)
            for b in rgb(mix(t['sky'], t['glow'], i / 3)).to_bytes(2, 'little')]


# ── Panel layout ──────────────────────────────────────────────────────────────
VALUE, LABEL, C_LEAD, C_HARM, C_BASS, C_DRUM = 2, 3, 4, 5, 6, 7


def panel():
    """(tiles, attributes) for the 20x8 panel; the ROM fills in the values."""
    rows = [
        ([], '', LABEL),
        (['start_l', 'start_r'], 'STYLE', LABEL),
        (['pad_v'], ' TEMPO', LABEL),
        (['pad_h'], ' OCTAVE', LABEL),
        (['button_a'], ' SCALE', LABEL),
        (['button_b'], ' DENSITY', LABEL),
        ([], 'LEAD HARM BASS DRUM', LABEL),
        (['select_l', 'select_r'], ' NEW TUNE  +', LABEL),
    ]
    tiles, attrs = [], []
    for icons, text, colour in rows:
        row = [ICON_TILES[f'TILE_{i.upper()}'] for i in icons] + [CHARMAP[c] for c in text]
        tiles += row + [0] * (20 - len(row))
        attrs += [VALUE] * len(icons) + [colour] * (9 - len(icons)) + [VALUE] * 11
    attrs[0:20] = [C_LEAD] * 7 + [LABEL] * 5 + [VALUE] * 8
    attrs[120:140] = [C_LEAD] * 5 + [C_HARM] * 5 + [C_BASS] * 5 + [C_DRUM] * 5
    attrs[142:160] = [LABEL] * 18
    tiles[154] = ICON_TILES['TILE_PAD']
    tiles[155:159] = [CHARMAP[c] for c in 'MUTE']
    return tiles, attrs


# The bottom line: pages it turns through by itself, then what buttons make it say. The ROM fills in
# the values, at column 11, and the slot number, at column 17. Names in {} are icons.
HINTS = {
    'NEW_TUNE': '{select_l}{select_r} NEW TUNE  +{pad}MUTE',
    'BEAT': '{start_l}{start_r}+{pad_h} BEAT',
    'DRUMS': '{start_l}{start_r}+{pad_down} DRUMS',
    'RADIO': '{start_l}{start_r}+{pad_up} RADIO',
    'KEEP': '{start_l}{start_r}+{button_a} KEEP +{button_b} RECALL',
    'RETUNE': '{select_l}{select_r} RETUNE    +{pad}MUTE',
    'KEPT': '{heart}  KEPT IN SLOT',
    'LET_GO': ' LET GO OF SLOT',
    'RECALLED': '{heart}  PLAYING SLOT',
    'NONE_KEPT': '  NO TUNES KEPT YET',
    'FULL': '  ALL 32 SLOTS FULL',
}
HINT_PAGES = 5


def hint_tiles(text):
    tiles = [ICON_TILES[f'TILE_{part[1:-1].upper()}'] if part[0] == '{' else CHARMAP[part]
             for part in re.findall(r'{\w+}|.', text)]
    assert len(tiles) <= 20, text
    return tiles + [0] * (20 - len(tiles))


def constants():
    return dict(ICON_TILES, HINT_PAGES=HINT_PAGES, GLASS_ROW=radio.GLASS_ROW,
                GLASS_LEFT=radio.GLASS_LEFT, **radio.build(rgb)[1],
                **{f'HINT_{name}': i for i, name in enumerate(HINTS)})


def tables():
    tiles, attrs = panel()
    return {
        **radio.build(rgb)[0],
        'txt_hints': [t for text in HINTS.values() for t in hint_tiles(text)],
        'tbl_stations': [radio.STATION_X + radio.STATION_GAP * i for i in range(len(STYLES))],
        'gfx_glyphs': glyph_tiles(),
        'gfx_palettes': [b for t in THEMES for b in theme_palettes(t)],
        'gfx_pulse': [b for t in THEMES for b in theme_pulse(t)],
        'gfx_panel_tiles': tiles,
        'gfx_panel_attrs': attrs,
    }
