"""The instrument: does it start, respond, and look right?"""
import random

import pytest

from driftune import gfx, music_data
from driftune.emulator import FPS, Driftune

SETTINGS = ['set_tempo', 'set_octave', 'set_scale', 'set_density', 'set_style', 'set_beat',
            'set_drums', 'set_mutes']
THEMES = 20                                     # bytes of song material: two themes of ten


def settings(game):
    return {name: game[name] for name in SETTINGS}


def changed(before, after):
    return {k for k in before if before[k] != after[k]}


def test_header(rom_path):
    data = rom_path.read_bytes()
    assert len(data) == 0x8000
    assert data[0x134:0x13C] == b'DRIFTUNE'
    assert data[0x143] == 0xC0 and data[0x147:0x14A] == b'\x1B\0\x02'
    checksum = 0
    for b in data[0x134:0x14D]:
        checksum = checksum - b - 1 & 0xFF
    assert data[0x14D] == checksum
    assert int.from_bytes(data[0x14E:0x150], 'big') == \
        sum(data) - data[0x14E] - data[0x14F] & 0xFFFF


def test_shipped_rom_is_up_to_date(rom_path):
    from build_rom import ROOT
    assert (ROOT / 'Driftune.gbc').read_bytes() == rom_path.read_bytes(), 'run build_rom.py'


def test_plays_by_itself(game):
    bars = game.bars(6)
    assert game['set_style'] == 0
    assert any(s.lead_on for b in bars for s in b)
    assert any(s.harm_on for b in bars for s in b)
    assert any(s.bass_on for b in bars for s in b)
    assert any(s.drum for b in bars for s in b)


# ── Controls ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize('button, setting, delta', [
    ('up', 'set_tempo', 1), ('down', 'set_tempo', -1),
    ('right', 'set_octave', 1), ('left', 'set_octave', -1),
    ('a', 'set_scale', 1), ('b', 'set_density', 1),
    ('select+a', 'set_scale', -1), ('select+b', 'set_density', -1),
])
def test_button_moves_only_its_own_setting(game, button, setting, delta):
    before = settings(game)
    game.press(button)
    after = settings(game)
    assert changed(before, after) == {setting}
    assert after[setting] == before[setting] + delta


def test_dpad_settings_stop_at_their_ends(game):
    game.press(*['up'] * 9, *['right'] * 5)
    assert (game['set_tempo'], game['set_octave']) == (7, 3)
    game.press(*['down'] * 9, *['left'] * 5)
    assert (game['set_tempo'], game['set_octave']) == (0, 0)


def test_start_loads_each_style(game):
    for style in music_data.STYLES[1:] + music_data.STYLES[:1]:
        game.press('start')
        assert game['set_tempo'] == style['tempo']
        assert music_data.SCALES[game['set_scale']]['name'] == style['scale']
        assert game['set_density'] == style['density']
    game.press('select+start')
    assert game['set_style'] == len(music_data.STYLES) - 1


def test_select_rerolls_the_tune_but_keeps_settings(game):
    game.press('up', 'right', 'a', 'b')
    before, themes = settings(game), game.block('themes', THEMES)
    game.press('select')
    assert settings(game) == before
    assert game.block('themes', THEMES) != themes
    game.run(10)
    assert music_data.SECTIONS[game['cur_section']]['name'] == 'VERSE'
    assert game['cur_bar'] == 0


@pytest.mark.parametrize('button, voice', [
    ('select+up', 'lead'), ('select+right', 'harm'), ('select+down', 'bass'), ('select+left', 'drum'),
])
def test_select_and_dpad_mute_one_voice(game, button, voice):
    game.new_song(5)
    themes = game.block('themes', THEMES)
    game.press(button)
    assert game.block('themes', THEMES) == themes, 'a mute must not also reroll'
    steps = [s for b in game.bars(2) for s in b]
    for v in ('lead', 'harm', 'bass', 'drum'):
        assert any(getattr(s, v) is not None for s in steps) == (v != voice), v
    game.press(button)
    assert any(getattr(s, voice) is not None for b in game.bars(1) for s in b)


def test_mute_cuts_a_ringing_note_at_once(game):
    game.set_style('AMBIENT')
    game.new_song(3)
    game.run(20)
    assert game['v3_level']
    game.press('select+down', settle=0)
    assert not game['v3_level']


# ── The song never fights the listener ────────────────────────────────────────
def test_song_never_changes_the_settings(game):
    game.press('b', 'up', 'up', 'up', 'up', 'right')
    before = settings(game)
    sections = {b[0].section for b in game.bars(44)}
    assert len(sections) >= 6
    assert settings(game) == before


def test_scale_change_is_heard_from_the_next_step(game):
    """Changing scale re-voices the bar that is playing; it does not wait for the next one."""
    game.set_style('SYNTHWAVE')
    game.new_song(9)
    game.bars(1)
    game.run(30)
    bar, pressed = game['cur_bar'], len(game.steps)
    game.press('a', settle=30)
    assert game['cur_bar'] == bar
    scale = music_data.SCALES[game['set_scale']]['semitones']
    heard = [note for s in game.steps[pressed + 1:]
             for note, on in ((s.lead, s.lead_on), (s.harm, s.harm_on), (s.bass, s.bass_on)) if on]
    assert len(heard) >= 4
    assert {(note - game['key']) % 12 for note in heard} <= set(scale)


@pytest.mark.parametrize('index', range(8))
def test_tempo_is_accurate(game, index):
    game.press(*['down'] * 8, *['up'] * index)
    game.bars(2)                                # let the glide finish
    start = game.steps[-1].frame
    game.bars(2)
    seconds = (game.steps[-1].frame - start) / FPS
    beats = 8
    assert beats * 60 / seconds == pytest.approx(music_data.TEMPO_BPM[index], rel=.015)


def test_swing_delays_the_off_beat_without_changing_tempo(game):
    onsets = []
    game.hook('play_step', lambda: onsets.append(game.pyboy._cycles()))
    game.set_style('LOFI TAPE')
    game.bars(2)
    onsets.clear()
    game.bars(2)
    gaps = [b - a for a, b in zip(onsets, onsets[1:])]
    long, short = sorted((sum(gaps[0:30:2]), sum(gaps[1:31:2])), reverse=True)
    assert long / short == pytest.approx(15 / 9, rel=.05)
    beats = 15 / 2
    assert beats * 60 / ((long + short) / 8388608) == pytest.approx(75, rel=.015)


def test_song_runs_on_without_skipping_or_repeating_a_bar(game):
    game.set_style('BREAKBEAT')
    game.press('up', settle=30)                 # flat out: the least time to compose
    game.new_song(31)
    game.bars(1)
    start = len(game.steps)
    game.run(60 * 75)
    steps = game.steps[start:]
    assert all((a.step + 1) % 16 == b.step for a, b in zip(steps, steps[1:]))
    bars = [(s.section, s.bar) for s in steps if s.step == 0]
    assert len(bars) > 50
    for (section, bar), following in zip(bars, bars[1:]):
        info = music_data.SECTIONS[section]
        if bar + 1 < info['bars']:
            assert following == (section, bar + 1)
        elif info['next'] is not None:
            assert following == (info['next'], 0)
        else:
            assert following[0] in music_data.FORM_STARTS and following[1] == 0


# ── Screen ────────────────────────────────────────────────────────────────────
def test_panel_shows_every_setting(game):
    def bar(row):
        tiles = [game.memory[0x9C00 + 32 * row + 9 + i] for i in range(8)]
        return sum(t == gfx.ICON_TILES['TILE_SEG_FULL'] for t in tiles)

    game.press('start', 'up', 'right', 'a', 'b', settle=12)
    rows = game.panel()
    style = music_data.STYLES[1]
    assert rows[1][2:] == 'STYLE  ' + style['name'].ljust(11)
    assert rows[2][2:7] == 'TEMPO' and rows[2][17:] == '160' and bar(2) == 7
    assert rows[3][2:8] == 'OCTAVE' and rows[3][17:] == ' +1' and bar(3) == 6
    assert rows[4][2:] == 'SCALE  ' + 'DORIAN'.ljust(11)
    assert rows[5][2:9] == 'DENSITY' and rows[5][19] == '6' and bar(5) == 6
    assert rows[6] == 'LEAD?HARM?BASS?DRUM?'
    game.press('select+up', settle=12)
    assert game.memory[0x9C00 + 32 * 6 + 4] == gfx.ICON_TILES['TILE_MUTED']


def test_panel_follows_the_song(game):
    game.new_song(4)
    game.run(20)
    assert game.panel()[0].startswith('VERSE  1/8')
    game.bars(8)
    game.run(12)
    section = music_data.SECTIONS[game['cur_section']]
    assert section['name'] != 'VERSE' or section['flags'] & music_data.F_MUTATE
    assert game.panel()[0].startswith(f"{section['name']:6} 1/{section['bars']}")


def test_roll_draws_what_is_playing(game):
    """Each frame plots every sounding voice, in its colour, at its height."""
    game.new_song(8)
    due, checked = [], []

    def before_plotting():
        due.clear()
        for v, colour in ((1, 3), (2, 2), (3, 1)):      # the lead is drawn on top, then harmony
            y2 = game[f'v{v}_y']
            if game[f'v{v}_level'] and all(abs(y2 - other) >= 6 for other, _ in due):
                due.append((y2, colour))

    def after_plotting():
        x = game['roll_x']
        column = 0x8600 + (x >> 3 & 15) * 160
        bit = 7 - (x & 7)
        for y2, colour in due:
            low, high = (game.memory[x >> 7, column + y2 + plane] >> bit & 1 for plane in (0, 1))
            checked.append((low | high << 1) == colour)

    game.hook('vblank_isr', before_plotting)
    game.hook('video_done', after_plotting)
    game.run(300)
    assert len(checked) > 400 and all(checked)


@pytest.mark.parametrize('radio', [0, 1])
def test_video_writes_stay_inside_vblank_under_button_mashing(game, radio):
    finished = set()
    game.hook('video_done', lambda: finished.add(game.memory[0xFF44]))
    rng = random.Random(1)
    buttons = ['a', 'b', 'start', 'select', 'up', 'down', 'left', 'right']
    if radio:
        game.press('start+up')
    for _ in range(400):
        game['view'] = radio                    # Start + up may have turned it
        game.pyboy.button(rng.choice(buttons), rng.randint(1, 6))
        game.run(rng.randint(1, 12))
    assert min(finished) >= 144 and max(finished) <= 151, sorted(finished)
    # ...and it is still making music, in time.
    game.press('start')
    before = len(game.steps)
    game.run(240)
    assert len(game.steps) - before > 14


def test_original_game_boy_gets_a_message(rom_path):
    game = Driftune(rom_path, cgb=False)
    text = ''.join(chr(t + 32) for t in game.memory[0x9900:0x9914])
    game.stop()
    assert 'GAME BOY COLOR' in text
