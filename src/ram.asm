; ram.asm: hardware registers and every byte of RAM the program uses.

rP1     equ $FF00
rDIV    equ $FF04
rTIMA   equ $FF05
rTMA    equ $FF06
rTAC    equ $FF07
rIF     equ $FF0F
rNR10   equ $FF10
rNR11   equ $FF11
rNR12   equ $FF12
rNR13   equ $FF13
rNR14   equ $FF14
rNR21   equ $FF16
rNR22   equ $FF17
rNR23   equ $FF18
rNR24   equ $FF19
rNR30   equ $FF1A
rNR31   equ $FF1B
rNR32   equ $FF1C
rNR33   equ $FF1D
rNR34   equ $FF1E
rNR41   equ $FF20
rNR42   equ $FF21
rNR43   equ $FF22
rNR44   equ $FF23
rNR50   equ $FF24
rNR51   equ $FF25
rNR52   equ $FF26
rWAVE   equ $FF30
rLCDC   equ $FF40
rSCY    equ $FF42
rSCX    equ $FF43
rLY     equ $FF44
rDMA    equ $FF46
rBGP    equ $FF47
rWY     equ $FF4A
rWX     equ $FF4B
rKEY1   equ $FF4D
rVBK    equ $FF4F
rBCPS   equ $FF68
rBCPD   equ $FF69
rOCPS   equ $FF6A
rOCPD   equ $FF6B
rIE     equ $FFFF

ADD_HL_A equ $08        ; rst: hl += a (clobbers a)
LOOKUP   equ $10        ; rst: hl += a, then a = [hl]

; Pattern bytes. Lead and harmony: bits 7-6 density level, bit 5 accent, bits 4-0 degree + 1.
; Bass: the same without the accent. Drums: bits 6-4 lowest density, bit 3 played softly, bits 2-0
; sound (1-7).
; 0 is "nothing happens here", so the previous note rings on.
NOTE_OFF equ $3F

THEME_SIZE  equ 10
TUNE_BYTES  equ 10
STYLE_BYTES equ 20              ; st_tempo to st_forms
BEAT_BYTES  equ 4               ; st_wave to st_decay come from the beat's style

; Voice bits, used by the mute mask and by each section's voice mask.
V_LEAD  equ 0
V_HARM  equ 1
V_BASS  equ 2
V_DRUM  equ 3

; Where drums come from: either of the others, the style's own patterns, or a drummer's performance.
DRUMS_MIXED   equ 0
DRUMS_PATTERN equ 1
DRUMS_LIVE    equ 2

        org $C000
oam:    ds 160

; Two one-bar pattern buffers, 4 voices x 16 steps each. The player reads one while the composer
; fills the other; play_buf (0 or 64) says which is which, so a swap is one atomic store.
        org $C100
patterns:       ds 128
buf_harm_role:  ds 2            ; pulse B's role in each buffer

        org $C200
panel_tiles:    ds 160          ; shadow of the settings panel, copied out two rows per frame
glass_tiles:    ds 64           ; the same for the radio's dial: four rows of 16

        org $C300
; The listener's settings. Only button presses write these, and the radio once it is switched on;
; nothing in the song ever does. The first TUNE_BYTES bytes are all it takes to bring a tune back.
tune:
set_tempo:      ds 1            ; 0-7
set_octave:     ds 1            ; 0-3
set_scale:      ds 1            ; 0-7
set_density:    ds 1            ; 0-7
set_style:      ds 1            ; 0 to STYLE_COUNT - 1
set_beat:       ds 1            ; the style that supplies drums, bass and swing
set_drums:      ds 1            ; DRUMS_* below
song_key:       ds 1            ; 0-11, takes effect when the new song's first bar starts
song_seed:      ds 2            ; rng as it was when the song was drawn
set_mutes:      ds 1            ; bit set = voice muted

; Current style, unpacked from tbl_styles (same field order as music_data.pack_style).
st_tempo:       ds 1
st_scale:       ds 1
st_density:     ds 1
st_harm_role:   ds 2            ; verse, chorus
st_harm_rhythm: ds 4            ; two for the verse, two for the chorus
st_wave:        ds 1
st_kit:         ds 1
st_swing:       ds 1
st_decay:       ds 1
st_pan:         ds 1
st_lead_env:    ds 1
st_lead_duty0:  ds 1
st_lead_duty1:  ds 1
st_lead_vib:    ds 1
st_forms:       ds 2            ; first sections of the song structures it chooses between
kit:            ds 56           ; the style's drum sounds, 7 x 8 bytes: see music_data.pack_kit

; Song position and material
rng:            ds 2
themes:
theme_a:        ds THEME_SIZE   ; progression, rhythm a, rhythm b, contour a, contour b, form,
theme_b:        ds THEME_SIZE   ;   arc, arpeggio figure, bass pattern, drum pattern
song_start:     ds 1            ; first section of this song's structure
cur_section:    ds 1
cur_bar:        ds 1
next_section:   ds 1
next_bar:       ds 1
next_ready:     ds 1            ; the other buffer holds the bar at next_section/next_bar
restart_bar:    ds 1            ; cut to the other buffer on the next step instead of the bar line

; Player
play_buf:       ds 1
step:           ds 1
tick:           ds 1
key:            ds 1
harm_role:      ds 1
density:        ds 1            ; effective: set_density plus the section's offset, 0-7
tier:           ds 1            ; density / 2, compared against note levels
tma_target:     ds 1
off_air:        ds 1            ; the radio is between stations: static instead of notes
audio_busy:     ds 1
mod_pending:    ds 1
beat_pulse:     ds 1

; Voice state. The field order is the same for each voice; the pulse voices use all of it.
v1_y:           ds 1            ; height in the roll, times two (an offset into a roll column)
v1_level:       ds 1            ; tracks the hardware envelope, 0-15
v1_pace:        ds 1            ; frames per envelope step, 0 = sustain
v1_pace_ctr:    ds 1
v1_age:         ds 1            ; frames since the note started, saturating
v1_period:      ds 2
v1_vib:         ds 1            ; depth
v1_phase:       ds 1
v1_duty:        ds 1            ; duty to settle on after the attack

v2_y:           ds 1
v2_level:       ds 1
v2_pace:        ds 1
v2_pace_ctr:    ds 1
v2_age:         ds 1
v2_period:      ds 2
v2_vib:         ds 1
v2_phase:       ds 1
v2_duty:        ds 1
v2_chord:       ds 6            ; three periods, for the STAB role's one-voice chords

v3_y:           ds 1
v3_level:       ds 1
v3_age:         ds 1

v4_level:       ds 1
v4_pace:        ds 1
v4_pace_ctr:    ds 1
v4_age:         ds 1
v4_sound:       ds 1            ; 1-7
v4_colour:      ds 1            ; 1-3, in the drum lane

; Composer scratch
c_section:      ds 1
c_bar:          ds 1
c_buf:          ds 1            ; low byte of the buffer being written
c_step:         ds 1
c_bars:         ds 1            ; section record, same order as music_data.tables()
c_theme:        ds 1
c_density:      ds 1
c_voices:       ds 1
c_chorus:       ds 1
c_lift:         ds 1
c_flags:        ds 1            ; F_* below
c_next:         ds 1
c_prog:         ds 1            ; theme record
c_rhythm_a:     ds 1
c_rhythm_b:     ds 1
c_contour_a:    ds 1
c_contour_b:    ds 1
c_form:         ds 1
c_arc:          ds 1
c_figure:       ds 1
c_bass:         ds 1
c_groove:       ds 1
c_live:         ds 1            ; the drums of this bar are a drummer's
c_chord0:       ds 1            ; root of the first and second half of the bar, and of the next bar
c_chord1:       ds 1
c_chord_next:   ds 1
c_variant:      ds 1
c_anchor:       ds 1
c_rhythm_ptr:   ds 2
c_contour_ptr:  ds 2
c_contour2_ptr: ds 2
c_level:        ds 1
c_shape_last:   ds 1            ; previous lead note, before and after fitting it to the chord
c_lead_last:    ds 1
c_heading:      ds 1

; Input
joy_cur:        ds 1
joy_new:        ds 1            ; presses and releases since the main loop last looked
joy_released:   ds 1
select_used:    ds 1            ; Select acted as a modifier, so its release is not a reroll
start_used:     ds 1            ; likewise for Start and the next style

; Screen
frame_flag:     ds 1
roll_x:         ds 1
roll_col:       ds 2            ; VRAM address of the roll column being plotted
panel_row:      ds 1
pal_load:       ds 1            ; palettes still to upload, 0 = done
pulse_ptr:      ds 2
stars:          ds 24           ; 12 x (x, y)
star_clock:     ds 1
hint_page:      ds 1            ; what the bottom line says
hint_message:   ds 1            ; ...unless this is not NO_MESSAGE
hint_clock:     ds 1

; Radio
view:           ds 1            ; 0 piano roll, 1 radio
view_shown:     ds 1            ; the view video memory is set up for; the VBlank interrupt catches up
radio_on:       ds 1
tune_clock:     ds 1            ; frames of static left
program_clock:  ds 2            ; frames until the next retune
needle:         ds 1            ; screen x
eye_level:      ds 1            ; 0 to EYE_FRAMES - 1
eye_cells:      ds 8            ; tiles and attributes for the eye, then the knob
knob_cells:     ds 8
float_next:     ds 1            ; which of the floating notes to reuse next
float_ages:     ds 3            ; v1_age, v2_age, v3_age last frame, to notice new notes
floats:         ds 32           ; 8 x (x, y, tile, palette); y 0 = free

; Kept tunes
kept_slot:      ds 1            ; the slot last kept or recalled
kept_tune:      ds TUNE_BYTES   ; what was in it, to tell whether that is what is playing

        org $FF80
hDMA:           ds 10
