# Driftune

A generative-music ROM for the Game Boy Color, assembled by Python. Read `docs/DESIGN.md` before
changing the engine.

```sh
python3 build_rom.py                 # always rebuild; Driftune.gbc is committed and a test checks it
python3 -m pytest -n auto tests      # about 40 seconds
python3 tools/record.py score --style TECHNO --seed 7 --bars 8    # see what it plays
```

| Where | What |
|---|---|
| `driftune/styles.py` | The twelve styles: grooves, melodies, chords, drum kits. Change a genre here |
| `driftune/music_data.py` | Scales, cadences, song structures, and packing it all into tables |
| `driftune/drummers.py` | Live drum performances, written by `tools/import_drummers.py`; do not edit |
| `driftune/radio.py` | The radio picture, drawn in code |
| `driftune/gfx.py` | Font, icons, colour themes, panel layout |
| `driftune/asm.py` | The assembler |
| `driftune/emulator.py` | PyBoy harness used by the tests and tools |
| `src/ram.asm` | Every hardware register and RAM variable |
| `src/main.asm` | Start-up, main loop, input |
| `src/composer.asm` | Writes the music, a bar ahead |
| `src/player.asm` | Turns it into sound |
| `src/radio.asm` | Radio mode and radio view |
| `src/keep.asm` | Kept tunes (battery RAM), the bottom line |
| `src/screen.asm` | Piano roll, panel, VBlank interrupt |

Rules that keep it working:

- Only button presses write the `set_*` variables, and the radio while it is on. The song leans on
  them at play time instead, through `density` and `tier`.
- A song must follow entirely from `rng` at the start of `new_song`, or kept tunes stop coming back
  the same. Do not call `random` while one plays, except where the composer already does.
- Since 1.0 people may have kept tunes. Reordering styles, scales or patterns changes what those play;
  if it cannot be avoided, change `KEPT_MARK` in `src/keep.asm` and say so in `CHANGELOG.md`.
- If the screen changes, run `python3 tools/pictures.py` to remake the README's pictures.
- Video memory is written only before `video_done` in `vblank_isr`. PyBoy does not enforce this and
  real hardware does; the test that measures it is the only warning you will get.
- Anything slow belongs in the main loop. The interrupts must stay short.
- Field order is shared between Python and assembly in five places: the style record
  (`pack_style` / `st_*`), the drum kit (`pack_kit` / `kit`), the theme (`theme_masks` /
  `c_prog...`), the section record (`tbl_sections` / `c_bars...`) and the voice blocks (`v1_*`,
  `v2_*`).
- Patterns taken from MIDI need a licence that allows it and a line in `docs/CREDITS.md`.
- No one but a person can say whether it sounds good. Measure what can be measured, then record a
  WAV and ask.
