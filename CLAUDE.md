# Driftune

A generative-music ROM for the Game Boy Color, assembled by Python. Read `docs/DESIGN.md` before
changing the engine.

```sh
python3 build_rom.py                 # always rebuild; Driftune.gbc is committed and a test checks it
python3 -m pytest -n auto tests      # about 20 seconds
python3 tools/record.py score --style TECHNO --seed 7 --bars 8    # see what it plays
```

| Where | What |
|---|---|
| `driftune/music_data.py` | Scales, chords, rhythms, styles, song form: change the music here first |
| `driftune/gfx.py` | Font, icons, colour themes, panel layout |
| `driftune/asm.py` | The assembler |
| `driftune/emulator.py` | PyBoy harness used by the tests and tools |
| `src/ram.asm` | Every hardware register and RAM variable |
| `src/main.asm` | Start-up, main loop, input |
| `src/composer.asm` | Writes the music, a bar ahead |
| `src/player.asm` | Turns it into sound |
| `src/screen.asm` | Piano roll, panel, VBlank interrupt |

Rules that keep it working:

- Only button presses (and Start loading a style) write the `set_*` variables. The song leans on
  them at play time instead, through `density` and `tier`.
- Video memory is written only before `video_done` in `vblank_isr`. PyBoy does not enforce this and
  real hardware does; the test that measures it is the only warning you will get.
- Anything slow belongs in the main loop. The interrupts must stay short.
- Field order is shared between Python and assembly in four places: the style record
  (`pack_style` / `st_*`), the theme (`theme_masks` / `c_prog...`), the section record
  (`tbl_sections` / `c_bars...`) and the voice blocks (`v1_*`, `v2_*`).
- No one but a person can say whether it sounds good. Measure what can be measured, then record a
  WAV and ask.
