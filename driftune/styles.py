"""The twelve styles: grooves, melodic habits, chord loops, drum kits. Edit this to change a genre.

Notation, one character per sixteenth note:

  drums     K kick, S snare, H closed hat, O open hat, R rim, T tom, C crash. Capitals are the
            groove itself; lower case are ghost notes that appear as density rises. There is one
            noise channel, so where a drummer would play two things at once the louder one is here.
  bass      R F T O = root, fifth, third, octave; A = a step towards the next chord's root. Lower
            case needs density 2, and 1 5 8 (root, fifth, octave) density 4. '-' ends the note.
  rhythms   digits are density levels: a level-N note needs density 2N. '-' ends the note.
  contours  the melody's shape: scale steps above the phrase's anchor, one per eighth note.
  chords    four-bar loops of scale degrees (0 = I), used while the style's own scale is on.

Every style has four verse and four chorus patterns for both bass and drums, and eight each of
rhythms, contours and chord loops. A song draws from them; Select draws again.

Drum patterns marked with a file name are transcribed from the Groove MIDI Dataset (Google LLC,
CC BY 4.0), reduced to one voice. Whole performances by the same drummers are in
drummers.py. See docs/CREDITS.md.
"""

PAD, ARP, STAB, ECHO, COUNTER = range(5)

# Song structures, by index into music_data.FORMS_OF_SONG
SONG, CLUB, TUNE, DRIFT = range(4)

# ── Drum kits ─────────────────────────────────────────────────────────────────
# (envelope, noise frequency for each of the first four frames, colour in the drum lane).
# The envelope's high digit is loudness and its low digit how slowly it fades (1 = fastest).
# Bit 3 of a frequency makes the noise metallic. Colours: 1 kick, 2 snare, 3 cymbal.
DRUM_ORDER = 'KSHORTC'
KITS = {
    'STUDIO': dict(
        K=(0xC1, 0x33, 0x55, 0x65, 0x74, 1), S=(0x92, 0x24, 0x42, 0x41, 0x41, 2),
        H=(0x41, 0x10, 0x10, 0x10, 0x10, 3), O=(0x53, 0x11, 0x10, 0x10, 0x10, 3),
        R=(0x71, 0x2A, 0x29, 0x29, 0x29, 2), T=(0xA2, 0x44, 0x46, 0x54, 0x55, 1),
        C=(0xA5, 0x55, 0x22, 0x21, 0x21, 3)),
    'MACHINE': dict(                                    # long kick, clap-like snare, ticking hats
        K=(0xD2, 0x43, 0x64, 0x74, 0x75, 1), S=(0x92, 0x31, 0x33, 0x31, 0x32, 2),
        H=(0x41, 0x00, 0x00, 0x00, 0x00, 3), O=(0x62, 0x01, 0x01, 0x01, 0x01, 3),
        R=(0x71, 0x1A, 0x19, 0x19, 0x19, 2), T=(0xA2, 0x3C, 0x4C, 0x5C, 0x5D, 1),
        C=(0xA5, 0x64, 0x11, 0x11, 0x11, 3)),
    'DUSTY': dict(                                      # quiet, dull, close
        K=(0xA1, 0x44, 0x65, 0x74, 0x75, 1), S=(0x72, 0x43, 0x44, 0x43, 0x43, 2),
        H=(0x31, 0x21, 0x21, 0x21, 0x21, 3), O=(0x32, 0x21, 0x21, 0x21, 0x21, 3),
        R=(0x51, 0x3A, 0x39, 0x39, 0x39, 2), T=(0x82, 0x55, 0x56, 0x64, 0x65, 1),
        C=(0x65, 0x65, 0x32, 0x31, 0x31, 3)),
    'BREAK': dict(                                      # hard and bright
        K=(0xC1, 0x32, 0x54, 0x65, 0x74, 1), S=(0xA2, 0x23, 0x32, 0x31, 0x31, 2),
        H=(0x51, 0x11, 0x10, 0x10, 0x10, 3), O=(0x63, 0x12, 0x11, 0x11, 0x11, 3),
        R=(0x71, 0x2A, 0x29, 0x29, 0x29, 2), T=(0xB2, 0x43, 0x45, 0x53, 0x54, 1),
        C=(0xA5, 0x54, 0x21, 0x20, 0x20, 3)),
    'SLEIGH': dict(                                     # the hats are bells
        K=(0xB1, 0x44, 0x55, 0x65, 0x74, 1), S=(0x82, 0x23, 0x32, 0x31, 0x31, 2),
        H=(0x52, 0x08, 0x00, 0x08, 0x00, 3), O=(0x64, 0x08, 0x00, 0x08, 0x00, 3),
        R=(0x61, 0x2A, 0x29, 0x29, 0x29, 2), T=(0x92, 0x44, 0x46, 0x54, 0x55, 1),
        C=(0x85, 0x54, 0x08, 0x00, 0x08, 3)),
    'HAND': dict(                                       # soft kick, shaker, rim, skin drum
        K=(0xA1, 0x45, 0x56, 0x66, 0x75, 1), S=(0x72, 0x24, 0x33, 0x32, 0x32, 2),
        H=(0x31, 0x20, 0x10, 0x10, 0x10, 3), O=(0x42, 0x20, 0x11, 0x11, 0x11, 3),
        R=(0x81, 0x2B, 0x2A, 0x29, 0x29, 2), T=(0x92, 0x46, 0x54, 0x55, 0x56, 1),
        C=(0x74, 0x55, 0x22, 0x21, 0x21, 3)),
}

# ── Styles ────────────────────────────────────────────────────────────────────
# harmony: the second pulse voice's role in (verse, chorus).  harmony_rhythm: two choices for each,
#   by index into music_data.HARMONY_RHYTHMS; only ARP and STAB use them.
# swing: timer ticks (of 12) by which the off-beat sixteenth arrives late.
# lead: (envelope, attack duty, sustain duty, vibrato depth).  decay: frames per bass volume step.
# forms: the two song structures it chooses between.  drum_shift: extra density its drums need.
STYLES = [
    dict(name='SYNTHWAVE', tempo=3, scale='MINOR', density=4, harmony=(ARP, STAB),
         harmony_rhythm=((1, 0), (3, 14)), wave='SAW', kit='MACHINE', swing=0, decay=9, pan=0xFF,
         lead=(0xB6, 1, 2, 2), forms=(SONG, CLUB),
         rhythms=['0.....0.....0...', '0.....0...0.1...', '0..0..0.......1.', '0...0...0..0..1.',
                  '0.......0.0.1.0.', '0..0..0..0..0.1.', '0.1.0.....0...-.', '0.....1.0.....-.'],
         contours=[[0, 0, 2, 3, 4, 4, 3, 2], [4, 4, 3, 5, 2, 2, 1, 0], [0, 2, 4, 3, 5, 4, 2, 3],
                   [2, 3, 4, 5, 3, 2, 1, 0], [0, 1, 4, 5, 3, 2, 1, 0], [4, 3, 2, 4, 3, 2, 1, 0],
                   [0, 1, 2, 4, 5, 2, 1, 0], [2, 4, 5, 4, 3, 2, 3, 1]],
         chords=[[0, 5, 2, 6], [5, 6, 0, 0], [0, 2, 5, 6], [0, 6, 5, 6],
                 [5, 2, 6, 0], [0, 3, 5, 6], [0, 0, 5, 6], [0, 5, 3, 6]],
         bass=[['R.r1R.r1R.r1R.o.', 'R.r.R.r.R.r.R.r1', 'R.1.r.1.R.1.r.o.', 'R.r1o.r1R.r1o.a.'],
               ['R.o1r.o1R.o1r.o1', 'R1o1R1o1R1o1F1a1', 'R.r1R.o1F.f1R.a.', 'R1r1R1r1O1r1F1a1']],
         drums=[['KhHhShHhKhHhShHO', 'KhHhShHhKhKhShHO', 'K.H.S.H.K.H.S.HO', 'KhHhShHkKhHhShHO'],
                ['KHHHSHHKKHKHSHHO', 'KHHHSHHHKHHHSHsO', 'KHKHSHHHKHKHSHHO', 'KHHkSHHHkHKHSHSO']],
         fills=['S.S.S.SS', 'S.SSTTTT', 'SSS.SSS.', 'T.T.S.SS']),

    dict(name='CHIP HERO', tempo=5, scale='MAJOR', density=4, harmony=(ECHO, COUNTER),
         harmony_rhythm=((0, 0), (0, 0)), wave='TRIANGLE', kit='STUDIO', swing=0, decay=7, pan=0xDF,
         lead=(0xB5, 0, 2, 2), forms=(SONG, TUNE),
         rhythms=['0.1.0.1.0.1.0...', '0..1..0.1...0.1.', '0.2.1.0.0...1.-.', '0..20.1.0..20.1.',
                  '0...0.1.0.1.1.2.', '0.1.1...0.1.1...', '0.220.1.0.220.1.', '0..1..1.0..1..-.'],
         contours=[[0, 2, 4, 2, 3, 1, 2, 0], [0, 1, 2, 1, 2, 3, 2, 1], [0, 4, 3, 2, 1, 2, 1, 0],
                   [0, 2, 1, 3, 2, 4, 3, 2], [0, 3, 2, 3, 1, 2, 0, -1], [0, 1, 3, 4, 5, 4, 2, 1],
                   [4, 3, 2, 1, 2, 1, 0, -1], [0, -3, -1, 0, 2, 1, 0, 1]],
         chords=[[0, 4, 5, 3], [0, 3, 4, 0], [0, 5, 3, 4], [3, 4, 0, 5],
                 [0, 4, 3, 4], [0, 2, 3, 4], [0, 3, 5, 4], [5, 3, 0, 4]],
         bass=[['R...f...R...f.a.', 'R...F...R.f.o...', 'R..r..f.R..r..a.', 'R.f.o.f.R.f.o.a.'],
               ['R.r.o.r.R.r.F.a.', 'R.o.R.o.F.o.R.a.', 'R.rrR.r.F.ffF.a.', 'R.o.f.o.R.o.t.a.']],
         drums=[['K.H.S.H.K.K.S.H.', 'K.H.S.H.K.H.S.H.',
                 'K.H.S.H.H.K.S.H.',         # drummer1/eval_session/9_soul-groove9_105
                 'K.K.S.K.H.K.S.H.'],        # drummer7/session2/103_pop_132
                ['KHHHS.H.K.KHS.HH', 'K.HHS.KHH.K.S.HO', 'K.KHS.H.K.KHS.sS', 'KHKHS.KH.HKHS.HH']],
         fills=['S.S.SSSS', 'T.T.T.K.', 'K.S.K.SS', 'S.SSS.SS']),

    dict(name='LOFI TAPE', tempo=1, scale='DORIAN', density=3, harmony=(PAD, STAB),
         harmony_rhythm=((0, 0), (5, 6)), wave='ORGAN', kit='DUSTY', swing=3, decay=16, pan=0xFF,
         lead=(0xA7, 2, 2, 1), forms=(SONG, DRIFT),
         rhythms=['..0.1.0.....0...', '0.......1.0...-.', '..0...0..1.0....', '0..1..0.....-...',
                  '....0.1.0...-...', '0.....1...0..1..', '..0.0...-...0.1.', '0.0.....1.....-.'],
         contours=[[4, 4, 3, 2, 1, 0, -1, 0], [2, 1, 0, 1, -1, 0, -2, -3], [0, 1, 0, -2, -1, 0, 1, 0],
                   [3, 2, 0, 2, 1, -1, 0, -2], [0, -1, 0, 2, 1, 0, -1, -3], [4, 3, 1, 2, 0, 1, -1, 0],
                   [1, 2, 4, 3, 1, 0, 1, -1], [2, 0, 1, -1, 0, -2, 0, 1]],
         chords=[[0, 3, 0, 3], [1, 4, 0, 3], [0, 2, 1, 4], [3, 2, 1, 0],
                 [0, 4, 3, 3], [0, 1, 2, 1], [2, 1, 0, 0], [0, 6, 3, 1]],
         bass=[['R.....r.F...-.a.', 'R...-..r..F...a.', 'R.....f.R..f-.a.', 'R..-..R...f.-.a.'],
               ['R..r..F...R.-.a.', 'R.....rF..-.o.a.', 'R..f..o...F.-.a.', 'R.-.r..F..-.R.a.']],
         drums=[['K.k.S.H.K.H.S.H.',         # drummer8/session2/10_hiphop_86
                 'K.H.S.HkK.H.S.H.',         # drummer8/session1/23_hiphop_70
                 'K.KkSkk.h.H.S.k.',         # drummer8/session1/3_hiphop_90
                 'K.H.S.H.K.K.H.S.'],        # drummer8/session1/14_hiphop_94
                ['K.KhS.HKK.H.S.HO', 'K.HKS.K.hKK.Sk.k',         # drummer7/session2/87_hiphop_75
                 'K.H.S.HsKsK.H.S.', 'K.HhS.HK.HK.S.HO']],
         fills=['H.SSS.SS', 'S.K.S.SS', 'SS.SSS.S', 'K.K.S...']),

    dict(name='TECHNO', tempo=5, scale='PHRYGIAN', density=5, harmony=(STAB, ARP),
         harmony_rhythm=((4, 15), (2, 1)), wave='SQUARE', kit='MACHINE', swing=0, decay=5, pan=0xFF,
         lead=(0xA3, 0, 1, 0), forms=(CLUB, CLUB),
         rhythms=['0.1.2.0.1.2.0.1.', '0..1..0..1..0.1.', '0.0.-.0.0.-.1.2.', '0.....0.1.....2.',
                  '0.1.3.1.0.1.3.1.', '0..2..1..2..0...', '0...-...1.1.0...', '0.-.0.-.0.-.1.1.'],
         contours=[[0, 2, 1, 0, 0, 2, 1, -1], [0, 1, 0, -1, 2, 0, 1, 0], [0, 4, 0, 1, 0, -1, 0, 2],
                   [0, 2, 0, 1, 0, 2, 0, -1], [0, -1, 0, 1, 0, -1, 0, 2], [0, 4, 0, 3, 0, 4, 0, 1],
                   [1, 0, 2, 1, 0, 2, 1, 2], [0, -1, 3, 0, -1, 2, 0, 1]],
         chords=[[0, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 1], [0, 1, 0, 1],
                 [0, 0, 5, 1], [0, 0, 6, 0], [0, 0, 0, 6], [0, 1, 0, 0]],
         bass=[['-.R1-.R1-.R1-.O1', '..R...R...R...R.', 'R11-R11-R11-R1o-', '-.R.-.R.-.R1-1O.'],
               ['R.1r-.R1R.1r-.O1', 'R1-1R1-1R1-1O1-1', '-1R1-1O1-1R1-1f1', 'R.-r..R-r.R-..O1']],
         drums=[['K.OHK.OHK.OHK.OH', 'K.O.K.O.K.O.K.O.', 'KhOhKhOhKhOhKhOk', 'K.HOK.HOK.HOKkHO'],
                ['KHOHSHOHKHOHSHOS', 'KHOHKHOSKHOHKHOH', 'KHOHSHOHKHOHSkOH', 'KHOKKHOHKSOHKHOS']],
         fills=['SSSSSSSS', 'K.KSK.SS', 'S.S.SSSS', 'R.RRR.RS']),

    dict(name='AMBIENT', tempo=0, scale='LYDIAN', density=1, harmony=(PAD, ARP),
         harmony_rhythm=((0, 0), (0, 12)), wave='ORGAN', kit='DUSTY', swing=0, decay=40, pan=0xFF,
         lead=(0xA7, 2, 2, 2), forms=(DRIFT, DRIFT), drum_shift=2,
         rhythms=['0...............', '0.......0.......', '0...........0...', '....0.......1...',
                  '0.......1...-...', '0.....0.........', '........0.....1.', '0...0.......-...'],
         contours=[[0, 2, 4, 4, 6, 6, 4, 2], [4, 4, 0, 0, 2, 2, 5, 5], [0, 0, 4, 4, 1, 1, 3, 3],
                   [2, 2, 6, 6, 4, 4, 3, 3], [6, 5, 4, 4, 2, 2, 0, 0], [0, 1, 2, 4, 5, 4, 2, 1],
                   [3, 3, 5, 5, 2, 2, 4, 4], [4, 2, 1, 0, 2, 4, 5, 6]],
         chords=[[0, 1, 0, 1], [0, 0, 1, 1], [0, 4, 1, 1], [0, 0, 4, 1],
                 [5, 1, 0, 0], [0, 2, 1, 1], [0, 1, 4, 4], [0, 6, 1, 0]],
         bass=[['R...............', 'R...........f...', 'R.......o.......', 'R.....f.........'],
               ['R.......f.......', 'R...f...o.......', 'R.......F...o...', 'R.......t.......']],
         drums=[['K...H...H...H.H.', 'K.......R.......', 'H...H...H...H...', 'K.....H...R.....'],
                ['K...H...S...H.H.', 'K.H...H.R...H...', 'K.......S.....H.', 'K...R...H.K.R...']],
         fills=['H.....H.', '....R.R.', 'H.H.H.H.', '......C.']),

    dict(name='BREAKBEAT', tempo=6, scale='DORIAN', density=5, harmony=(PAD, ECHO),
         harmony_rhythm=((0, 0), (0, 0)), wave='SAW', kit='BREAK', swing=0, decay=12, pan=0xDF,
         lead=(0xA5, 1, 2, 2), forms=(CLUB, SONG),
         rhythms=['0..1..1...0..1..', '0.1..0..1.0...-.', '-...0..1..0..1..', '0..1.0....1.0...',
                  '0...2.0..1..0...', '0.-.0..1.-1.0...', '0..0..1.0..0..-.', '0.2.0.-...1.0...'],
         contours=[[0, 4, 2, 3, 0, -1, 2, 0], [0, 0, 1, 2, 4, 3, 2, 1], [4, 0, 3, 0, 2, 0, 1, -1],
                   [0, -2, 0, 3, 2, 0, -1, 0], [2, 4, 3, 1, 0, 2, 1, -1], [0, 2, 3, 0, 4, 2, 3, 1],
                   [0, 1, 3, 2, 0, 1, 4, 3], [3, 2, 0, 2, 4, 2, 0, -1]],
         chords=[[0, 3, 0, 3], [0, 6, 3, 0], [0, 0, 6, 6], [0, 2, 3, 3],
                 [0, 0, 3, 3], [0, 1, 0, 4], [0, 6, 2, 3], [0, 0, 0, 6]],
         bass=[['R.....R...F.....', 'R.........R..r..', 'R..r......F.....', 'R.........O.f...'],
               ['R..r..O...F..r.a', 'R.....r.O..r..a.', 'R..O..r...R.F.a.', 'R.r...R..F..O..a']],
         drums=[['K.K.S..SHSKKS..S',
                 'K.HKSKHKH.HKS.H.',         # drummer8/session2/11_funk_81
                 'K.K.S.HsHkKSHkS.',         # drummer8/session1/6_funk_80
                 'K.H.S.KhH.S.H.K.'],        # drummer1/session1/80_dance-breakbeat_170
                ['KHKHSHHsHSKKSHOS',
                 'KHHKSKHKK.HHS.HO',         # drummer8/session1/1_funk_95
                 'K.KHS.KKHSKHSKHO',         # drummer8/session2/17_afrobeat_85
                 'KHHSKHSHKKHSKHSH']],       # drummer8/session1/16_afrobeat_90
         fills=['S..TK.S.', 'SSSSTTTT', 'S.KSK.SS', 'SSTTT.KS']),

    dict(name='HOLIDAY', tempo=4, scale='PENTATONIC', density=3, harmony=(COUNTER, ARP),
         harmony_rhythm=((0, 0), (0, 12)), wave='TRIANGLE', kit='SLEIGH', swing=2, decay=8, pan=0xFF,
         lead=(0xA3, 2, 1, 0), forms=(TUNE, SONG),
         rhythms=['0...0...0...0...', '0...0...0.1.0...', '0.1.0...0.1.0...', '0...0.1.0...0...',
                  '0.....0.0...0...', '0.1.0.1.0...0...', '0.......0...0...', '0.0.0.0.0.......'],
         contours=[[0, 1, 2, 3, 4, 3, 2, 1], [4, 3, 2, 1, 0, 1, 2, 0], [2, 1, 0, 1, 2, 3, 4, 2],
                   [0, 0, 1, 2, 3, 1, 0, -1], [4, 4, 5, 4, 3, 2, 3, 1], [0, 2, 1, 1, 3, 2, 1, 0],
                   [2, 3, 4, 2, 3, 1, 2, 0], [0, 1, 2, 0, 2, 3, 4, 2]],
         chords=[[0, 3, 0, 4], [0, 4, 0, 4], [0, 0, 3, 0], [3, 0, 4, 0],
                 [0, 5, 1, 4], [0, 3, 4, 0], [0, 0, 4, 0], [0, 2, 3, 4]],
         bass=[['R...f...O...F...', 'R...R.R.F...F...', 'R.....F.R...F...', 'R...F.F.T...F...'],
               ['R...f...O...f.a.', 'R...o...F...t.a.', 'R.f.o.f.R.f.o.f.', 'R...t...F...o.a.']],
         drums=[['H.H.H.H.H.H.H.H.', 'K.H.H.H.S.H.H.H.', 'K.H.S.HhK.H.S.Hh', 'K.HsS.HsK.HsS.ss'],
                ['KhH.S.H.K.HhS.H.', 'KHHHSHHHKHHHSHHH', 'K.H.S.H.K.K.S.HO', 'K.HsS.s.KsHsS.sS']],
         fills=['S.S.S...', 'S.SSS.S.', 'H.H.HHHH', 'S.T.T.S.']),

    dict(name='BOSSA', tempo=4, scale='MAJOR', density=4, harmony=(STAB, COUNTER),
         harmony_rhythm=((7, 13), (0, 0)), wave='ORGAN', kit='HAND', swing=0, decay=14, pan=0xFF,
         lead=(0x95, 2, 2, 2), forms=(TUNE, TUNE),
         rhythms=['0.....0..0....0.', '..0..0....0..0..', '0..0..0...0.....', '..0...0..0....-.',
                  '0.0..0....0..0..', '0.....0.....0..0', '..0..0..0.....-.', '0..0....-.0..0..'],
         contours=[[4, 3, 4, 2, 3, 1, 2, 0], [2, 4, 3, 2, 1, 3, 2, 1], [0, 2, 4, 6, 5, 4, 3, 2],
                   [1, 0, 2, 1, 3, 2, 1, 0], [4, 2, 3, 1, 0, 1, 2, 1], [0, 1, 3, 2, 4, 3, 1, 0],
                   [5, 4, 2, 3, 4, 2, 0, 1], [2, 1, 2, 4, 3, 2, 0, -1]],
         chords=[[0, 0, 1, 4], [1, 4, 0, 0], [1, 4, 0, 5], [0, 5, 1, 4],
                 [0, 1, 2, 1], [2, 5, 1, 4], [3, 2, 1, 4], [0, 3, 1, 4]],
         bass=[['R.....f.F.....r.', 'R.....F.R.....F.', 'R..R..F.F.....R.', 'R..-..F...F.-.r.'],
               ['R..-..f.F..-..a.', 'R.....f.F..f..a.', 'R..r..F.F..f..R.', 'R.....F.O.....a.']],
         # Kick on 1, the "and" of 2, 3 and the "and" of 4, as in
         # drummer5/session1/1_latin-brazilian-bossa_127, whose rim placements 2-4 also follow.
         drums=[['K.HRH.K.K.RHHRK.', 'K.R.R.K.K.R.H.K.', 'K.H.R.K.K.R.R.K.', 'K.H.S.K.K.R.H.K.'],
                ['KhHRHhKhKhRhHRKh', 'KhRhRhKhKhRhRhKh', 'K.HRHhKRK.HRHhKO', 'KhShHSKhKhShHSKh']],
         fills=['KT.KT.T.', 'KT..T.T.', 'R..R..R.', 'S.SSS.S.']),

    dict(name='FUNK', tempo=3, scale='DORIAN', density=4, harmony=(STAB, STAB),
         harmony_rhythm=((10, 11), (11, 10)), wave='PLUCK', kit='STUDIO', swing=1, decay=6, pan=0xFF,
         lead=(0xA4, 1, 1, 1), forms=(SONG, TUNE),
         rhythms=['0.-0-.0-..1.0.-.', '..00-...0.-.1.0.', '0-.1..00-...1.-.', '0...-.0.01-.0.-.',
                  '..0.0-..1.00-...', '0.01-.....0.01-.', '0-0-..0..1-...0.', '....0.01.0-...0.'],
         contours=[[0, 2, -1, 0, 2, 0, -1, 0], [0, 2, 0, -1, 0, -3, -1, 0], [0, 1, 3, 2, 0, 2, -1, 0],
                   [4, 2, 0, 2, -1, 0, 2, 0], [0, -1, -3, 0, 1, 2, 3, 2], [0, 4, 3, 0, 2, 0, -1, 0],
                   [2, 3, 0, -1, 0, 1, 3, 2], [0, 4, 2, 0, 4, 0, 2, -1]],
         chords=[[0, 0, 0, 0], [0, 3, 0, 3], [0, 0, 3, 3], [0, 0, 0, 3],
                 [0, 0, 1, 3], [0, 1, 0, 1], [0, 0, 6, 3], [0, 0, 0, 1]],
         bass=[['R.-1..r-..R.-.o.', 'R-.r-.R-....o.r-', 'R..-r.-.f.r-..R.', 'R-1-..R...-.oro-'],
               ['R-.ro-.r..R-o.a.', 'R.r-..o-R.r-..fa', 'R-R-.r.o-.R-..a.', 'R..r-.o.F-.f..oa']],
         drums=[['K.HKSKHkH.HKS.H.',         # drummer8/session2/11_funk_81
                 'K.HsS.HsHsK.SsHs',
                 'K.H.S.H.H.K.S.Hk',         # drummer1/eval_session/10_soul-groove10_102
                 'K.HKS.HsKkKhSkHk'],        # drummer8/eval_session/3_soul-groove3_86
                ['KHHKSKHHHKHHS.HO',         # drummer8/session2/11_funk_81
                 'K.HKSKSKKSHKS.SO',         # drummer8/session1/10_neworleans-funk_82
                 'KkHKS.HsKsKHSkHO', 'KHHHSHHsKsKHSHOk']],
         fills=['S..TK.S.', 'TTTKS...', 'T..KTS..', 'SSSSTTTT']),

    dict(name='CELTIC', tempo=4, scale='MIXOLYDIAN', density=4, harmony=(PAD, COUNTER),
         harmony_rhythm=((0, 0), (0, 0)), wave='REED', kit='HAND', swing=1, decay=24, pan=0xFF,
         lead=(0xA4, 1, 2, 0), forms=(TUNE, TUNE),
         rhythms=['0212021202120212', '0.12021201210.1.', '0212021.0212021.', '0.120.1202120212',
                  '0...0212021.0.1.', '021202120.1.0...', '0.0102120.010212', '02120.0.02120.1.'],
         contours=[[0, 2, 4, 2, 0, 2, 4, 5], [4, 0, 3, 0, 2, 0, 1, 2], [0, 4, 0, 3, 0, 4, 2, 1],
                   [0, 1, 2, 4, 5, 4, 2, 1], [4, 2, 0, 2, 4, 5, 4, 2], [2, 0, 2, 4, 3, 1, 3, 5],
                   [4, 5, 4, 2, 1, 0, -1, 1], [0, -1, 0, 2, 4, 2, 1, -1]],
         chords=[[0, 6, 0, 6], [0, 0, 6, 6], [0, 0, 0, 6], [0, 3, 0, 6],
                 [0, 6, 3, 0], [0, 0, 3, 6], [0, 6, 5, 6], [0, 4, 6, 0]],
         bass=[['R.......F.......', 'R...F...R...F...', 'R.....R.F.......', 'R.......O...F...'],
               ['R...f...R...f...', 'R.r.F...R.r.F.a.', 'R...O...F...O.a.', 'R..rR...F..fF.a.']],
         drums=[['T.t.T.t.T.t.T.t.', 'TtttTtttTtttTttt', 'T..tT.t.T..tT.t.', 'T...t.t.T...t.t.'],
                ['K.ttT.ttK.ttT.tt', 'KtttTtttKtttTttR', 'K.tRT.tRK.tRT.tR', 'KttTttTtKttTttRt']],
         fills=['T.TTT.TT', 'TTTTT.R.', 'T.T.TTTT', 'R.TTR.TT']),

    dict(name='DUB', tempo=1, scale='MINOR', density=3, harmony=(STAB, ECHO),
         harmony_rhythm=((3, 9), (0, 0)), wave='SUB', kit='DUSTY', swing=1, decay=20, pan=0xBF,
         lead=(0xA5, 2, 1, 1), forms=(DRIFT, SONG),
         rhythms=['0.0...-.........', '........0.0...-.', '0.....0...-.....', '..0.0.1...-.....',
                  '0...0.....-.....', '0...........0.0.', '0.0.0...1...-...', '......0...0.-...'],
         contours=[[4, 2, 0, 1, -1, 0, 2, 0], [0, 1, 2, 1, 0, -1, -3, 0], [0, -1, -3, -1, 0, 1, 2, 0],
                   [2, 0, 1, -1, 0, 4, 2, 0], [4, 5, 2, 3, 0, 1, -1, -2], [0, 2, 4, 2, 0, -1, 0, 2],
                   [0, 1, 0, 2, 0, 1, 0, -1], [2, 1, 0, -1, -3, 0, 1, 0]],
         chords=[[0, 0, 3, 3], [0, 3, 0, 3], [0, 0, 0, 6], [0, 6, 0, 6],
                 [0, 0, 4, 4], [0, 5, 0, 6], [0, 0, 6, 5], [0, 3, 6, 0]],
         bass=[['-...R.r.F.....-.', 'R..R..F...-.....', 'R.R.-...F.R.-...', '....R..R..F.O.-.'],
               ['R..R..O.-.F..R..', 'R.R.R.-.F.F.-.a.', 'R...-.R.F..O..-.', '....R.R.O..F..R.']],
         drums=[['H.H.H.H.K.H.H.H.',
                 '..H...H.K.H...HR',         # drummer5/session2/4_reggae_141
                 'K.H.H.H.S.H.H.k.',         # drummer1/session1/202_rock-halftime_140
                 'H.H.R.H.K.H.R.H.'],        # drummer1/session1/184_reggae_78
                ['K.H.H.H.S.H.H.K.', 'H.H.H.HhK.H.HhHO', 'K.H.K.H.S.H.H.kR', 'H.HRH.H.K.HRHRHO']],
         fills=['S..TK.S.', 'T.T.T.T.', 'S...TT.T', 'R..R..S.']),

    dict(name='HOUSE', tempo=4, scale='DORIAN', density=4, harmony=(STAB, STAB),
         harmony_rhythm=((3, 8), (8, 15)), wave='SQUARE', kit='MACHINE', swing=1, decay=7, pan=0xFF,
         lead=(0xA4, 2, 1, 1), forms=(CLUB, CLUB),
         rhythms=['0..0..0.-...1...', '0..1..0...0.1...', '..0...1...0...2.', '0.-.1.-.0..1..2.',
                  '0..0....0..1....', '..0..1..-...0.1.', '0.....0..1..2.-.', '0..1..0..1..0.2.'],
         contours=[[0, 2, 4, 2, 0, 2, 3, 1], [4, 5, 2, 4, 3, 2, 0, 2], [0, 1, 4, 2, 3, 0, 2, 0],
                   [2, 3, 4, 0, 2, 3, 1, 0], [4, 2, 0, 4, 2, 0, 3, 1], [0, 4, 2, 0, 5, 4, 2, 0],
                   [0, 1, 0, 4, 3, 0, 2, 1], [3, 2, 4, 3, 2, 0, 1, -1]],
         chords=[[0, 3, 0, 3], [0, 2, 3, 3], [0, 6, 3, 3], [1, 1, 0, 0],
                 [0, 4, 3, 0], [0, 1, 2, 3], [2, 3, 0, 0], [0, 0, 6, 3]],
         bass=[['..R...R...R.1.o.', 'R..r..R.-..r..o.', '-.R.-.r.-.R.-.or', 'R.-.o.-.R.-.o.-.'],
               ['R-O-R-O-R-O-F-O-', '-.R1-.O1-.R1-.Oa', 'R..R..O.R..R..O.', 'R-.r-.O-R-.r-.Fa']],
         drums=[['K.OHK.O.K.OHK.O.', 'K.OhK.OhK.OhK.OH',
                 'K.OkS.O.K.OkS.O.',         # drummer8/session2/26_dance-disco_137
                 'KhOhKhOhKhOhKkOh'],
                ['K.OHS.OHK.OHS.OH', 'KhOKSHOHKHOKSKOH', 'KHOHSHOsKHOHSHOS', 'KROHSHORKHOHSROH']],
         fills=['S.S.SSSS', 'S.SSS.SS', 'K.SSK.SS', 'SSSSSSSS']),
]
