"""The musical vocabulary shared by every style, and the packing of all music into ROM tables.

What makes one style different from another is in styles.py; scales, cadences, phrase plans, song
structures and sounds are here. Tables are written the way a musician would jot them down (strings
of 16 sixteenth-notes, chord degrees, scale spellings); the functions at the bottom pack them into
the bytes that src/*.asm reads.

Pitches are *scale degrees*, never semitones: 0 is the tonic of the lowest octave, 7 the tonic an
octave up. The player turns degrees into frequencies as each note sounds, which is why scale and
octave changes are heard immediately.
"""
import math

from .drummers import DRUMMERS
from .styles import (ARP, COUNTER, DRUM_ORDER, ECHO, KITS, PAD, STAB, STYLES)

# ── Grid strings ──────────────────────────────────────────────────────────────
# One character per sixteenth. Every note carries a density level: a level-N note is played only
# while the density tier (effective density // 2) is at least N. Level 0 is the skeleton of the
# phrase and always sounds; higher levels are ornaments that fill in as density rises.
OFF = 0x3F
STEPS = 16

# ── Tempo ─────────────────────────────────────────────────────────────────────
TEMPO_BPM = [60, 75, 90, 105, 120, 140, 160, 180]
TICKS_PER_STEP = 12         # 48 timer interrupts per quarter note
TIMER_HZ = 8192             # the 4096 Hz setting, at double CPU speed


def tempo_tma():
    """Timer reload values. The step clock is the hardware timer, so tempo is steady."""
    return [256 - round(TIMER_HZ / (bpm / 60 * 4 * TICKS_PER_STEP)) for bpm in TEMPO_BPM]


# ── Scales ────────────────────────────────────────────────────────────────────
# Ordered so neighbouring presses of A contrast (bright, dark, bright, ...).
# snap: per-degree nudge applied to passing melody notes; it is what makes PENTATONIC pentatonic
# while its harmony still has seven degrees to build triads from.
# progressions: eight four-bar loops chosen to show off what is characteristic about the mode
# (II in Lydian, bVII in Mixolydian, bII in Phrygian, major V in harmonic minor) and to avoid its
# diminished triad.
# turnaround: the two half-bar chords that close a section and lead back to the tonic.
SCALES = [
    dict(name='MAJOR', semitones=[0, 2, 4, 5, 7, 9, 11], turnaround=[3, 4], progressions=[
        [0, 4, 5, 3], [0, 5, 3, 4], [0, 3, 0, 4], [5, 3, 0, 4],
        [0, 2, 3, 4], [0, 3, 5, 4], [3, 4, 2, 5], [0, 1, 3, 4]]),
    dict(name='DORIAN', semitones=[0, 2, 3, 5, 7, 9, 10], turnaround=[3, 6], progressions=[
        [0, 3, 0, 3], [0, 3, 6, 0], [0, 1, 3, 0], [0, 6, 3, 0],
        [0, 2, 3, 1], [0, 3, 0, 4], [0, 6, 0, 3], [0, 4, 3, 6]]),
    dict(name='LYDIAN', semitones=[0, 2, 4, 6, 7, 9, 11], turnaround=[1, 4], progressions=[
        [0, 1, 0, 1], [0, 1, 4, 0], [0, 4, 1, 0], [0, 1, 5, 4],
        [5, 1, 0, 4], [0, 6, 1, 0], [0, 2, 1, 0], [0, 4, 5, 1]]),
    dict(name='MINOR', semitones=[0, 2, 3, 5, 7, 8, 10], turnaround=[5, 6], progressions=[
        [0, 5, 2, 6], [0, 3, 5, 6], [0, 6, 5, 6], [0, 5, 3, 4],
        [0, 2, 6, 3], [0, 3, 0, 4], [5, 6, 0, 0], [0, 6, 5, 4]]),
    dict(name='PENTATONIC', semitones=[0, 2, 4, 5, 7, 9, 11], turnaround=[3, 4],
         snap=[0, 0, 0, -1, 0, 0, -1], progressions=[
        [0, 5, 3, 4], [0, 3, 0, 4], [0, 4, 5, 3], [0, 0, 3, 4],
        [0, 5, 0, 4], [5, 3, 0, 4], [0, 3, 5, 4], [0, 1, 3, 4]]),
    dict(name='HARM MINOR', semitones=[0, 2, 3, 5, 7, 8, 11], turnaround=[3, 4], progressions=[
        [0, 3, 4, 0], [0, 5, 3, 4], [0, 3, 0, 4], [0, 5, 4, 0],
        [0, 4, 0, 4], [5, 3, 4, 0], [0, 3, 5, 4], [0, 0, 3, 4]]),
    dict(name='MIXOLYDIAN', semitones=[0, 2, 4, 5, 7, 9, 10], turnaround=[3, 6], progressions=[
        [0, 6, 3, 0], [0, 3, 6, 3], [0, 6, 0, 3], [0, 4, 3, 0],
        [0, 6, 5, 6], [0, 1, 6, 0], [0, 5, 3, 6], [0, 3, 0, 6]]),
    dict(name='PHRYGIAN', semitones=[0, 1, 3, 5, 7, 8, 10], turnaround=[6, 1], progressions=[
        [0, 1, 0, 1], [0, 1, 2, 1], [0, 6, 1, 0], [0, 5, 1, 0],
        [0, 3, 1, 0], [0, 2, 1, 0], [5, 6, 0, 1], [0, 1, 6, 0]]),
]

# ── Melody ────────────────────────────────────────────────────────────────────
# Phrase endings: four half cadences (bar 4), then four full ones that follow the turnaround's
# mid-bar chord change (bar 8). All of them breathe before the next phrase.
CADENCES = [
    '0.1.0.......-...', '0...0.....-.....', '0..1..0.....-...', '0.......-.......',
    '0...1...0.....-.', '0.1.0.1.0.....-.', '0.......0...-...', '0..1..1.0....-..',
]
# Eight-bar phrase plans. a/b are the theme's two motifs, A/B their varied restatements (second
# half borrows the other motif's contour), h/f the half and full cadences.
FORMS = ['aabhaabf', 'abahabAf', 'aAbhbBaf', 'abAhbaBf']
# How the phrase's anchor climbs and falls across its eight bars, in degrees.
ARCS = [
    [0, 0, 1, 0, 0, 1, 2, 0], [0, 1, 2, 1, 2, 3, 1, 0],
    [2, 1, 0, 0, 2, 3, 1, 0], [0, 2, 1, 0, 1, 2, 3, 1],
]

# ── Accompaniment ─────────────────────────────────────────────────────────────
# (envelope, attack duty, sustain duty, vibrato depth) of pulse B in each role
HARMONY_VOICES = [
    (0x50, 1, 2, 1),    # PAD      soft, sustained
    (0x72, 1, 1, 0),    # ARP      plucked broken chord
    (0x81, 2, 1, 0),    # STAB     short off-beat chord
    (0x45, 0, 1, 0),    # ECHO     quiet delayed lead
    (0x75, 2, 2, 1),    # COUNTER  line in thirds below the lead
]
# Rhythms for ARP and STAB.
HARMONY_RHYTHMS = [
    '0.1.0.1.0.1.0.1.', '0213021302130213', '0.11.0.10.11.0.1', '..0...0...0...0.',
    '..0..1....0..1..', '...0..1....0..1.', '....0.......0.2.', '0..0..0...0..0..',
    '0..0..0...0.0...', '....0.......0...', '..0-..0-1-..0-1-', '0-...0-...0-..1.',
    '0...0.1.0...0.1.', '0..0..0..0..0...', '0.....0.....0...', '..0...01..0...01',
]
# Arpeggio figures over chord tones: 0 1 2 = root third fifth, 3 4 5 the same an octave up.
ARP_FIGURES = [
    [0, 1, 2, 3, 2, 1, 0, 1], [0, 2, 1, 2, 3, 2, 1, 2], [0, 1, 2, 1, 3, 1, 2, 1],
    [3, 2, 1, 0, 1, 2, 3, 2], [0, 2, 3, 2, 4, 3, 2, 1], [0, 0, 2, 2, 1, 1, 3, 2],
    [2, 1, 0, 2, 1, 0, 2, 3], [0, 3, 1, 3, 2, 3, 1, 3],
]
CHORD_TONE_DEGREES = [0, 2, 4, 7, 9, 11]

# ── Song form ─────────────────────────────────────────────────────────────────
LEAD, HARM, BASS, DRUMS = 1, 2, 4, 8
BAND, NO_LEAD, NO_DRUMS = 15, HARM | BASS | DRUMS, LEAD | HARM | BASS
# What a section does by default. theme 0/1; density is added to the listener's own setting while
# the section plays (their setting is never overwritten); chorus selects the chorus bank of bass,
# drums and harmony; lift raises the melody by scale steps.
SECTION_TYPES = {
    'INTRO': dict(theme=0, density=-1, voices=NO_LEAD, chorus=0, lift=0),
    'VERSE': dict(theme=0, density=0, voices=BAND, chorus=0, lift=0),
    'CHORUS': dict(theme=1, density=1, voices=BAND, chorus=1, lift=2),
    'BREAK': dict(theme=0, density=-2, voices=NO_DRUMS, chorus=0, lift=0),
    'BRIDGE': dict(theme=1, density=-1, voices=BAND, chorus=0, lift=1),
    'BUILD': dict(theme=1, density=1, voices=NO_LEAD, chorus=0, lift=0),    # drums from BUILD_UP
    'DROP': dict(theme=1, density=2, voices=BAND, chorus=1, lift=2),
    'SPACE': dict(theme=0, density=-1, voices=BASS | DRUMS | HARM, chorus=0, lift=0),
    'OUTRO': dict(theme=0, density=-2, voices=NO_DRUMS, chorus=0, lift=0),
}
# The four structures, in the order styles.SONG, CLUB, TUNE, DRIFT. A '*' marks a later verse that
# answers its opening differently from the first (the theme's second motif is redrawn).
FORMS_OF_SONG = [
    [('INTRO', 4), ('VERSE', 8), ('CHORUS', 8), ('VERSE*', 8), ('BREAK', 4), ('CHORUS', 8),
     ('OUTRO', 4)],
    [('INTRO', 4), ('VERSE', 8), ('BUILD', 4), ('DROP', 8), ('BREAK', 4), ('VERSE*', 8),
     ('BUILD', 4), ('DROP', 8), ('OUTRO', 4)],
    [('INTRO', 4), ('VERSE', 8), ('VERSE*', 8), ('BRIDGE', 8), ('CHORUS', 8), ('VERSE', 8)],
    [('INTRO', 4), ('VERSE', 8), ('SPACE', 4), ('CHORUS', 8), ('BREAK', 4), ('VERSE*', 8),
     ('OUTRO', 4)],
]
F_MUTATE, F_BUILD, F_LAST = 1, 2, 4


def _sections():
    """All structures laid end to end, each section knowing which one follows it."""
    out = []
    for form in FORMS_OF_SONG:
        first = len(out)
        for i, (name, bars) in enumerate(form):
            kind = name.rstrip('*')
            last = i == len(form) - 1
            flags = F_MUTATE * name.endswith('*') | F_BUILD * (kind == 'BUILD') | F_LAST * last
            out.append(dict(SECTION_TYPES[kind], name=kind, bars=bars, flags=flags,
                            next=None if last else first + i + 1))
    return out


SECTIONS = _sections()
FORM_STARTS = [sum(map(len, FORMS_OF_SONG[:i])) for i in range(len(FORMS_OF_SONG))]
assert len(SECTIONS) <= 32, 'the ROM indexes section records with one byte'
assert all(form[1][0] == 'VERSE' for form in FORMS_OF_SONG), 'Select starts at the second section'

# Drums for the four bars of a BUILD: a roll that keeps doubling.
BUILD_UP = ['K...S...K...S...', 'K.S.S.S.K.S.S.S.', 'S.S.S.S.S.S.S.S.', 'SSSSSSSSSSSSSSSS']

# ── Tuning ────────────────────────────────────────────────────────────────────
LOWEST_MIDI = 31            # note index 0 is G1; the song's key (0-11) is added on top
KEY_NAMES = ['G ', 'G#', 'A ', 'A#', 'B ', 'C ', 'C#', 'D ', 'D#', 'E ', 'F ', 'F#']
NOTE_COUNT = 96
LEAD_OCTAVE_SHIFT = [-12, 0, 12, 24]
HARMONY_OCTAVE_SHIFT = [-12, 0, 12, 12]
BASS_OCTAVE_SHIFT = [0, 0, 0, 12]


def note_hz(index):
    return 440 * 2 ** ((index + LOWEST_MIDI - 69) / 12)


def pulse_period(index):
    """11-bit period of a pulse channel; the wave channel sounds an octave lower for the same one."""
    return max(0, round(2048 - 131072 / note_hz(index)))


# Bass timbres: strength of each harmonic.
WAVES = {
    'TRIANGLE': {1: 1, 3: -1 / 9, 5: 1 / 25, 2: .25},
    'SAW': {n: 1 / n for n in range(1, 7)},
    'ORGAN': {1: 1, 2: .45, 3: .12},
    'SQUARE': {1: 1, 2: .3, 3: 1 / 3, 5: 1 / 5, 7: 1 / 7},
    'SUB': {1: 1, 2: .2},
    'PLUCK': {1: 1, 2: .7, 3: .5, 4: .45, 6: .3, 8: .2},
    'REED': {1: .8, 2: .6, 3: .7, 4: .3, 5: .4, 6: .2},
}

# ── Packing ───────────────────────────────────────────────────────────────────
def pack_rhythm(text):
    """'0'-'3' -> level in bits 7-6 with a non-zero low part; '-' -> OFF; '.' -> 0."""
    assert len(text) == STEPS, text
    return [0 if c == '.' else OFF if c == '-' else int(c) << 6 | 1 for c in text]


BASS_TOKENS = {'R': 1, 'F': 2, 'T': 3, 'O': 4, 'A': 5}
BASS_LEVEL_2 = {'1': 1, '5': 2, '8': 4}


def pack_bass(text):
    assert len(text) == STEPS, text
    out = []
    for c in text:
        if c in '.-':
            out.append(OFF if c == '-' else 0)
        elif c in BASS_LEVEL_2:
            out.append(2 << 6 | BASS_LEVEL_2[c])
        else:
            out.append((0 if c.isupper() else 1) << 6 | BASS_TOKENS[c.upper()])
    return out


def drum_threshold(hit, step):
    """The lowest effective density at which a hit plays. Hits on the beat come first, then the
    eighths between, then the sixteenths, then ghost notes."""
    place = 0 if step % 4 == 0 else 1 if step % 2 == 0 else 2
    if hit == 'H':
        return (3, 2, 5)[place]
    return {'O': 3, 'h': 6, 'o': 5}.get(hit, (0, 1, 3)[place] if hit.isupper() else 4)


def pack_drums(hits, shift=0, threshold=None):
    """'.' -> 0, otherwise threshold in bits 6-4 and the sound, 1-7, in bits 2-0."""
    assert len(hits) in (STEPS, STEPS // 2), hits
    return [0 if c == '.' else
            min(7, (drum_threshold(c, i) if threshold is None else threshold) + shift) << 4
            | DRUM_ORDER.index(c.upper()) + 1 for i, c in enumerate(hits)]


SOFT = 8                    # bit 3 of a drum byte: play it at half volume


def pack_performance(bars, shift=0):
    """Four bars from drummers.py. Lower case is a softer stroke. Most of it sounds from density 3 up,
    because the ghost notes are what make it a performance."""
    out = []
    for bar in bars:
        assert len(bar) == STEPS, bar
        for i, c in enumerate(bar):
            place = 0 if i % 4 == 0 else 1 if i % 2 == 0 else 2
            threshold = place + 2 * (c in 'HO') if c.isupper() else 4 if c in 'ho' else 3
            out.append(0 if c == '.' else min(7, threshold + shift) << 4 | SOFT * c.islower()
                       | DRUM_ORDER.index(c.upper()) + 1)
    return out


def performances(style):
    """A style's four live performances. Where no drummer in the dataset plays that way, its own verse
    patterns stand in."""
    shift = style.get('drum_shift', 0)
    if style['name'] in DRUMMERS:
        return flat(pack_performance(bars, shift) for _, _, bars in DRUMMERS[style['name']])
    return flat(pack_drums(d, shift) * 4 for d in style['drums'][0])


def pack_form(text):
    codes = {'a': 0, 'b': 1, 'h': 2, 'f': 3, 'A': 4, 'B': 5}
    return [codes[c] for c in text]


def degree_semitones(scale):
    """Semitone offsets for degrees 0-31."""
    row = scale['semitones']
    return [row[d % 7] + 12 * (d // 7) for d in range(32)]


def waveforms():
    """32-sample bass timbres, built from harmonics so they survive a tiny speaker."""
    out = []
    for recipe in WAVES.values():
        wave = [sum(a * math.sin(2 * math.pi * n * (i + .5) / 32) for n, a in recipe.items())
                for i in range(32)]
        lo, hi = min(wave), max(wave)
        nibbles = [round((v - lo) / (hi - lo) * 15) for v in wave]
        out += [nibbles[i] << 4 | nibbles[i + 1] for i in range(0, 32, 2)]
    return out


def flat(rows):
    return [v for row in rows for v in row]


def pack_kit(kit):
    """Eight bytes per drum: envelope, four frames of noise frequency, colour, two spare."""
    return flat((*kit[d], 0, 0) for d in DRUM_ORDER)


STYLE_STRIDE = 32


def pack_style(s):
    """The style record; the field order is mirrored by st_* in src/ram.asm."""
    env, attack, sustain, vibrato = s['lead']
    scale = [sc['name'] for sc in SCALES].index(s['scale'])
    record = [s['tempo'], scale, s['density'], *s['harmony'], *flat(s['harmony_rhythm']),
              list(WAVES).index(s['wave']), list(KITS).index(s['kit']), s['swing'], s['decay'],
              s['pan'], env, attack << 6, sustain << 6, vibrato,
              *(FORM_STARTS[f] for f in s['forms'])]
    return record + [0] * (STYLE_STRIDE - len(record))


def tables():
    """Every table the ROM needs, by label."""
    periods = [pulse_period(i) for i in range(NOTE_COUNT)]
    return {
        'tbl_tempo_tma': tempo_tma(),
        'tbl_period_lo': [p & 0xFF for p in periods],
        'tbl_period_hi': [p >> 8 for p in periods],
        'tbl_scale_semis': flat(degree_semitones(s) for s in SCALES),
        'tbl_scale_snap': flat(s.get('snap', [0] * 7) + [0] for s in SCALES),
        'tbl_progressions': flat(flat(s['progressions']) for s in SCALES),
        'tbl_turnaround': flat(s['turnaround'] for s in SCALES),
        'tbl_style_chords': flat(flat(s['chords']) for s in STYLES),
        'tbl_rhythms': flat(pack_rhythm(r) for s in STYLES for r in s['rhythms']),
        'tbl_cadences': flat(map(pack_rhythm, CADENCES)),
        'tbl_contours': flat(flat(s['contours']) for s in STYLES),
        'tbl_forms': flat(map(pack_form, FORMS)),
        'tbl_arcs': flat(ARCS),
        'tbl_harmony_voices': flat((e, a << 6, s << 6, v) for e, a, s, v in HARMONY_VOICES),
        'tbl_harmony_rhythms': flat(map(pack_rhythm, HARMONY_RHYTHMS)),
        'tbl_arp_figures': flat([CHORD_TONE_DEGREES[t] for t in f] for f in ARP_FIGURES),
        'tbl_sections': flat((s['bars'], s['theme'], s['density'], s['voices'], s['chorus'],
                              s['lift'], s['flags'], s['next'] or 0) for s in SECTIONS),
        'tbl_styles': flat(map(pack_style, STYLES)),
        'tbl_bass': flat(pack_bass(b) for s in STYLES for part in s['bass'] for b in part),
        'tbl_drums': flat(pack_drums(d, s.get('drum_shift', 0))
                          for s in STYLES for part in s['drums'] for d in part),
        'tbl_drummers': flat(map(performances, STYLES)),
        'tbl_fills': flat(pack_drums(f, s.get('drum_shift', 0), threshold=2)
                          for s in STYLES for f in s['fills']),
        'tbl_build_up': flat(pack_drums(b, threshold=1) for b in BUILD_UP),
        'tbl_kits': flat(map(pack_kit, KITS.values())),
        'tbl_waves': waveforms(),
        'tbl_glass_indents': [(16 - 3 - len(s['name'])) // 2 for s in SCALES],
        'tbl_octave_lead': LEAD_OCTAVE_SHIFT,
        'tbl_octave_harm': HARMONY_OCTAVE_SHIFT,
        'tbl_octave_bass': BASS_OCTAVE_SHIFT,
    }


def text_tables():
    """Fixed-width names for the settings panel and the radio's dial."""
    return {
        'txt_beats': (9, [s['name'] for s in STYLES]),
        'txt_drums': (9, ['MIXED', 'PATTERN', 'LIVE']),
        'txt_radio': (9, ['OFF', 'PICTURE', 'PLAYING']),
        'txt_radio_styles': (16, [s['name'].center(15) for s in STYLES] + ['TUNING...'.center(15)]),
        'txt_radio_beats': (16, [f"+ {s['name']} BEAT".center(16) for s in STYLES] +
                            ['', 'ON THE AIR'.center(16)]),
        'txt_glass_tempo': (16, ['     BPM DENS']),
        'txt_styles': (11, [s['name'] for s in STYLES]),
        'txt_scales': (11, [s['name'] for s in SCALES]),
        'txt_sections': (6, [s['name'] for s in SECTIONS]),
        'txt_keys': (2, KEY_NAMES),
        'txt_bpm': (3, [f'{b:3d}' for b in TEMPO_BPM]),
        'txt_octaves': (3, [' -1', '  0', ' +1', ' +2']),
    }
