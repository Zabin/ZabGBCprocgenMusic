"""The vintage radio: a 160x144 picture drawn here in code, then cut into tiles.

The picture lives in parts of video memory the piano roll does not use: its tiles are 0-95 of bank 1
and its map is rows 10-27 of the background, so changing views only means changing where the screen
looks. The ROM animates it with sprites (the needle, the notes), two sets of tile swaps (the magic
eye, the tuning knob), two colours (the wall and the speaker cloth) and the text on the glass.
"""
import math

from .styles import STYLES

COLUMNS, ROWS = 20, 18
MAX_TILES = 96
# Palettes. WALL and colour 0 of WOOD follow the style's sky and pulse with the beat.
WALL, WOOD, BRIGHT, AMBER, CLOTH, BRASS, EYE, TABLE = range(8)
PALETTES = [                                            # numbers 1-7; WALL is the style's own
    ('000000', '381408', '8c4418', 'd88c40'),           # WOOD: wall, dark, middle, light
    ('381408', '784010', 'c88028', 'f8f0c0'),           # BRIGHT: the lit glass, main text
    ('381408', '784010', 'c88028', 'f0a838'),           # AMBER: the lit glass, the rest
    ('200c08', '604020', '907040', 'e0b860'),           # CLOTH: gaps, weave, weave lit, brass trim
    ('8c4418', '281008', 'c89038', 'f8e8a0'),           # BRASS: wood behind, dark, brass, shine
    ('8c4418', '080c08', '188838', '80f878'),           # EYE: wood behind, black, glow, bright
    ('281008', '140804', '502410', 'c89868'),           # TABLE: top, shadow, feet, text
]
CLOTH_PULSE = ['907040', 'a07c48', 'b08850', 'c89c60']  # its third colour, by how hard the drums hit

GLASS_LEFT, GLASS_ROW = 2, 5                            # in tiles; text rows are 16 wide
STATION_X, STATION_GAP = 25, 10                         # where the needle stops for each style
assert STATION_X + STATION_GAP * (len(STYLES) - 1) < 142

TINY = {                                                # 3x5 letters, one octal digit a row
    '0': 0o75557, '1': 0o26227, '2': 0o71747, '3': 0o71717, '4': 0o55711, '5': 0o74717,
    '6': 0o74757, '7': 0o71122, '8': 0o75757, '9': 0o75717, 'E': 0o74647, 'L': 0o44447,
    'D': 0o65556, 'F': 0o74644, 'I': 0o72227, 'N': 0o65555, 'R': 0o65655, 'O': 0o75557, 'T': 0o72222, 'U': 0o55557, 'V': 0o55552,
}


class Canvas:
    def __init__(self, width, height, fill=0):
        self.width, self.height = width, height
        self.pixels = [[fill] * width for _ in range(height)]

    def dot(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.pixels[y][x] = colour

    def box(self, x, y, width, height, colour):
        for j in range(y, y + height):
            for i in range(x, x + width):
                self.dot(i, j, colour)

    def disc(self, x, y, radius, colour):
        """Centred on the corner between pixels, so it is symmetrical and its tiles can be flipped."""
        for j in range(y - radius, y + radius):
            for i in range(x - radius, x + radius):
                if (i + .5 - x) ** 2 + (j + .5 - y) ** 2 <= radius ** 2:
                    self.dot(i, j, colour)

    def tiny(self, x, y, text, colour):
        for letter in text:
            for row in range(5):
                bits = TINY[letter] >> 3 * (4 - row) & 7
                for i in range(3):
                    if bits >> (2 - i) & 1:
                        self.dot(x + i, y + row, colour)
            x += 4

    def tile(self, column, row):
        return tuple(tuple(line[column * 8:column * 8 + 8])
                     for line in self.pixels[row * 8:row * 8 + 8])


class Tiles:
    """Tile store that recognises a tile it already has, flipped or not."""

    def __init__(self):
        self.tiles = []

    def add(self, tile):
        """Returns (number, flip bits of the map attribute)."""
        for flips in range(4):
            wanted = tile
            if flips & 1:
                wanted = tuple(row[::-1] for row in wanted)
            if flips & 2:
                wanted = wanted[::-1]
            if wanted in self.tiles:
                return self.tiles.index(wanted), flips << 5
        self.tiles.append(tile)
        return len(self.tiles) - 1, 0

    def packed(self):
        return [sum((c >> plane & 1) << (7 - i) for i, c in enumerate(row))
                for tile in self.tiles for row in tile for plane in (0, 1)]


def draw():
    """The still picture, and the palette of each cell."""
    c = Canvas(COLUMNS * 8, ROWS * 8)
    palette = [[WALL] * COLUMNS for _ in range(ROWS)]

    def paint(column, row, width, height, number):
        for j in range(row, row + height):
            palette[j][column:column + width] = [number] * width

    # Cabinet: rounded at the top, a highlight along the edge, some grain.
    paint(1, 4, 18, 12, WOOD)
    for inset, colour in ((0, 1), (1, 3), (2, 2)):
        x0, x1, y0, r = 8 + inset, 152 - inset, 32 + inset, 8 - inset
        c.box(x0, y0 + r, x1 - x0, 96 - r - inset, colour)
        c.box(x0 + r, y0, x1 - x0 - 2 * r, r, colour)
        c.disc(x0 + r, y0 + r, r, colour)
        c.disc(x1 - r, y0 + r, r, colour)
    for y in (92, 122):
        for x in range(12, 148):
            if 2 <= x % 16 <= 9 and not (y == 122 and 56 <= x < 104):
                c.dot(x, y + (x % 16 > 5), 1)

    c.tiny(65, 121, 'DRIFTUNE', 3)

    # Glass, with a bezel, a tuning scale and a mark for each style.
    c.box(14, 35, 132, 55, 1)
    c.box(15, 36, 130, 53, 3)
    c.box(16, 37, 128, 51, 1)               # wood's dark brown passes for glass above the text
    c.box(16, 40, 128, 48, 0)
    paint(GLASS_LEFT, GLASS_ROW, 16, 6, AMBER)
    c.box(20, 80, 120, 1, 2)
    for i in range(len(STYLES)):
        x = STATION_X + STATION_GAP * i
        c.box(x, 81, 1, 5, 3)
        if i:
            c.box(x - STATION_GAP // 2, 81, 1, 2, 2)
    for i, number in enumerate(('55', '65', '80', '100', '130', '160')):
        c.tiny(STATION_X + STATION_GAP * 2 * i - 2 * len(number) + 1, 73, number, 3)

    # Speaker: cloth over a cone, behind three brass bars.
    paint(2, 12, 7, 3, CLOTH)
    c.box(16, 96, 56, 24, 1)
    c.disc(44, 108, 11, 0)
    c.disc(44, 108, 4, 1)
    for y in range(97, 119):
        for x in range(17, 71):
            if (x + y) % 2 == 0:
                c.dot(x, y, 2)
    for x, y, w, h in ((16, 96, 56, 1), (16, 119, 56, 1), (16, 96, 1, 24), (71, 96, 1, 24),
                       (16, 103, 56, 1), (16, 112, 56, 1)):
        c.box(x, y, w, h, 3)

    # The eye and the knobs; the ROM redraws the eye and the right-hand knob.
    paint(10, 12, 2, 3, EYE)
    paint(13, 12, 5, 3, BRASS)
    for column in (12, 15):
        paint(column, 12, 1, 3, WOOD)
    for column in (10, 11, 13, 14, 15, 16, 17):         # colour 0 is wood in these palettes
        for row in (12, 13, 14):
            if palette[row][column] != WOOD:
                c.box(column * 8, row * 8, 8, 8, 0)
    for frame, column in ((eye(2), 10), (knob(5), 13), (knob(0), 16)):
        for j in range(16):
            for i in range(16):
                c.dot(column * 8 + i, 96 + j, frame.pixels[j][i])
    c.tiny(107, 114, 'VOL', 1)
    c.tiny(129, 114, 'TUNE', 1)

    # Table: feet, a shadow, and a row left for the hints.
    paint(0, 16, COLUMNS, 2, TABLE)
    c.box(0, 128, 160, 16, 0)
    c.box(0, 128, 160, 1, 2)
    c.box(8, 128, 144, 4, 1)
    for x in (16, 128):
        c.box(x, 128, 16, 3, 2)
    return c, palette


EYE_FRAMES = 6
KNOB_FRAMES = 8


def eye(openness):
    """A magic eye: a green disc with a dark wedge that closes as the signal gets stronger."""
    c = Canvas(16, 16)
    c.disc(8, 8, 8, 1)
    wedge = math.radians(85 - 80 * openness / (EYE_FRAMES - 1))
    for y in range(16):
        for x in range(16):
            dx, dy = x + .5 - 8, y + .5 - 8
            distance = math.hypot(dx, dy)
            if 2 < distance < 6.8:
                c.dot(x, y, 2 if math.atan2(abs(dx), dy) < wedge else 3)
    return c


def knob(turn):
    c = Canvas(16, 16)
    c.disc(8, 8, 8, 1)
    c.disc(8, 8, 6, 2)
    angle = turn * 2 * math.pi / KNOB_FRAMES
    for r in (2, 3, 4, 5):
        for off in (-.5, .5):
            c.dot(math.floor(8 + r * math.sin(angle) + off * math.cos(angle)),
                  math.floor(8 - r * math.cos(angle) + off * math.sin(angle)), 3 if r > 2 else 1)
    return c


SPRITES = {
    'needle': ['...#....'] * 8,
    'note_a': ['...##...', '...#.#..', '...#..#.', '...#....', '.###....', '####....', '.##.....',
               '........'],
    'note_b': ['..#####.', '..#...#.', '..#...#.', '..#...#.', '.##..##.', '###.###.', '.#...#..',
               '........'],
}


def build(rgb):
    """(ROM tables, assembler constants). rgb turns 'rrggbb' into a hardware colour."""
    picture, palette = draw()
    store = Tiles()
    text_rows = {(column, row) for row in range(GLASS_ROW, GLASS_ROW + 4)
                 for column in range(GLASS_LEFT, GLASS_LEFT + 16)}
    text_rows |= {(column, ROWS - 1) for column in range(COLUMNS)}
    tiles, attributes = [], []

    def cell(tile, number):
        index, flips = store.add(tile)
        return index, number | 8 | flips                # bit 3: tile bank 1

    for row in range(ROWS):
        for column in range(COLUMNS):
            number = palette[row][column]
            if (column, row) in text_rows:              # font tiles, bank 0
                index, attribute = 0, BRIGHT if row == GLASS_ROW else number
            else:
                index, attribute = cell(picture.tile(column, row), number)
            tiles.append(index)
            attributes.append(attribute)

    def frames(draw_frame, count, number):
        """Eight bytes a frame: four tiles, then four attributes."""
        out = []
        for i in range(count):
            cells = [cell(draw_frame(i).tile(x, y), number) for y in (0, 1) for x in (0, 1)]
            out += [c[0] for c in cells] + [c[1] for c in cells]
        return out

    eyes = frames(eye, EYE_FRAMES, EYE)
    knobs = frames(knob, KNOB_FRAMES, BRASS)
    constants = {}
    for name, rows in SPRITES.items():
        store.tiles.append(tuple(tuple(3 if c == '#' else 0 for c in row) for row in rows))
        constants[f'TILE_{name.upper()}'] = len(store.tiles) - 1
    assert len(store.tiles) <= MAX_TILES, len(store.tiles)

    def colours(names):
        return [b for name in names for b in rgb(name).to_bytes(2, 'little')]

    return {
        'gfx_radio_tiles': store.packed(),
        'gfx_radio_map': tiles,
        'gfx_radio_attrs': attributes,
        'gfx_radio_palettes': [b for p in PALETTES for b in colours(p)],
        'gfx_cloth_pulse': colours(CLOTH_PULSE),
        'gfx_eye': eyes,
        'gfx_knob': knobs,
    }, dict(constants, RADIO_TILE_BYTES=16 * len(store.tiles), STATION_X=STATION_X,
            STATION_GAP=STATION_GAP, EYE_FRAMES=EYE_FRAMES)
