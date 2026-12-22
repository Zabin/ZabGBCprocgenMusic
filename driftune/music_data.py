"""The musical vocabulary: everything the composer draws from, in human-readable form.

This is the file to edit to change how Driftune sounds. Tables are written the way a musician
would jot them down (strings of 16 sixteenth-notes, chord degrees, scale spellings); the
functions at the bottom pack them into the bytes that src/*.asm reads.

Pitches are *scale degrees*, never semitones: 0 is the tonic of the lowest octave, 7 the tonic an
octave up. The player turns degrees into frequencies as each note sounds, which is why scale and
octave changes are heard immediately.
"""
import math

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
# Four banks of eight one-bar rhythms. Digits are density levels, '-' ends the note (a rest).
RHYTHMS = [
    # 0: driving
    '0.1.0.1.0.1.0...', '0..1..0.1...0.1.', '0.2.1.0.0...1.-.', '0..20.1.0..20.1.',
    '0...0.1.0.1.1.2.', '0.1.1...0.1.1...', '0.220.1.0.220.1.', '0..1..1.0..1..-.',
    # 1: lyrical
    '0.......1.......', '0.....1.0...-...', '0...1...0.....-.', '0.......0...1.2.',
    '0..1....0.......', '0.....1.2.1.....', '0...-...0...1...', '0.1.0.......-...',
    # 2: syncopated
    '0..1..1...0..1..', '0.1..0..1.0...-.', '-...0..1..0..1..', '0..1.0....1.0...',
    '0...2.0..1..0...', '0.-.0..1.-1.0...', '0..0..1.0..0..-.', '0.2.0.-...1.0...',
    # 3: riffs
    '0.1.2.0.1.2.0.1.', '0..1..0..1..0.1.', '0.0.-.0.0.-.1.2.', '0.....0.1.....2.',
    '0.1.3.1.0.1.3.1.', '0..2..1..2..0...', '0...-...1.1.0...', '0.-.0.-.0.-.1.1.',
]
# Phrase endings: four half cadences (bar 4), then four full ones that follow the turnaround's
# mid-bar chord change (bar 8). All of them breathe before the next phrase.
CADENCES = [
    '0.1.0.......-...', '0...0.....-.....', '0..1..0.....-...', '0.......-.......',
    '0...1...0.....-.', '0.1.0.1.0.....-.', '0.......0...-...', '0..1..1.0....-..',
]
# Melodic shapes: degree offsets from the phrase's anchor, one per eighth note.
CONTOURS = [
    [0, 1, 2, 1, 2, 3, 2, 1], [0, 2, 4, 2, 3, 1, 2, 0], [0, 0, 1, 2, 4, 3, 2, 1],
    [4, 3, 2, 1, 2, 1, 0, -1], [0, -1, 0, 2, 1, 0, -1, -3], [2, 1, 0, 1, 2, 4, 3, 2],
    [0, 4, 3, 2, 1, 2, 1, 0], [0, 2, 1, 3, 2, 4, 3, 2], [0, 0, 0, 1, 0, -1, 0, 2],
    [3, 2, 3, 4, 2, 1, 0, 1], [0, 1, 0, -2, -1, 0, 1, 2], [0, 3, 2, 3, 1, 2, 0, -1],
    [4, 4, 3, 2, 0, 1, 2, 2], [0, -3, -1, 0, 2, 1, 0, 0], [2, 4, 3, 1, 0, 2, 1, -1],
    [0, 1, 3, 4, 5, 4, 2, 1],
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
PAD, ARP, STAB, ECHO, COUNTER = range(5)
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
# theme 0/1; density is added to the listener's own setting while the section plays (their
# setting is never overwritten); chorus selects the second bass/drum/harmony pattern.
SECTIONS = [
    dict(name='INTRO', bars=4, theme=0, density=-1, voices=HARM | BASS | DRUMS, chorus=0, lift=0),
    dict(name='VERSE', bars=8, theme=0, density=0, voices=15, chorus=0, lift=0),
    dict(name='CHORUS', bars=8, theme=1, density=1, voices=15, chorus=1, lift=2),
    dict(name='VERSE', bars=8, theme=0, density=0, voices=15, chorus=0, lift=0),
    dict(name='BREAK', bars=4, theme=0, density=-2, voices=LEAD | HARM | BASS, chorus=0, lift=0),
    dict(name='CHORUS', bars=8, theme=1, density=2, voices=15, chorus=1, lift=2),
    dict(name='OUTRO', bars=4, theme=0, density=-2, voices=LEAD | HARM | BASS, chorus=0, lift=0),
]
FIRST_REROLL_SECTION = 1    # Select skips the intro: new melody straight away
MUTATE_SECTION = 3          # the second verse varies the first

# ── Styles ────────────────────────────────────────────────────────────────────
# bass: R F T O = root, fifth, third, octave, A = step towards the next chord's root; lower case
#   is density level 1; 1 5 8 = root, fifth, octave at level 2; '-' ends the note.
# drums: K kick, S snare, H closed hat, O open hat; the row beneath gives the lowest effective
#   density (0-7) at which each hit plays.
# harmony: pulse B's role in (verse, chorus).  swing: timer ticks (of 12) the off-beat arrives late.
# lead: (envelope, attack duty, sustain duty, vibrato depth).  decay: frames per bass volume step.
STYLES = [
    dict(name='SYNTHWAVE', tempo=3, scale='MINOR', density=4, harmony=(ARP, STAB),
         harmony_rhythm=(1, 3), rhythm=0, wave=1, swing=0, decay=9, pan=0xFF,
         lead=(0xB6, 1, 2, 2),
         bass=['R.r1R.r1R.r1R.o.', 'R.o1r.o1R.o1r.o1'],
         drums=[('KHHHSHHHKHHHSHHO', '0636163606361635'),
                ('KHHHSHHKKHKHSHHO', '0536153405361534')]),
    dict(name='CHIP HERO', tempo=5, scale='MAJOR', density=4, harmony=(ECHO, COUNTER),
         harmony_rhythm=(0, 0), rhythm=0, wave=0, swing=0, decay=7, pan=0xDF,
         lead=(0xB5, 0, 2, 2),
         bass=['R...f...R...f.a.', 'R.r.o.r.R.r.F.a.'],
         drums=[('K.H.S.H.K.K.S.H.', '0.2.1.2.0.3.1.2.'),
                ('KHHHS.H.K.KHS.HH', '05251.2.0.251.26')]),
    dict(name='LOFI TAPE', tempo=1, scale='DORIAN', density=3, harmony=(PAD, STAB),
         harmony_rhythm=(0, 5), rhythm=1, wave=2, swing=3, decay=16, pan=0xFF,
         lead=(0xA7, 2, 2, 1),
         bass=['R.....r.F...-.a.', 'R..r..F...R.-.a.'],
         drums=[('K.H.S.HK..K.S.H.', '0.3.1.35..2.1.3.'),
                ('K.HHS.HK.HK.S.HO', '0.361.34.62.1.35')]),
    dict(name='TECHNO', tempo=5, scale='PHRYGIAN', density=5, harmony=(STAB, ARP),
         harmony_rhythm=(4, 2), rhythm=3, wave=3, swing=0, decay=5, pan=0xFF,
         lead=(0xA3, 0, 1, 0),
         bass=['-.R1-.R1-.R1-.O1', 'R.1r-.R1R.1r-.O1'],
         drums=[('K.OHK.OHK.OHK.OH', '0.260.260.260.26'),
                ('KHOHSHOHKHOHSHOS', '0524151605241515')]),
    dict(name='AMBIENT', tempo=0, scale='LYDIAN', density=1, harmony=(PAD, ARP),
         harmony_rhythm=(0, 0), rhythm=1, wave=2, swing=0, decay=40, pan=0xFF,
         lead=(0xA7, 2, 2, 2),
         bass=['R...............', 'R.......f.......'],
         drums=[('K...H...H...H.H.', '4...3...5...3.6.'),
                ('K...H...S...H.H.', '3...3...4...3.5.')]),
    dict(name='BREAKBEAT', tempo=6, scale='DORIAN', density=5, harmony=(PAD, ECHO),
         harmony_rhythm=(0, 0), rhythm=2, wave=1, swing=0, decay=12, pan=0xDF,
         lead=(0xA5, 1, 2, 2),
         bass=['R.....R...F.....', 'R..r..O...F..r.a'],
         drums=[('K.K.S..SHSKKS..S', '0.1.0..434351..6'),
                ('KHKHSHHSHSKKSHOS', '0605053433512536')]),
    dict(name='HOLIDAY', tempo=4, scale='PENTATONIC', density=3, harmony=(COUNTER, ARP),
         harmony_rhythm=(0, 0), rhythm=0, wave=0, swing=2, decay=8, pan=0xFF,
         lead=(0xA3, 2, 1, 0),
         bass=['R...F...R...F...', 'R...f...O...f.a.'],
         drums=[('K.H.S.H.K.H.S.H.', '0.1.1.1.0.1.1.1.'),
                ('KHH.S.H.K.HHS.H.', '051.1.1.0.151.1.')]),
    dict(name='BOSSA', tempo=4, scale='MIXOLYDIAN', density=4, harmony=(STAB, COUNTER),
         harmony_rhythm=(7, 0), rhythm=2, wave=2, swing=0, decay=14, pan=0xFF,
         lead=(0x95, 2, 2, 2),
         bass=['R.....f.F.....r.', 'R..-..f.F..-..a.'],
         drums=[('KHHSHHKHKHSHHSKH', '0641461516146316'),
                ('KHHSHHKHKHSHHSKO', '0531351405135315')]),
]
# Drum fills replace the second half of a section's last bar.
FILLS = ['S.S.SSSS', 'K.S.K.SS', 'S..S..S.', 'HHSSKSSO']
FILL_DENSITY = 2

# (envelope, then one noise-frequency byte per frame for the first four frames)
DRUM_SOUNDS = {
    'K': (0xC1, [0x33, 0x55, 0x65, 0x74]),
    'S': (0x92, [0x24, 0x42, 0x41, 0x41]),
    'H': (0x41, [0x10, 0x10, 0x10, 0x10]),
    'O': (0x53, [0x11, 0x10, 0x10, 0x10]),
}
DRUM_ORDER = 'KSHO'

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


def pack_drums(hits, thresholds):
    assert len(hits) == len(thresholds), (hits, thresholds)
    out = []
    for hit, threshold in zip(hits, thresholds):
        assert (hit == '.') == (threshold == '.'), (hits, thresholds)
        out.append(0 if hit == '.' else int(threshold) << 4 | DRUM_ORDER.index(hit) + 1)
    return out


def pack_form(text):
    codes = {'a': 0, 'b': 1, 'h': 2, 'f': 3, 'A': 4, 'B': 5}
    return [codes[c] for c in text]


def degree_semitones(scale):
    """Semitone offsets for degrees 0-31."""
    row = scale['semitones']
    return [row[d % 7] + 12 * (d // 7) for d in range(32)]


def waveforms():
    """Four 32-sample bass timbres, built from harmonics so they survive a tiny speaker."""
    recipes = [
        {1: 1, 3: -1 / 9, 5: 1 / 25, 2: .25},             # rounded triangle
        {n: 1 / n for n in range(1, 7)},                  # mellow saw
        {1: 1, 2: .45, 3: .12},                           # soft organ
        {1: 1, 2: .3, 3: 1 / 3, 5: 1 / 5, 7: 1 / 7},      # hollow square
    ]
    out = []
    for recipe in recipes:
        wave = [sum(a * math.sin(2 * math.pi * n * (i + .5) / 32) for n, a in recipe.items())
                for i in range(32)]
        lo, hi = min(wave), max(wave)
        nibbles = [round((v - lo) / (hi - lo) * 15) for v in wave]
        out += [nibbles[i] << 4 | nibbles[i + 1] for i in range(0, 32, 2)]
    return out


def flat(rows):
    return [v for row in rows for v in row]


def pack_style(s):
    """The 16-byte style record; the field order is mirrored by st_* in src/ram.asm."""
    env, attack, sustain, vibrato = s['lead']
    scale = [sc['name'] for sc in SCALES].index(s['scale'])
    return [s['tempo'], scale, s['density'], *s['harmony'], *s['harmony_rhythm'],
            s['rhythm'], s['wave'], s['swing'], s['decay'], s['pan'],
            env, attack << 6, sustain << 6, vibrato]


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
        'tbl_rhythms': flat(map(pack_rhythm, RHYTHMS)),
        'tbl_cadences': flat(map(pack_rhythm, CADENCES)),
        'tbl_contours': flat(CONTOURS),
        'tbl_forms': flat(map(pack_form, FORMS)),
        'tbl_arcs': flat(ARCS),
        'tbl_harmony_voices': flat((e, a << 6, s << 6, v) for e, a, s, v in HARMONY_VOICES),
        'tbl_harmony_rhythms': flat(map(pack_rhythm, HARMONY_RHYTHMS)),
        'tbl_arp_figures': flat([CHORD_TONE_DEGREES[t] for t in f] for f in ARP_FIGURES),
        'tbl_sections': flat((s['bars'], s['theme'], s['density'], s['voices'], s['chorus'],
                              s['lift'], 0, 0) for s in SECTIONS),
        'tbl_styles': flat(map(pack_style, STYLES)),
        'tbl_bass': flat(pack_bass(b) for s in STYLES for b in s['bass']),
        'tbl_drums': flat(pack_drums(*d) for s in STYLES for d in s['drums']),
        'tbl_fills': flat(pack_drums(f, ''.join('.' if c == '.' else str(FILL_DENSITY)
                                                for c in f)) for f in FILLS),
        'tbl_drum_sounds': flat((DRUM_SOUNDS[d][0], *DRUM_SOUNDS[d][1], 0, 0, 0)
                                for d in DRUM_ORDER),
        'tbl_waves': waveforms(),
        'tbl_octave_lead': LEAD_OCTAVE_SHIFT,
        'tbl_octave_harm': HARMONY_OCTAVE_SHIFT,
        'tbl_octave_bass': BASS_OCTAVE_SHIFT,
    }


def text_tables():
    """Fixed-width names for the settings panel."""
    return {
        'txt_styles': (11, [s['name'] for s in STYLES]),
        'txt_scales': (11, [s['name'] for s in SCALES]),
        'txt_sections': (6, [s['name'] for s in SECTIONS]),
        'txt_keys': (2, KEY_NAMES),
        'txt_bpm': (3, [f'{b:3d}' for b in TEMPO_BPM]),
        'txt_octaves': (3, [' -1', '  0', ' +1', ' +2']),
    }
