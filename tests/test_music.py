"""The music: properties a listener would notice, measured on notes the ROM actually played."""
from collections import Counter

import pytest

from driftune import music_data
from driftune.emulator import Driftune

STYLES = [s['name'] for s in music_data.STYLES]
SECTION = {i: s['name'] for i, s in enumerate(music_data.SECTIONS)}
VERSE_AND_CHORUS = 20       # bars from the first verse to the end of the first chorus or drop


@pytest.fixture(scope='module', params=STYLES)
def performance(request, rom_path):
    """The first verse and chorus of one tune in each style."""
    game = Driftune(rom_path)
    game.set_style(request.param)
    game.new_song(1000 + STYLES.index(request.param))
    game.run(8)
    first = len(game.steps) - len(game.steps[-1:])
    while game.steps[-1].step != 0:
        first = len(game.steps)
        game.run(1)
    key, scale = game['key'], music_data.SCALES[game['set_scale']]
    while len(game.steps) < first + 16 * VERSE_AND_CHORUS:
        game.run(1)
    steps = [s for s in game.steps if SECTION[s.section] in ('VERSE', 'CHORUS', 'DROP')]
    game.stop()
    bars = {}
    for s in steps:
        bars.setdefault((s.section, s.bar), []).append(s)
    bars = [b for b in bars.values() if len(b) == 16]
    return request.param, key, scale, bars


def notes(bars, voice):
    return [getattr(s, voice) for b in bars for s in b if getattr(s, voice + '_on')]


def test_every_note_is_in_the_scale(performance):
    _, key, scale, bars = performance
    for voice in ('lead', 'harm', 'bass'):
        assert {(n - key) % 12 for n in notes(bars, voice)} <= set(scale['semitones']), voice


def test_voices_agree_on_the_beat(performance):
    """Semitone, tritone and major-seventh clashes on the beat must be rare. Random diatonic voices
    land on one about 16% of the time; the previous engine was at 26% counting milder clashes."""
    *_, bars = performance
    clashes = pairs = 0
    for bar in bars:
        for s in bar[::4]:
            sounding = [n for n in (s.lead, s.harm, s.bass) if n is not None]
            for i, a in enumerate(sounding):
                for b in sounding[:i]:
                    pairs += 1
                    clashes += abs(a - b) % 12 in (1, 6, 11)
    assert pairs > 20
    assert clashes / pairs < .10


def test_melody_breathes_and_sings(performance):
    *_, bars = performance
    lead = notes(bars, 'lead')
    leaps = [abs(a - b) for a, b in zip(lead, lead[1:])]
    assert len(set(lead)) >= 4
    assert sum(x == 0 for x in leaps) / len(leaps) < .4, 'too many repeated notes'
    assert sum(x > 12 for x in leaps) / len(leaps) < .05, 'too many wild leaps'
    assert all(23 - 12 <= n <= 60 for n in lead)
    for bar in bars:
        if bar[0].bar in (3, 7):
            assert bar[15].lead is None, 'phrases end with a breath'


def test_motifs_come_back(performance):
    """The opening bar's rhythm returns within the verse: that is what makes it a tune."""
    *_, bars = performance
    verse = [b for b in bars if SECTION[b[0].section] == 'VERSE']
    rhythms = [tuple(s.lead_on for s in b) for b in verse]
    assert max(Counter(rhythms).values()) >= 3


def test_bass_grounds_the_harmony(performance):
    _, key, scale, bars = performance
    opening = [n for b in bars for n in [next((s.bass for s in b if s.bass_on), None)]
               if n is not None]
    degrees = [scale['semitones'].index((n - key) % 12) for n in opening]
    assert len(set(degrees)) >= 2, 'the harmony moves'
    assert max(notes(bars, 'bass')) < 36


def play(rom_path, style, density=None, seed=42, bars=8, presses=()):
    game = Driftune(rom_path)
    game.set_style(style)
    if density is not None:
        game['set_density'] = density
    game.press(*presses)
    game.new_song(seed)
    result = game.bars(bars), game['key'], game['set_scale']
    game.stop()
    return result


@pytest.mark.parametrize('style', STYLES)
def test_density_fills_in_without_becoming_noise(rom_path, style):
    counts = []
    for density in (0, 2, 4, 7):
        bars, *_ = play(rom_path, style, density, bars=6)
        verse = [b for b in bars if SECTION[b[0].section] == 'VERSE']
        lead = sum(s.lead_on for b in verse for s in b) / len(verse)
        total = lead + sum(s.harm_on + s.bass_on + bool(s.drum)
                           for b in verse for s in b) / len(verse)
        counts.append((total, lead))
    totals = [t for t, _ in counts]
    assert totals == sorted(totals) and totals[-1] > 1.6 * totals[0], totals
    limit = 13 if style == 'CELTIC' else 10     # reels are running sixteenths
    assert counts[-1][1] <= limit, 'even at its busiest the melody must stay followable'


def test_scales_are_really_different(rom_path):
    """Same tune, each scale: the pitches heard must differ, not only the name on screen."""
    heard = {}
    for i, scale in enumerate(music_data.SCALES):
        bars, key, index = play(rom_path, 'CHIP HERO', bars=6, presses=['a'] * i)
        heard[music_data.SCALES[index]['name']] = frozenset(
            (n - key) % 12 for v in ('lead', 'harm', 'bass') for n in notes(bars, v))
    assert len(heard) == len(music_data.SCALES)
    assert len(set(heard.values())) >= len(heard) - 1, heard


def test_rerolls_give_different_tunes_and_keys(rom_path):
    game = Driftune(rom_path)
    tunes, keys = set(), set()
    for seed in range(1, 9):
        game.new_song(seed * 7919)
        bar = game.bars(1)[0]
        keys.add(game['key'])
        tunes.add(tuple((s.step, s.lead) for s in bar if s.lead_on))
    game.stop()
    assert len(tunes) >= 7 and len(keys) >= 4


def test_same_seed_gives_the_same_tune(rom_path):
    def tune():
        return [(s.lead, s.harm, s.bass, s.drum) for b in play(rom_path, 'BOSSA', bars=3)[0]
                for s in b]
    assert tune() == tune()


def test_second_verse_develops_the_first(rom_path):
    game = Driftune(rom_path)
    game.new_song(77)
    first = game.block('theme_a', 10)
    while not music_data.SECTIONS[game['cur_section']]['flags'] & music_data.F_MUTATE:
        game.run(4)
    second = game.block('theme_a', 10)
    game.stop()
    keep = [0, 1, 3, 5, 6, 7, 8, 9]             # progression, first motif, form, groove
    assert [first[i] for i in keep] == [second[i] for i in keep]
    assert first != second


def test_every_style_has_its_own_well_formed_material():
    seen = {}
    for style in music_data.STYLES:
        scale = next(s for s in music_data.SCALES if s['name'] == style['scale'])['semitones']
        for part in style['bass'] + style['drums']:
            assert len(part) == 4 and all(len(p) == 16 for p in part), style['name']
        assert [len(style[k]) for k in ('rhythms', 'contours', 'chords', 'fills')] == [8, 8, 8, 4]
        assert all(len(c) == 8 for c in style['contours'])
        for loop in style['chords']:
            fifths = [(scale[(d + 4) % 7] - scale[d]) % 12 for d in loop]
            assert len(loop) == 4 and set(fifths) == {7}, 'a loop may not use the diminished chord'
        for kind in ('drums', 'bass'):
            for pattern in [p for part in style[kind] for p in part]:
                owner = seen.setdefault((kind, pattern), style['name'])
                assert owner == style['name'], f'{owner} and {style["name"]} share {pattern}'


@pytest.mark.parametrize('style', STYLES)
def test_new_tunes_bring_new_grooves(rom_path, style):
    """Select must change what the rhythm section plays, not only the melody."""
    game = Driftune(rom_path)
    game.set_style(style)
    game['set_density'] = 5
    bass, drums = set(), set()
    for seed in range(1, 9):
        game.new_song(seed * 7919)
        bar = game.bars(1)[0]
        bass.add(tuple(s.bass_on for s in bar))
        drums.add(tuple(s.drum for s in bar))
    game.stop()
    assert len(bass) >= 3 and len(drums) >= 3


def test_a_build_rolls_into_a_drop(rom_path):
    game = Driftune(rom_path)
    game.set_style('TECHNO')
    game.new_song(5)
    bars = game.bars(16)
    game.stop()
    names = [SECTION[b[0].section] for b in bars]
    build = [b for b, n in zip(bars, names) if n == 'BUILD']
    snares = [sum(s.drum == 'S' for s in b) for b in build]
    assert snares == [2, 6, 8, 16]
    assert all(s.lead is None for b in build[1:] for s in b), 'the melody waits for the drop'
    drop = bars[names.index('DROP')]
    assert drop[0].drum == 'C' and any(s.lead_on for s in drop)


def test_audio_is_audible_and_does_not_clip(rom_path):
    import numpy as np
    game = Driftune(rom_path, sound=True)
    game.audio.clear()
    game.run(600)
    audio = np.concatenate(game.audio).astype(float)
    game.stop()
    assert audio.std() > 2
    assert np.abs(audio).max() < 127
