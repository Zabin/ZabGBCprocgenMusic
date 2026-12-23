# Driftune

A Game Boy Color cartridge that writes its own music. Switch it on and it composes chiptunes in
real time on all four sound channels, for as long as you leave it running. Steer it with the buttons,
or switch on the radio and let it wander.

| ![The piano roll scrolling above the settings panel](docs/roll.gif) | ![A wooden radio changing station, notes rising from it](docs/radio.gif) |
|:---:|:---:|
| Play it | Or leave the radio on |

- **Twelve styles**, each with its own grooves, melodies, chords, drum sounds and colours
- **Songs, not noodling**: themes that return, verses and choruses, build-ups and drops
- **Blends**: put any style's beat under any other's melody
- **Two kinds of drums**: generated patterns, or performances by real drummers
- **32 kept tunes** that survive switching off
- **A vintage radio** that changes station every few minutes

## Play it

Download [`Driftune.gbc`](Driftune.gbc) and open it in any Game Boy Color emulator, or put it on a
flash cart that supports MBC5. It needs a Game Boy **Color**. So far it has only been tested in an
emulator, not on a real console.

It starts playing by itself. Press **Start** for another style and **Select** for another tune.

## Controls

| Button | Does |
|---|---|
| Start | Next style, when you let go |
| Select | A new tune, with a new groove. Your settings stay as they are |
| Up / Down | Tempo, 60 to 180 BPM |
| Left / Right | Octave |
| A | Scale, eight of them |
| B | Density: how much of the tune is filled in, from bare bones to busy |

| Hold Start and press | Does |
|---|---|
| Up | Radio: first as a picture for your own tune, then playing by itself, then off |
| Down | Drums: *Pattern* (generated, the default), *Live* (a real drummer) or *Mixed* |
| Left / Right | Beat: borrow another style's drums, bass and swing |
| A | Keep this tune, or let it go if it is already kept |
| B | Play the next kept tune |

| Hold Select and press | Does |
|---|---|
| Up / Right / Down / Left | Mute or unmute lead / harmony / bass / drums |
| A / B / Start | Step scale / density / style backwards |

A style sets its own tempo, scale and density to start from; change any of them afterwards.

![The screen with its parts named](docs/screen.png)

## The styles

![All twelve styles, each in its own colours](docs/styles.png)

Synthwave, Chip Hero, Lofi Tape, Techno; Ambient, Breakbeat, Holiday, Bossa; Funk, Celtic, Dub, House.
Ambient and Celtic have no live drummer, so *Live* plays their patterns.

## The radio

Leave it playing and it changes station every minute and a half to three and a half minutes: a little
static, then a new tune. It wanders rather than jumps, often borrowing another style's beat before
moving on to that style. The dial shows the style, any borrowed beat, key, scale, tempo and density,
and the notes that rise from it are the ones being played. Select retunes at once, and every other
button still works, so you can adjust or keep what you hear.

## Kept tunes

There is room for 32, in the cartridge's battery-backed memory (MBC5 with 8 KB of RAM). A heart marks
a kept tune while it plays. Emulators store them in a `.sav` or `.ram` file beside the ROM. A tune is
saved as its seed and settings, so a ROM with different music in it plays old saves differently.

## Building

The ROM is built with Python alone; there is no external assembler.

```sh
python3 build_rom.py                    # writes Driftune.gbc

pip install -r requirements.txt         # for the rest: PyBoy, pytest
python3 -m pytest -n auto tests
python3 tools/record.py tune.wav --style BOSSA --seconds 60
python3 tools/record.py score --style BOSSA --bars 8
python3 tools/pictures.py               # remakes the pictures on this page
```

## Changing the music

What makes each style itself is in [`driftune/styles.py`](driftune/styles.py), written to be read:
rhythms are strings like `'0..1..0.1...0.1.'`, drum patterns are `'K.H.S.H.K.H.S.H.'`, chords are
lists of scale degrees. Scales and song structures are in
[`driftune/music_data.py`](driftune/music_data.py). Edit, rebuild, listen.

The live drummers in [`driftune/drummers.py`](driftune/drummers.py) are picked from a MIDI dataset by
[`tools/import_drummers.py`](tools/import_drummers.py).

How it all works is in [docs/DESIGN.md](docs/DESIGN.md). Background reading on the hardware and on
generative music is in [docs/research](docs/research/README.md).

## License

Copyright (C) 2026 Zabin. Driftune is free software under the [GNU General Public License, version
3](LICENSE): use it, change it and share it, and keep what you share open under the same terms.

The live drummers and some drum patterns are adapted from Google's Groove MIDI Dataset, under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): see [docs/CREDITS.md](docs/CREDITS.md).
