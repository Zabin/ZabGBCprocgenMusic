# Driftune

A Game Boy Color cartridge that writes its own music. Switch it on and it composes chiptunes in
real time on all four sound channels, for as long as you leave it running. The buttons steer it.

![The piano roll above the settings panel](docs/screenshot.png)

`Driftune.gbc` is ready to play in any Game Boy Color emulator, or from a flash cart. It needs a
Game Boy **Color**. So far it has only been tested in an emulator, not on a real console.

## Controls

| Button | Does |
|---|---|
| Start | Next style: Synthwave, Chip Hero, Lofi Tape, Techno, Ambient, Breakbeat, Holiday, Bossa, Funk, Celtic, Dub, House |
| Up / Down | Tempo, 60 to 180 BPM |
| Left / Right | Octave |
| A | Scale, eight of them |
| B | Density: how much of the tune is filled in, from bare bones to busy |
| Select | A new tune, with a new groove. Your settings stay as they are |
| Select + Up / Right / Down / Left | Mute or unmute lead / harmony / bass / drums |
| Select + A / B / Start | Step that setting backwards |

A style sets its own tempo, scale and density to start from; change any of them afterwards.

The top of the screen is a live piano roll, drawn from the notes as they sound. The panel below
shows every setting next to the button that changes it, and names each voice in the colour of its
line in the roll.

## Building

The ROM is built with Python alone; there is no external assembler.

```sh
python3 build_rom.py                    # writes Driftune.gbc

pip install -r requirements.txt         # for the rest: PyBoy, pytest
python3 -m pytest -n auto tests
python3 tools/record.py tune.wav --style BOSSA --seconds 60
python3 tools/record.py score --style BOSSA --bars 8
```

## Changing the music

What makes each style itself is in [`driftune/styles.py`](driftune/styles.py), written to be read:
rhythms are strings like `'0..1..0.1...0.1.'`, drum patterns are `'K.H.S.H.K.H.S.H.'`, chords are
lists of scale degrees. Scales and song structures are in
[`driftune/music_data.py`](driftune/music_data.py). Edit, rebuild, listen.

How it all works is in [docs/DESIGN.md](docs/DESIGN.md). Background reading on the hardware and on
generative music is in [docs/research](docs/research/README.md).

Some drum patterns come from the Groove MIDI Dataset (CC BY 4.0): see [docs/CREDITS.md](docs/CREDITS.md).
