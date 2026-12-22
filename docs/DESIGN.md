# How Driftune works

## The idea

Random notes from a scale are always "in key" and still sound like nothing, because music is mostly
memory and agreement: phrases come back, voices share a chord, sections contrast. So Driftune
draws very little at random. It picks a handful of ingredients per song and lets rules that a
musician would recognise do the rest.

Listening feedback on the first version shaped this one:

| What was heard | What changed |
|---|---|
| "The music doesn't sound good yet" | Independent random walks replaced by themes, chords and form |
| "Constant repeated arpeggios" | Arpeggios are one of five accompaniment roles, used by four of the twelve styles for half of each song |
| Some scales sound alike | Eight scales, each with chord progressions that show off its own character |
| The densest setting reads as noise | Density reveals ornaments already composed into the phrase |
| The bad zone recovers too slowly | There is no bad zone: clashes are avoided as notes are written |

## How a song is made

**Style.** Each of the twelve styles brings its own stock to draw from: four verse and four chorus
patterns for both bass and drums, eight melody rhythms, eight melodic contours, eight chord loops,
four drum fills, one of six drum kits and one of seven bass timbres. Styles share no patterns, which
is what keeps them apart; a song uses only a few of them, which is what keeps one style's songs apart.

**Song.** Four structures of 40 to 52 bars, and each style uses the one or two that suit it: verse
and chorus; club, where a drum roll builds into a drop; a tune with a bridge; and a slow drift. Then
a new song in a new key. Sections say which voices play and lean the density up or down.

**Theme.** Verses share one theme and choruses another. A theme is ten small random choices: a
four-bar chord loop, two rhythms, two contours, a phrase plan, an arc, an arpeggio figure, a bass
pattern and a drum pattern. A later verse redraws the answering motif, so it develops instead of
repeating.

**Chords.** While a style's own scale is on, its own chord loops play: ii-V-I in Bossa, one-chord
vamps in Funk. On any other scale the loops written for that scale take over, because a loop that
works in one mode can land on another's weak chord.

**Bar.** The phrase plan (`aabh aabf`, say) names a motif for each bar: *a* and *b* are the two
rhythm-and-contour pairs, *h* and *f* are half and full cadences that end in a rest. The melody
follows the contour; notes that fall on a half-bar, or that ring, are pulled to the nearest chord
tone, and the rest pass between them by step.

**Accompaniment.** The harmony voice takes one of five roles: pad, arpeggio, off-beat chord stabs,
an echo of the lead, or a line in thirds beneath it. The bass plays a pattern of roots, fifths and
octaves and walks towards the next chord. Sections end on a turnaround and a drum fill,
half-way points get a shorter one, and choruses open with a crash.

A bar depends only on theme, position, style and scale, never on fresh random numbers. That is
what lets a scale change recompose the current bar in place: same tune, new colour.

**Density.** Every note is stored with the density at which it appears. Low density plays the
skeleton of the phrase, high density adds the ornaments, and the tune stays the same tune.

## How it runs

```
main loop        composes the next bar ─► pattern buffers (two, swapped at the bar line)
                 reads input, draws the panel                 │
timer interrupt  once per sixteenth: reads the buffer ◄───────┘ resolves density, scale, key,
                 octave and mutes, starts notes
VBlank           once per frame: video memory, then vibrato, duty, decay, drum sweeps, joypad
```

- **The step clock is the hardware timer**, 48 ticks to a beat, so tempo does not depend on frame
  rate or on how busy the CPU is. Swing moves the off-beat by a few ticks. Tempo changes glide.
- **Patterns hold scale degrees, not pitches.** They become frequencies when a note starts, so most
  settings are heard on the next sixteenth note.
- **The song never writes the listener's settings.** What the panel shows is what was chosen.
- **VBlank may interrupt the timer's work but not the reverse**, because video memory has a deadline.
  If VBlank catches the player half way through a step it leaves its sound work for the player to
  finish (`audio_busy`, `mod_pending`).
- **The CPU runs at double speed.** Video writes finish by about scanline 149 of 153.
- **The first tune differs on every power-on** of a real console: the seed is a hash of the junk in
  RAM. Emulators usually clear RAM, so there the first tune is always the same.

## The screen

The roll is a 256-pixel-wide bitmap that wraps around, spread over both video memory banks. Each
frame draws one pixel per voice at its true pitch, a pixel per semitone, and scrolls by one. Its
bottom row is the drum lane: a bar's height is the hit's loudness and its colour is the drum. The
background breathes on the beat. Every style has its own colour theme.

The panel is the hardware window layer, copied from RAM two rows per frame.

## Tests

The tests run the real ROM in PyBoy. They check what a player would notice: that a button moves
only its own setting, that tempo is right to 1.5 %, that phrases end in a breath, that motifs
return, that voices rarely clash on the beat, and that video writes stay inside VBlank under random
button mashing.

They cannot tell whether it sounds good. That takes a person; `tools/record.py` makes the WAVs.

## Not done

- It has never run on a real Game Boy Color.
- Nothing is saved. A battery-backed cart could keep favourite tunes: a seed and the settings are
  enough to recreate one.
- Tunes in three, such as jigs and waltzes, would need bars shorter than 16 steps.
- Just under half the ROM is still free.
