---
name: run-driftune
description: Build, run, listen to, screenshot or test the Driftune Game Boy Color ROM headlessly with PyBoy. Use when asked to build the ROM, hear or see what it does, press buttons, inspect its RAM, or confirm that a change works in the running ROM.
---

# Running Driftune

```sh
pip install -r requirements.txt
python3 build_rom.py                    # writes Driftune.gbc
python3 -m pytest -n auto tests         # about 40 seconds
python3 tools/record.py score --style BOSSA --seed 7 --bars 8     # notes as text
python3 tools/record.py /tmp/out.wav --style TECHNO --seconds 30
python3 tools/record.py /tmp/out.png --style TECHNO --press up,b --seconds 8
python3 tools/pictures.py               # remakes the README's pictures
```

For anything else, drive the ROM from Python, run from the repository root:

```python
from driftune.emulator import Driftune

d = Driftune()                  # booted and playing; sound=True also records audio
d.set_style('LOFI TAPE')
d.press('up', 'select+down')    # tempo up, then mute the bass
d.set_beat('FUNK')              # borrow a beat; d.set_drums('LIVE') for the drummers
# d.press('start+up', 'start+up') turns the radio on
d.new_song(seed=7)              # reroll, repeatably
for bar in d.bars(4):           # 16 Step tuples each: notes, onsets, drum, section
    print([s.lead for s in bar])
print(d['set_tempo'], d.block('theme_a', 8), d.panel())      # RAM by symbol; the screen as text
d.stop()
```

- Rebuild before running: the harness takes symbol addresses from the sources but loads
  `Driftune.gbc` from disk.
- PyBoy lets video memory be written at any time and real hardware does not, so a clean screenshot
  proves nothing about timing. `test_video_writes_stay_inside_vblank_under_button_mashing` does.
- Pulse and wave frequency registers are write-only. Read `v1_period` and friends instead.
- Frame-by-frame changes in RAM can be sampled half way through an interrupt. Use
  `d.hook('label', callback)` to look at an exact point in the code.
