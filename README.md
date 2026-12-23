# Driftune

A Game Boy Color cartridge that writes its own music. Switch it on and it composes chiptunes in
real time on all four sound channels, for as long as you leave it running. The buttons steer it.

![The piano roll above the settings panel](docs/screenshot.png)

`Driftune.gbc` is ready to play in any Game Boy Color emulator, or from a flash cart. It needs a
Game Boy **Color**. So far it has only been tested in an emulator, not on a real console.

## Controls

| Button | Does |
|---|---|
| Start | Next style, when you let go: Synthwave, Chip Hero, Lofi Tape, Techno, Ambient, Breakbeat, Holiday, Bossa, Funk, Celtic, Dub, House |
| Up / Down | Tempo, 60 to 180 BPM |
| Left / Right | Octave |
| A | Scale, eight of them |
| B | Density: how much of the tune is filled in, from bare bones to busy |
| Select | A new tune, with a new groove. Your settings stay as they are |
| Select + Up / Right / Down / Left | Mute or unmute lead / harmony / bass / drums |
| Select + A / B / Start | Step that setting backwards |
| Start + Left / Right | Beat: borrow another style's drums, bass and swing |
| Start + Down | Drums: *Pattern*, the default, is generated from the style's own patterns, *Live* is a real drummer's performance, *Mixed* uses both |
| Start + A | Keep this tune, or let it go if it is already kept (a heart marks kept tunes) |
| Start + B | Play the next kept tune |
| Start + Up | Radio: first as a picture for your own tune, then playing by itself, then off |

A style sets its own tempo, scale and density to start from; change any of them afterwards.

The top of the screen is a live piano roll, drawn from the notes as they sound. The panel below
shows every setting next to the button that changes it, and names each voice in the colour of its
line in the roll.

The bottom line of the screen takes turns explaining the button combinations.

### The radio

![A wooden radio with its settings on a lit dial](docs/radio.png)

Leave it playing and it changes station every minute and a half to three and a half minutes: a little
static, then a new tune. It wanders rather than jumps, usually borrowing the next style's beat before
moving on to that style. The dial shows the style, any borrowed beat, key, scale, tempo and density,
and the notes that rise from it are the ones being played. Select retunes at once, and every other
button still works, so you can adjust or keep what you hear.

### Kept tunes

There is room for 32, in the cartridge's battery-backed memory (MBC5 with 8 KB of RAM). Emulators
store it as a `.sav` or `.ram` file. A tune is saved as its seed and settings, so editing the music in
the source and rebuilding changes what old saves sound like.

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

The live drummers in [`driftune/drummers.py`](driftune/drummers.py) are picked from a MIDI dataset by
[`tools/import_drummers.py`](tools/import_drummers.py).

How it all works is in [docs/DESIGN.md](docs/DESIGN.md). Background reading on the hardware and on
generative music is in [docs/research](docs/research/README.md).

The live drummers and some drum patterns come from the Groove MIDI Dataset (CC BY 4.0): see [docs/CREDITS.md](docs/CREDITS.md).
