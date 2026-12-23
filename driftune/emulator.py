"""Drive the ROM in PyBoy, headless: press buttons, read RAM by symbol name, log the notes that
sound, record audio. Shared by the tests and by tools/.
"""
from collections import namedtuple

import numpy as np
from pyboy import PyBoy

from build_rom import ROOT, build
from . import music_data

FPS = 4194304 / 70224
BOOT_FRAMES = 200           # enough for the boot ROM's logo and the ROM's own start-up

# One sixteenth note as played. lead/harm/bass are the note index sounding (semitones above G1) or
# None; the *_on flags say whether it started on this step. drum is a letter of DRUM_ORDER, lower
# case if played softly, or None.
Step = namedtuple('Step', 'frame section bar step density lead harm bass lead_on harm_on bass_on drum')

_PERIOD_TO_NOTE = {music_data.pulse_period(i): i for i in reversed(range(music_data.NOTE_COUNT))}


class Driftune:
    def __init__(self, rom=ROOT / 'Driftune.gbc', sound=False, cgb=True, boot=True):
        self.image, asm = build()
        self.symbols = asm.symbols
        self.pyboy = PyBoy(str(rom), window='null', sound_emulated=sound, cgb=cgb)
        self.pyboy.set_emulation_speed(0)
        self.memory = self.pyboy.memory
        self.steps = []
        self.frame = 0
        self.audio = [] if sound else None
        self._seed = None
        self.hook('timer_isr.played', self._log_step)
        self.hook('new_song', self._plant_seed)
        if boot:
            self.run(BOOT_FRAMES)

    def hook(self, symbol, callback):
        self.pyboy.hook_register(0, self.symbols[symbol], lambda _: callback(), None)

    def __getitem__(self, symbol):
        return self.memory[self.symbols[symbol]]

    def __setitem__(self, symbol, value):
        self.memory[self.symbols[symbol]] = value

    def block(self, symbol, length):
        address = self.symbols[symbol]
        return list(self.memory[address:address + length])

    def run(self, frames, render=False):
        for _ in range(frames):
            self.pyboy.tick(1, render, self.audio is not None)
            self.frame += 1
            if self.audio is not None:
                self.audio.append(np.array(self.pyboy.sound.ndarray, dtype=np.int16))

    def press(self, *buttons, settle=6):
        """Tap the buttons in turn. Holding Select is written 'select+up'."""
        for button in buttons:
            held, _, tapped = button.rpartition('+')
            if held:
                self.pyboy.button_press(held)
                self.run(3)
            self.pyboy.button_press(tapped)
            self.run(3)
            self.pyboy.button_release(tapped)
            self.run(3)
            if held:
                self.pyboy.button_release(held)
            self.run(settle)

    def new_song(self, seed):
        """Reroll with a known seed, so the result is repeatable. The ROM stirs a clock into the seed
        when Select is released, so ours goes in after that."""
        self._seed = seed & 0xFFFF or 1
        self.press('select')

    def _plant_seed(self):
        if self._seed is not None:
            self['rng'] = self._seed & 0xFF
            self.memory[self.symbols['rng'] + 1] = self._seed >> 8
            self._seed = None

    def set_style(self, name):
        names = [s['name'] for s in music_data.STYLES]
        while self['set_style'] != names.index(name):
            self.press('start')

    def set_beat(self, name):
        names = [s['name'] for s in music_data.STYLES]
        while self['set_beat'] != names.index(name):
            self.press('start+right')

    def set_drums(self, mode):
        while self['set_drums'] != ('MIXED', 'PATTERN', 'LIVE').index(mode):
            self.press('start+down')

    def bars(self, count):
        """Play `count` whole bars and return them as lists of 16 Steps."""
        while not self.steps or self.steps[-1].step != 15:
            self.run(1)
        first = len(self.steps)
        while len(self.steps) < first + 16 * count:
            self.run(1)
        steps = self.steps[first:first + 16 * count]
        return [steps[i:i + 16] for i in range(0, len(steps), 16)]

    def panel(self):
        """The settings panel as text; icons read as '?'."""
        tiles = self.memory[0x9C00:0x9C00 + 8 * 32]
        return [''.join(chr(t + 32) if t < 59 else '?' for t in tiles[r * 32:r * 32 + 20])
                for r in range(8)]

    def stop(self):
        self.pyboy.stop(save=False)

    def _log_step(self):
        # PyBoy calls a hook again if an interrupt arrives on the hooked instruction.
        if self.steps and self.steps[-1].step == self['step'] and \
                self.frame - self.steps[-1].frame <= 1:
            return

        def pulse(v):
            if not self[f'v{v}_level']:
                return None, False
            address = self.symbols[f'v{v}_period']
            period = self.memory[address] | self.memory[address + 1] << 8
            return _PERIOD_TO_NOTE.get(period, -1), self[f'v{v}_age'] == 0

        lead, lead_on = pulse(1)
        harm, harm_on = pulse(2)
        bass = 69 - self['v3_y'] // 2 if self['v3_level'] else None
        drum = None
        if self['v4_level'] and self['v4_age'] == 0:
            drum = music_data.DRUM_ORDER[self['v4_sound'] - 1]
            if self.memory[self.symbols['patterns'] + self['play_buf'] + 48 + self['step']] & 8:
                drum = drum.lower()
        self.steps.append(Step(self.frame, self['cur_section'], self['cur_bar'], self['step'],
                               self['density'], lead, harm, bass, lead_on, harm_on,
                               bass is not None and self['v3_age'] == 0, drum))
