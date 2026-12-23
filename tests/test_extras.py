"""Borrowed beats, live drummers, kept tunes and the radio."""
import shutil

import pytest

from driftune import gfx, music_data, radio
from driftune.drummers import DRUMMERS
from driftune.emulator import FPS, Driftune

NAMES = [s['name'] for s in music_data.STYLES]
TUNE_BYTES = 10
SLOTS = 32
SLOT = 0xA000


def tune(game):
    return game.block('tune', TUNE_BYTES)


def written(game, voice):
    """The bar the player is reading, one byte per step."""
    start = game.symbols['patterns'] + game['play_buf'] + 16 * voice
    return list(game.memory[start:start + 16])


def glass(game):
    return [''.join(chr(t + 32) if t < 59 else '?' for t in game.block('glass_tiles', 64)[i:i + 16])
            .strip() for i in range(0, 64, 16)]


# ── Beats and drummers ────────────────────────────────────────────────────────
def test_a_borrowed_beat_changes_the_rhythm_section_and_nothing_else(game):
    def play():
        game.new_song(11)
        game.run(20)
        return [written(game, v) for v in range(4)]

    game.set_drums('PATTERN')
    own = play()
    lead_settings = [game[s] for s in ('set_style', 'set_tempo', 'set_scale', 'set_density')]
    game.set_beat('FUNK')
    borrowed = play()
    assert borrowed[:2] == own[:2] and borrowed[2] != own[2] and borrowed[3] != own[3]
    assert [game[s] for s in ('set_style', 'set_tempo', 'set_scale', 'set_density')] == lead_settings
    funk = music_data.STYLES[NAMES.index('FUNK')]
    assert borrowed[3] in [music_data.pack_drums(d) for d in funk['drums'][0]]
    assert game.block('kit', 56) == music_data.pack_kit(music_data.KITS[funk['kit']])
    assert game['st_swing'] == funk['swing']
    game.press('start')
    assert game['set_beat'] == game['set_style'], 'a new style brings its own beat'


@pytest.mark.parametrize('mode', ['MIXED', 'PATTERN', 'LIVE'])
def test_drums_come_from_where_they_are_told_to(game, mode):
    game.set_style('FUNK')
    game.set_drums(mode)
    style = music_data.STYLES[NAMES.index('FUNK')]
    patterns = [music_data.pack_drums(d) for d in style['drums'][0]]
    live = music_data.performances(style)
    live = [live[i:i + 16] for i in range(0, len(live), 64)]        # each performance's first bar
    seen = set()
    for seed in range(1, 13):
        game.new_song(seed * 7919)
        game.run(20)
        bar = written(game, 3)
        assert (bar in patterns) != (bar in live)
        seen.add('PATTERN' if bar in patterns else 'LIVE')
    assert seen == ({'PATTERN', 'LIVE'} if mode == 'MIXED' else {mode})


def test_the_generated_drums_are_the_default(game):
    assert game['set_drums'] == 1
    game.press('start', 'select')
    assert game['set_drums'] == 1, 'neither a new style nor a new tune changes that'


def test_a_live_drummer_plays_all_four_bars_with_soft_ghost_notes(game):
    game.set_style('FUNK')
    game.set_drums('LIVE')
    game['set_density'] = 7
    game.new_song(5)
    loud, soft = set(), set()

    def hit():
        if game['v4_age'] == 0 and game['v4_level']:
            (soft if game.steps[-1].drum.islower() else loud).add(game['v4_level'])

    game.hook('timer_isr.done', hit)
    bars = [''.join(s.drum or '.' for s in b) for b in game.bars(3)]
    played = [''.join(b) for _, _, phrase in DRUMMERS['FUNK'] for b in phrase]
    assert len(set(bars)) > 1 and all(b in played for b in bars), bars
    assert loud and soft and max(soft) < max(loud)


def test_performances_are_well_formed_and_not_shared():
    seen = set()
    assert set(DRUMMERS) == set(NAMES) - {'AMBIENT', 'CELTIC'}
    for name, phrases in DRUMMERS.items():
        assert len(phrases) == 4
        for source, _, bars in phrases:
            assert source.endswith('.mid') and len(bars) == 4 and all(len(b) == 16 for b in bars)
            assert tuple(bars) not in seen
            seen.add(tuple(bars))


# ── Kept tunes ────────────────────────────────────────────────────────────────
def performance(game):
    return [(s.section, s.bar, s.step, s.lead, s.harm, s.bass, s.drum)
            for b in game.bars(14) for s in b]


def test_a_kept_tune_comes_back_note_for_note(game):
    """Fourteen bars reach into the next section, so the song's later choices must match too."""
    game.set_style('BOSSA')
    game.set_beat('DUB')
    game.set_drums('LIVE')
    game.press('up', 'a', 'b')
    game.new_song(77)
    game.run(60)
    game.press('start+a')
    assert game.panel()[0][17] == '?', 'the heart'
    kept = tune(game)
    game.press('start+b')
    first = performance(game)
    game.set_style('TECHNO')
    game.press('select', 'down', 'left')
    game.run(20)
    assert tune(game) != kept and game.panel()[0][17] == ' '
    game.press('start+b')
    assert tune(game) == kept
    assert performance(game) == first
    assert game['set_style'] == NAMES.index('BOSSA') and game['set_beat'] == NAMES.index('DUB')


def test_kept_tunes_survive_switching_off(rom_path, tmp_path):
    rom = tmp_path / 'cart.gbc'
    shutil.copy(rom_path, rom)
    game = Driftune(rom)
    game.set_style('HOLIDAY')
    game.new_song(123)
    game.run(20)
    game.press('start+a')
    kept = tune(game)
    game.pyboy.stop(save=True)
    game = Driftune(rom)
    game.press('start+b')
    found = tune(game)
    game.stop()
    assert found == kept


def test_recall_goes_round_and_keep_lets_go(game):
    kept = []
    for seed in (1, 2, 3):
        game.new_song(seed)
        game.run(20)
        game.press('start+a')
        kept.append(tune(game))
    for expected in kept + kept[:2]:
        game.press('start+b')
        assert tune(game) == expected
    game.run(20)
    game.press('start+a')                       # lets the second one go
    for expected in (kept[2], kept[0], kept[2]):
        game.press('start+b')
        assert tune(game) == expected


def test_a_full_or_damaged_or_empty_store_is_handled(game):
    before = tune(game)
    game.press('start+b')
    assert tune(game) == before and 'NO TUNES' in game.panel()[7]
    for seed in range(1, SLOTS + 1):
        game.new_song(seed)
        game.run(8)
        game.press('start+a')
        assert game['kept_slot'] == seed - 1
    game.new_song(99)
    game.run(20)
    game.press('start+a', settle=12)
    assert 'FULL' in game.panel()[7]
    # Flip a bit in slot 1, and give slot 2 a style that does not exist but a good checksum.
    game.memory[0x0000] = 0x0A                  # switch the cartridge's RAM on
    ram = game.memory
    ram[SLOT + 16 + 5] ^= 1
    ram[SLOT + 32 + 5] = len(NAMES)
    total = 0x5A
    for i in range(TUNE_BYTES):
        total = total + ram[SLOT + 33 + i] & 0xFF
        total = (total << 1 | total >> 7) & 0xFF
    ram[SLOT + 33 + TUNE_BYTES] = total
    game.memory[0x0000] = 0
    game['kept_slot'] = 0
    game.press('start+b')
    assert game['kept_slot'] == 3


def test_start_alone_still_changes_style_and_combinations_do_not(game):
    game.press('start+right', 'start+left', 'start+down', 'start+a')
    assert game['set_style'] == 0 and game['set_beat'] == 0
    game.press('start')
    assert game['set_style'] == 1
    game.press('select+start')
    assert game['set_style'] == 0


# ── The radio ─────────────────────────────────────────────────────────────────
def radio_on(game):
    game.press('start+up', 'start+up')
    game.run(130)
    assert game['radio_on'] and not game['off_air']


def test_the_picture_works_without_the_radio(game):
    before = tune(game)
    game.press('start+up')
    game.run(4)
    assert game['view_shown'] == 1 and game['radio_on'] == 0
    assert (game.memory[0xFF42], game.memory[0xFF43], game.memory[0xFF40] & 0x20) == (80, 0, 0)
    assert tune(game) == before
    game.press('start+up', 'start+up')          # playing, then off
    game.run(30)
    assert game['view_shown'] == 0 and game.memory[0xFF40] & 0x20 and not game['off_air']
    assert any(s.bass_on for b in game.bars(2) for s in b)


def test_the_glass_says_what_is_playing(game):
    game.set_style('LOFI TAPE')
    game.press('start+up')
    game.set_beat('DUB')
    game.new_song(3)
    game.run(20)
    key = music_data.KEY_NAMES[game['key']]
    assert glass(game) == ['LOFI TAPE', '+ DUB BEAT', f'{key} DORIAN', '75 BPM DENS 4']
    shown = game.memory[0x9800 + 32 * (10 + radio.GLASS_ROW) + 2:0x9800 + 32 * (10 + radio.GLASS_ROW) + 18]
    assert list(shown) == game.block('glass_tiles', 16)
    game.press('start')                         # its own beat again
    game.run(4)
    assert glass(game)[1] == ''


def test_retuning_is_static_then_a_new_tune(game):
    radio_on(game)
    assert 'ON THE AIR' in glass(game)[1] or 'BEAT' in glass(game)[1]
    before = tune(game)
    game.press('select')
    assert game['off_air'] and glass(game)[0].startswith('TUNING')
    first = len(game.steps)
    game.run(20)
    assert all(s.lead is s.harm is s.bass is s.drum is None for s in game.steps[first + 1:])
    game.run(80)
    assert not game['off_air'] and tune(game) != before
    assert any(s.bass_on for b in game.bars(2) for s in b)


def test_the_radio_moves_on_after_ninety_seconds_to_three_and_a_half_minutes(game):
    waits = []
    radio_on(game)
    for _ in range(60):
        waits.append((game['program_clock'] | game.memory[game.symbols['program_clock'] + 1] << 8) / FPS)
        game['program_clock'], game.memory[game.symbols['program_clock'] + 1] = 1, 0
        game.run(3)
        assert game['off_air']
        game['tune_clock'] = 1
        game.run(40)
    assert 88 <= min(waits) < 105 and 180 < max(waits) <= 210
    # And once for real, from one retune to the next.
    game['tune_clock'] = 1
    game.press('select')
    start, seconds = game.frame, 0
    game.run(200)
    while not game['off_air']:
        game.run(10)
        seconds = (game.frame - start) / FPS
        assert seconds < 211
    assert seconds > 89


def test_the_radio_walks(game):
    """Every move changes something, most keep something, nothing leaves its range, and over an
    evening it gets everywhere."""
    radio_on(game)
    game['set_drums'] = 1
    visited, blends, kept_something = set(), 0, 0
    names = ('set_style', 'set_beat', 'set_scale', 'set_tempo', 'set_density')
    limits = (len(NAMES), len(NAMES), 8, 8, 8)
    here = [game[n] for n in names]
    for _ in range(70):
        while game['off_air']:
            game['tune_clock'] = 1
            game.run(4)
        game.press('select')
        there = [game[n] for n in names]
        assert there[:3] != here[:3]
        assert all(v < limit for v, limit in zip(there, limits))
        assert game['set_drums'] == 1 and game['set_octave'] == 1 and game['set_mutes'] == 0
        kept_something += there[0] in here[:2] or there[1] in here[:2]
        blends += there[0] != there[1]
        visited.add(there[0])
        here = there
    assert len(visited) >= 9 and 15 < blends < 60 and kept_something > 40


def test_radio_tiles_fit_beside_the_roll():
    tables, constants = radio.build(gfx.rgb)
    assert constants['RADIO_TILE_BYTES'] == len(tables['gfx_radio_tiles']) <= 96 * 16
    assert len(tables['gfx_radio_map']) == len(tables['gfx_radio_attrs']) == 20 * 18
